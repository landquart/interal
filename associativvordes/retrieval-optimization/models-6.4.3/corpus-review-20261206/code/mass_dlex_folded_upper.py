"""Pinned original FR/IT WaC and DE dlex broad head upper envelopes only."""
import collections, gzip, hashlib, json, math, sqlite3, sys, zipfile, csv
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
from automatic_frequency import canon,digest,dbread,intersect,recalc
from replay_raw_ipm_sources import broad as raw_broad,norm
from recover_public_wac_unigrams import SOURCES,norm_ipm
from read_public_7z import member_bytes
BASE='3d7ff3ea431cdb8aa407523d8e464641feb264c363cde4db60ed7b6dca4d28c8'
Q=D('0.000001')
DL='de/dlexdb.lemma.cleaned_ipm6.json'
DP='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'
def broad(w):return w.lower() if w.isascii() else raw_broad(w)
def upper(n,den):return (D(n)*1000000/D(den)).quantize(Q,rounding=ROUND_CEILING)
def collect(index,rawdir,sourcezip,out):
    assert digest(index)==BASE
    db=dbread(index); cfg={i:json.loads(p)['lock'] for i,p in db.execute('select id,payload from ipm_source')}; proofs=[]; verification={}; stats=collections.Counter()
    with zipfile.ZipFile(sourcezip) as z:
        for l in ('de',):
            sid=DL if l=='de' else l+'/sorted.'+l+'.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
            s=cfg[sid]; data=z.read(sid); assert hashlib.sha256(data).hexdigest()==s['sha256'] and len(data)==s['bytes']
            approved={w:(r,v) for r,e in json.loads(data,parse_float=D).items() for w,v in e.items()};assert len(approved)==s['records']
            words={w for w, in db.execute('select distinct word from ipm_lexeme_source where language=? and source_id=? and ipm_upper is null',(l,sid))}; keys={broad(w) for w in words}; buckets=collections.defaultdict(list); sums=collections.Counter();h=hashlib.sha256();n=total=0
            if l=='de':
                with gzip.open(rawdir/'lem.tsv.gz','rb') as f:
                    header=f.readline();h.update(header);cols=header.decode('utf-8-sig').rstrip('\r\n').split('\t');wi,ci,fi=map(cols.index,('lem_cit','lem_freq_abs','lem_freq_nor'))
                    for n,line in enumerate(f,2):
                        h.update(line);parts=line.decode('utf8').rstrip('\r\n').split('\t');w=parts[wi];v=int(parts[ci]);total+=v;k=broad(w)
                        if w.lower() in approved:sums[w.lower()]+=v
                        if k in keys:buckets[k].append((n,w,v,parts[fi]))
                assert (h.hexdigest(),n,total)==(DP,1818746,122322977),(h.hexdigest(),n,total);den=total;pin=DP;assert all(w==w.lower() for w in approved);match=sum(norm_ipm(sums[w],den)==ip for w,(_,ip) in approved.items());stats["de:approved_lowercase_mass_at_least_observed"]=sum(float(upper(sums[w],den))>=float(ip) for w,(_,ip) in approved.items());stats["de:approved_records"]=len(approved)
            else:
                _,pin,body,den,expected,nrows,ntotal=SOURCES[l];p=rawdir/(l+'.7z');assert digest(p)==pin;rem=b''
                for chunk in member_bytes(p):
                    h.update(chunk);lines=(rem+chunk).split(b'\n');rem=lines.pop()
                    for line in lines:
                        n+=1;raw,sep,sp=line.removesuffix(b'\r').partition(b'\t');assert sep and raw.isdigit();v=int(raw);total+=v;w=sp.decode('latin1');key=w.lower()
                        if key in approved:sums[key]+=v
                        k=broad(w)
                        if k in keys:buckets[k].append((n,w,v))
                assert not rem.strip() and (n,total,h.hexdigest())==(nrows,ntotal,body)
                match=sum(norm_ipm(sums[w],den)==ip for w,(_,ip) in approved.items());assert match==expected,(l,match)
            verification[sid]={'original_asset_sha256':pin,'original_body_sha256':h.hexdigest(),'original_rows':n-1 if l=='de' else n,'original_total':total,'normalizer':den,'approved_sha256':s['sha256'],'approved_reconciled_aggregates':match,'target_distinct_words':len(words)}
            for i,w,payload in db.execute('select l.id,l.word,l.payload from ipm_lexeme l join ipm_lexeme_source s on s.lexeme_id=l.id where s.source_id=? and s.ipm_upper is null order by l.id',(sid,)):
                if json.loads(payload)['conflicts']:continue
                b=buckets[broad(w)];per=collections.Counter();rows=collections.Counter()
                for row in b:
                    h0=norm(row[1]).lower();per[h0]+=row[2];rows[h0]+=1
                head=norm(w).lower()
                if head not in per or not any(norm(row[1])==norm(w) for row in b):stats[l+':absent_or_variant_only']+=1;continue
                cap=float(upper(sum(per.values()),den)+Q*len(b));a=json.loads(db.execute('select payload from ipm_spelling where language=? and word=? and source_id=?',(l,w,sid)).fetchone()[0]);matches=a['exact_rows']+a['variant_rows'];clean=collections.defaultdict(float)
                for _,sp,v in matches:clean[norm(sp).lower()]+=v
                if any(h0 not in per or float(upper(per[h0],den)+Q*rows[h0])<v for h0,v in clean.items()) or cap<math.fsum(clean.values()):stats[l+':inconsistent_mass']+=1;continue
                proofs.append({'evidence_id':f'original-dlex-lowercase-aggregate-upper:{pin}:{i}:{sid}','language':l,'lexeme':i,'word':w,'source':sid,'source_sha256':s['sha256'],'scope':'case_sensitive_original_head_present_full_case_accent_aggregate_upper_not_sense_point','IPM':[0,cap],'approved_broad_rows':matches,'raw_loci':b,'raw_sha256':pin,'raw_body_sha256':h.hexdigest(),'denominator':den,'sense_IPM_certified':False})
            print(l,verification[sid],dict(stats),flush=True)
    db.close();out.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in proofs).encode(),mtime=0));out.with_suffix('.json').write_text(canon({'input_index_sha256':BASE,'verification':verification,'collection_counts':dict(stats),'packet_sha256':digest(out),'candidate_intervals':len(proofs)})+'\n')
def apply(index,packet,out):
    assert digest(index)==BASE and not out.exists(); meta=json.loads(packet.with_suffix('.json').read_text());assert digest(packet)==meta['packet_sha256']
    old=dbread(index);cfg={i:json.loads(p)['lock'] for i,p in old.execute('select id,payload from ipm_source')};by=collections.defaultdict(list)
    with gzip.open(packet,'rt') as f:
        for line in f:
            r=json.loads(line);by[r['lexeme']].append(r)
    c=sqlite3.connect(out);old.backup(c);c.execute('pragma foreign_keys=on');stats=collections.Counter();accepted=[]
    with c:
        for i,rs in sorted(by.items()):
            l,w,lo,hi,p=old.execute('select language,word,F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();v=json.loads(p);assert not v['conflicts'];new=[]
            for r in sorted(rs,key=lambda r:r['source']):
                s=r['source'];iv=v['IPM'][s];cap=r['IPM'][1];assert r['language']==l and r['word']==w and iv[1] is None and r['source_sha256']==cfg[s]['sha256'] and not r['sense_IPM_certified']
                if cap<iv[0]:stats['lower_conflict']+=1;continue
                v['IPM'][s]=[iv[0],cap];new.append(r)
            if not new:continue
            v['source_F'],v['categories']=recalc({s:c0 for s,c0 in cfg.items() if s.startswith(l+'/')},v['IPM']);v['F']=v['source_F'][:]
            for _,iv in v['legacy_F_constraints']:
                v['F']=intersect(v['F'],iv)
                if v['F'] is None:break
            if v['F'] is None or abs(v['F'][0]-lo)>1e-10 or v['F'][1]>hi+1e-10:stats['legacy_score_conflict']+=1;continue
            for r in new:
                s=r['source'];row=c.execute('select evidence,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone();e=json.loads(row[0]);assert row[1] is None and not e['sense_IPM_certified'];e['proofs'].append(r)
                cur=c.execute("update ipm_lexeme_source set ipm_upper=?,state='bounded_interval',evidence=? where lexeme_id=? and source_id=? and ipm_upper is null",(r['IPM'][1],canon(e),i,s));assert cur.rowcount==1;v['source_evidence'].append(r);accepted.append(r);stats[l+':source_intervals']+=1
            c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),i));c.execute('update binding set F_lower=?,F_upper=? where membership_id in (select id from membership where lexeme_id=?)',(*v['F'],i));stats[l+':lexemes']+=1;stats['F_narrowed']+=v['F'][1]<hi-1e-10
    assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
    for t in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source','model','restored_binding_provenance','suspended_experimental_binding'):
        q=f'select * from {t} order by 1,2';assert c.execute(q).fetchall()==old.execute(q).fetchall(),t
    assert c.execute('select membership_id,model_id,typed_frequency from binding order by 1').fetchall()==old.execute('select membership_id,model_id,typed_frequency from binding order by 1').fetchall();c.close();old.close()
    p=out.with_suffix('.jsonl.gz');p.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in accepted).encode(),mtime=0));rec={**meta,'schema':'stage643-original-dlex-folded-aggregate-upper/1','output_sha256':digest(out),'accepted_packet_sha256':digest(p),'counts':dict(stats),'membership_changes':0,'model_binding_changes':0,'new_positive_points':0,'stage_completed':False};out.with_suffix('.json').write_text(canon(rec)+'\n');print(canon(rec),flush=True)
if __name__=='__main__': {'collect':collect,'apply':apply}[sys.argv[1]](*map(Path,sys.argv[2:]))
