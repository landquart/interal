"""Conservative original RNC/ruWaC aggregate upper envelopes, never sense IPM."""
import collections, gzip, hashlib, json, lzma, math, sqlite3, sys, zipfile
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
from automatic_frequency import canon,digest,dbread,intersect,recalc
from replay_raw_ipm_sources import broad,norm
from recover_sharoff_ru_pos_strata import SOURCES,reconcile_aggregate,ipm,UNIT
BASE='66f7befd45ad1d22f3879a4a3b6d2a5a150a08d3ebc6ad6d18f767611556f037'
def collect(rawdir,zip_path,source_config,words):
    out={}; verification={}; wants={broad(w) for w in words}
    with zipfile.ZipFile(zip_path) as z:
        for k,s in sorted(SOURCES.items()):
            sid='ru/'+s['approved']; cfg=source_config[sid]; p=rawdir/(k+'.tsv.xz'); assert digest(p)==s['sha256']
            data=z.read(sid); assert hashlib.sha256(data).hexdigest()==cfg['sha256'] and len(data)==cfg['bytes']
            approved={w:(r,v) for r,e in json.loads(data,parse_float=D).items() for w,v in e.items()}; assert len(approved)==cfg['records']
            literal=collections.defaultdict(list); buckets=collections.defaultdict(list); n=0
            with lzma.open(p,'rt',encoding='utf8') as f:
                for n,line in enumerate(f,1):
                    lemma,raw,_,_,_=line.rstrip('\r\n').split('\t'); word,sep,tag=lemma.rpartition('_'); count=int(raw)
                    if not sep or count<0:continue
                    if word in approved:literal[word].append((n,tag,count))
                    key=broad(word)
                    if key in wants:buckets[key].append((n,word,tag,count))
            agg=collections.Counter(reconcile_aggregate(literal[w],D(v),s['denominator'],k=='ruwac')[0] for w,(_,v) in approved.items())
            assert agg['all_literal_positive_rows']==s['expected_literal_reconciliation'],(k,agg)
            verification[sid]={'raw_sha256':s['sha256'],'approved_sha256':cfg['sha256'],'denominator':s['denominator'],'raw_rows':n,'approved_reconciliation':dict(agg)}
            for w in sorted(words):
                b=buckets[broad(w)]; names={norm(x[1]) for x in b}
                if norm(w) not in names:continue
                per=collections.Counter(); numbers=collections.Counter()
                for _,word,t,v in b:per[norm(word)]+=v; numbers[norm(word)]+=1
                cap=float(ipm(sum(per.values()),s['denominator']).quantize(UNIT,rounding=ROUND_CEILING)+UNIT*len(b))
                out[w,sid]={'upper_IPM':cap,'raw_loci':b,'per_head_upper_IPM':{h:float(ipm(v,s['denominator']).quantize(UNIT,rounding=ROUND_CEILING)+UNIT*numbers[h]) for h,v in sorted(per.items())},'raw_sha256':s['sha256'],'approved_sha256':cfg['sha256'],'denominator':s['denominator']}
    return out,verification
def run(index,rawdir,sourcezip,out):
    assert digest(index)==BASE and not out.exists()
    old=dbread(index); cfg={i:json.loads(p)['lock'] for i,p in old.execute("select id,payload from ipm_source where language='ru'")}
    words={w for w, in old.execute("select distinct word from ipm_lexeme_source where language='ru' and ipm_upper is null and source_id in (?,?)",tuple('ru/'+s['approved'] for s in SOURCES.values()))}
    caps,verification=collect(rawdir,sourcezip,cfg,words); c=sqlite3.connect(out);old.backup(c);c.execute('pragma foreign_keys=on');stats=collections.Counter();proofs=[]
    with c:
        for i,w,lo,hi,p in old.execute("select id,word,F_lower,F_upper,payload from ipm_lexeme where language='ru' order by id"):
            v=json.loads(p); new=[]
            if v['conflicts']:continue
            for s,iv in sorted(v['IPM'].items()):
                if iv[1] is not None or (w,s) not in caps:continue
                raw=caps[w,s];cap=raw['upper_IPM'];a=json.loads(old.execute('select payload from ipm_spelling where language=? and word=? and source_id=?',('ru',w,s)).fetchone()[0]);matches=a['exact_rows']+a['variant_rows'];clean=collections.defaultdict(float)
                for _,h,n in matches:clean[norm(h)]+=n
                if any(raw['per_head_upper_IPM'].get(h,-1)<n for h,n in clean.items()) or cap<math.fsum(clean.values()) or cap<iv[0]:stats['inconsistent_mass']+=1;continue
                r={'evidence_id':f'ru-original-folded-aggregate-upper:{raw["raw_sha256"]}:{i}','language':'ru','lexeme':i,'word':w,'source':s,'source_sha256':cfg[s]['sha256'],'scope':'original_complete_observed_lemma_bucket_upper_not_lexeme_or_sense_point','IPM':[0,cap],'approved_broad_rows':matches,'sense_IPM_certified':False,**raw}
                v['IPM'][s]=[iv[0],cap];new.append(r)
            if not new:continue
            v['source_F'],v['categories']=recalc(cfg,v['IPM']);v['F']=v['source_F'][:]
            for _,iv in v['legacy_F_constraints']:
                v['F']=intersect(v['F'],iv)
                if v['F'] is None:break
            if v['F'] is None or abs(v['F'][0]-lo)>1e-10 or v['F'][1]>hi+1e-10:stats['legacy_score_conflict']+=1;continue
            for r in new:
                s=r['source'];row=c.execute('select evidence,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone();e=json.loads(row[0]);assert row[1] is None and not e['sense_IPM_certified'];e['proofs'].append(r)
                cur=c.execute("update ipm_lexeme_source set ipm_upper=?,state='bounded_interval',evidence=? where lexeme_id=? and source_id=? and ipm_upper is null",(r['IPM'][1],canon(e),i,s));assert cur.rowcount==1
                v['source_evidence'].append(r);proofs.append(r)
            c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),i));c.execute('update binding set F_lower=?,F_upper=? where membership_id in (select id from membership where lexeme_id=?)',(*v['F'],i));stats['lexemes']+=1;stats['F_narrowed']+=v['F'][1]<hi-1e-10;stats['source_intervals']+=len(new)
    assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
    for t in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source','model','restored_binding_provenance','suspended_experimental_binding'):
        q=f'select * from {t} order by 1,2';assert c.execute(q).fetchall()==old.execute(q).fetchall(),t
    assert c.execute('select membership_id,model_id,typed_frequency from binding order by 1').fetchall()==old.execute('select membership_id,model_id,typed_frequency from binding order by 1').fetchall();c.close();old.close()
    pkt=out.with_suffix('.jsonl.gz');pkt.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in proofs).encode(),mtime=0));rec={'schema':'stage643-ru-original-observed-aggregate-upper/1','input_index_sha256':BASE,'output_sha256':digest(out),'packet_sha256':digest(pkt),'counts':dict(stats),'verification':verification,'target_distinct_words':len(words),'membership_changes':0,'model_binding_changes':0,'new_positive_points':0,'stage_completed':False};out.with_suffix('.json').write_text(canon(rec)+'\n');print(canon(rec),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
