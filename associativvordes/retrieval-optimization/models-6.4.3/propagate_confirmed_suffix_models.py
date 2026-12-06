#!/usr/bin/env python3
"""Conservative exact-scope propagation from frozen, admitted 6.4.2 suffix readings.
An explicit later suffix inherits a proven earlier component from its exact parent.
No automatic membership changes, spelling inference, or frequency inheritance.
"""
import argparse,collections,gzip,hashlib,json,re,sqlite3,sys,tempfile,os
from pathlib import Path

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(p,h):
    if digest(p)!=h:raise ValueError('input lock mismatch '+str(p))
def dbread(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def gzrows(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def write(p,rows):p.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in rows).encode(),mtime=0))
LOCKS={'stage642-intake-followup-evidence.jsonl.gz':'06c441af8028441bd7b33b0d3af34d4bc947632ded5971ef69116f56f7f09f0b','stage642-intake-followup-memberships.jsonl.gz':'5579297c5e319a237c3ebfd13753c41c18c0397816bb3894c708b16fdc197320','stage642-intake-followup-decisions.jsonl.gz':'7aff8045c9b907abafac6f99b4156c247d0dd81a2367a73a5a0baba00ba80e19'}
INDEX_SHA='3c06ca8e9b142f756f07040b41b7d246e566ad7e74cf67e06e4c6a29601fd58c'
BASE_SHA='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
FREQUENCY_SHA='c224b3acac9768568b956ba8a790904539c9d23286305c58766daaf47150bfbe'
ES_PIN='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'

def exact_suffix(record,parent,word):
    q=record.get('candidate_route') or {};txt=record.get('etymology_texts',[])
    if len(txt)!=1 or not isinstance(txt[0],str):return None
    if q.get('construction')!='De '+parent or q.get('key')!=['es',parent] or q.get('method')!='affix' or q.get('pin')!=ES_PIN or q.get('language')!='es' or q.get('word')!=word or q.get('link')!=[parent,parent+'#Español']:return None
    m=re.fullmatch(r'De '+re.escape(parent)+r' y el sufijo (-[a-záéíóúüñ]+)\.?',txt[0])
    if not m:return None
    loc=record.get('source_locus')
    if not isinstance(loc,list) or len(loc)!=5 or loc[0]!='es' or loc[1]!=q.get('raw_sha256') or loc[2]!=1 or len(loc[3])!=64:return None
    if record.get('review_rule')!='retained_national_base_explicit_native_formation' or record.get('edition_role')!='pinned_supplement_not_replacement':return None
    return m.group(1)

def run(a):
    check(a.index,INDEX_SHA);check(a.base,BASE_SHA);check(a.frequency,FREQUENCY_SHA)
    for n,h in LOCKS.items():check(a.source/n,h)
    sys.path.insert(0,str(a.work));from model_frequency_proof_gate import select
    sys.path.insert(0,str(a.auto));from automatic_frequency import recalc
    src=dbread(a.index);b=dbread(a.base);f=dbread(a.frequency)
    protected={i for i, in src.execute('select id from residual')};already={i for i, in src.execute('select membership_id from binding')}
    pending={i:json.loads(p) for i,p in src.execute('select id,payload from intake_identity order by id') if i not in already and i not in protected}
    decisions={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-decisions.jsonl.gz')}
    memberships={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-memberships.jsonl.gz')}
    evidence={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-evidence.jsonl.gz')}
    stats=collections.Counter();new={}
    for i,v in pending.items():
        x=memberships.get(i)
        if not x or x['language']!='es':continue
        stats['exact_spanish_admitted_intake_seen']+=1
        keys=('id','family','language','word','lexeme_id','sense_id','pos','decision_id','source_loci','evidence_ids','production')
        if any(x.get(k)!=v.get(k) for k in keys):raise ValueError('exact membership identity drift '+i)
        d=decisions[x['decision_id']]
        if d['status']!='admitted_experimental' or d['membership_id']!=i or d['evidence_ids']!=x['evidence_ids']:raise ValueError('not frozen admitted '+i)
        if len(x['evidence_ids'])!=1:stats['multiple_evidence_hold']+=1;continue
        e=evidence[x['evidence_ids'][0]];r=e['record'];p=r.get('prior_confirmed_specific_correspondence')
        if not p:stats['no_exact_parent_scope']+=1;continue
        if (e['family'],e['language'],e['word'])!=(v['family'],v['language'],v['word']):raise ValueError('evidence identity drift '+i)
        suffix=exact_suffix(r,p['word'],v['word'])
        if not suffix:stats['not_single_documented_later_suffix']+=1;continue
        if r['source_locus'] not in v['source_loci'] or x['gloss'] not in r['glosses'] or v['pos']!=r['candidate_route']['pos']:raise ValueError('reading mismatch '+i)
        if p['id'] in protected:stats['protected_parent_hold']+=1;continue
        row=src.execute('select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.id=?',(p['id'],)).fetchone()
        if not row:stats['parent_first_component_not_documented']+=1;continue
        if row[:5]!=(p['lexeme_id'],p['sense_id'],v['family'],'es',p['word']):raise ValueError('parent mismatch '+i)
        kind=b.execute('select kind from query_metadata where id=?',(v['family'].replace(':family:',':element:'),)).fetchone()
        if kind!=('root',):stats['nonroot_hold']+=1;continue
        pp=json.loads(row[-1]);component=pp.get('documented_first_component')
        if not component or pp.get('documented_model')!=row[5]:raise ValueError('parent component drift '+i)
        if src.execute('select family,language from model where id=?',(row[5],)).fetchone()!=(v['family'],'es'):raise ValueError('model scope drift '+i)
        prof=src.execute('select language,word,F_lower,F_upper,payload from ipm_lexeme where id=?',(v['lexeme_id'],)).fetchone()
        if not prof or prof[:2]!=('es',v['word']):raise ValueError('frequency identity drift '+i)
        new[i]=dict(v,scope=i,lexeme=v['lexeme_id'],sense=v['sense_id'],authority='fixed_642_exact_reviewed_serial_suffix',first_component_proven=True,documented_model=row[5],documented_first_component=component,development_only=True,frequency_transferred=False,membership_changed=False,parent_membership_id=p['id'],parent_lexeme_id=row[0],parent_sense_id=row[1],later_suffix=suffix,source_locus=r['source_locus'],source_packet_sha256=LOCKS['stage642-intake-followup-evidence.jsonl.gz'],exact_documentary_record=e,original_confirmed_membership=x,frequency_F=list(prof[2:4]))
    if a.out.exists():raise FileExistsError(a.out)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.model-completion-') as tmp:
        dst=Path(tmp)/'index.sqlite';c=sqlite3.connect(dst);src.backup(c);c.execute('pragma foreign_keys=on')
        profiles={i:(lo,hi,json.loads(p)['typed_frequency']) for i,lo,hi,p in c.execute('select id,F_lower,F_upper,payload from ipm_lexeme')}
        for i,r in sorted(new.items()):
            value=(r['lexeme'],r['language'],r['word']);c.execute('insert or ignore into lexical_identity values(?,?,?)',value)
            if c.execute('select * from lexical_identity where id=?',(r['lexeme'],)).fetchone()!=value:raise ValueError('lexeme drift')
            c.execute('insert into membership values(?,?,?,?,?,?)',(i,r['lexeme'],r['sense'],r['family'],r['language'],canon(r)))
            c.execute('insert into binding values(?,?,?,?,?)',(i,r['documented_model'],*profiles[r['lexeme']]))
            c.execute('insert or ignore into ipm_scope values(?,?,?)',('binding',i,r['lexeme']))
            c.execute('insert into evidence_event(payload) values(?)',(canon({'type':'exact_fixed642_later_suffix_reuse','record':r}),))
        # Recompute using the already materialized IPM profiles; no additional corpus scan.
        for i,lex in c.execute('select id,lexeme_id from membership').fetchall():c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id=?',(*profiles[lex],i))
        bound={i for i, in c.execute('select membership_id from binding')};pools=collections.defaultdict(dict);rows=[]
        for i,p in f.execute('select scope,payload from pending order by scope'):
            r=json.loads(p)
            if i not in bound:pools[r['family'],r['language']][i]=r
        groups=collections.defaultdict(lambda:collections.defaultdict(list))
        for i,lex,s,w,mid in c.execute('select m.id,m.lexeme_id,m.sense_id,l.word,b.model_id from membership m join binding b on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id order by m.id'):groups[mid][lex].append((i,s,w))
        outside_path=a.work/'cross-source-model-frontier-ranking.jsonl.gz';outside={r['model']:r for r in gzrows(outside_path)}
        source_cfg=collections.defaultdict(dict)
        for i,l,p in c.execute('select id,language,payload from ipm_source'):source_cfg[l][i]=json.loads(p)['lock']
        spell={}
        for l,w,p in f.execute('select language,word,payload from spelling'):spell[l,w]=json.loads(p)['F_spelling_bound'][1]
        totals=collections.Counter();langs=collections.defaultdict(collections.Counter)
        for mid,fam,l,p in c.execute('select id,family,language,payload from model order by id').fetchall():
            m=json.loads(p);cand=[]
            for lex,g in sorted(groups[mid].items()):
                lo,hi,typed=profiles[lex];cand.append(dict(lexeme=lex,word=g[0][2],F=[lo,hi],exact_lexeme_frequency=typed,scopes=[x[0] for x in g],senses=[x[1] for x in g]))
            proof=select(mid,[dict(scope=x['lexeme'],lexeme=x['lexeme'],model=mid,F=x['F'],confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=x['exact_lexeme_frequency'],excluded=False) for x in cand],True)
            floor=max((x['F'][0] for x in cand if x['exact_lexeme_frequency']),default=0);op=[];bounded=[]
            for i,r in sorted(pools[fam,l].items()):
                hi=min(profiles[r['lexeme']][1],r.get('F_upper',100));(bounded if hi<floor else op).append(i)
            oo=[];ob=[];oe=[]
            for x in outside.get(mid,{}).get('observed_outside_candidates',[]):
                if x['every_observed_reading_is_excluded_from_this_model_only'] or x['every_observed_reading_is_grammatical_or_owner_excluded']:oe.append(x['key']);continue
                hi=min(x['highest_observed_ceiling'],max((spell.get((l,z['word']),100) for z in x['observations']),default=100));(ob if hi<floor else oo).append(x['key'])
            po=[]
            for k in ('archive_open','newer_open','outside_open'):
                for r in (m.get('prior_frontier') or {}).get(k,[]):
                    if r.get('scope') not in bound and r.get('upper_F',100)>=floor:po.append(r)
            winner=proof['representative_lexeme'];finite=winner if not op else None;captured=finite if not oo and not po and mid in outside else None
            rep=None;conditional=None
            if winner:
                x=next(x for x in cand if x['lexeme']==winner);r=json.loads(c.execute('select payload from membership where id=?',(x['scopes'][0],)).fetchone()[0]);rep=dict(lexeme=winner,scope=x['scopes'][0] if len(x['scopes'])==1 else None,sense=x['senses'][0] if len(x['senses'])==1 else None,word=x['word'],F=x['F'],first_component=r['documented_first_component'],supporting_scopes=x['scopes'])
            elif len(cand)==1:conditional=cand[0]
            prior=json.loads(f.execute('select payload from model where id=?',(mid,)).fetchone()[0]);before=prior['documented_winner']
            rank=dict(model=mid,family=fam,language=l,documented_proof=proof,documented_winner=winner,admitted_finite_winner=finite,captured_finite_winner=captured,F_floor=floor,admitted_open=op,admitted_bounded=bounded,outside_open=oo,outside_bounded=ob,outside_excluded=oe,previous_open=po,global_certified=False)
            m.update(candidates=cand,proof=proof,working_representative=rep,conditional_representative=conditional,frequency_replay_rank=rank,unassigned_intake_competitors=[x for x in m.get('unassigned_intake_competitors',[]) if x['scope'] not in bound],status='selected_documented_subpool_pending_full_frontier' if rep else 'sole_documented_lexeme_frequency_unconfirmed' if conditional else 'unresolved_documented_frequency_or_membership',frontier_replay_required=True)
            c.execute('update model set payload=? where id=?',(canon(m),mid));rows.append(rank)
            d=collections.Counter(models=1,active_models=bool(cand),working=bool(winner),conditional=bool(conditional),admitted_finite=bool(finite),captured_finite=bool(captured),new_working=bool(winner and winner!=before),withdrawn_working=bool(before and before!=winner),bounded_comparisons=len(bounded));totals.update(d);langs[l].update(d)
        c.commit()
        if c.execute('pragma integrity_check').fetchall()!=[('ok',)] or c.execute('pragma foreign_key_check').fetchall():raise ValueError('integrity')
        for table in ('residual','intake_identity','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source'):
            import itertools
            q='select * from '+table+' order by '+','.join(str(k+1) for k in range(len(c.execute('pragma table_info('+table+')').fetchall())))
            sentinel=object()
            if not all(x==y for x,y in itertools.zip_longest(src.execute(q),c.execute(q),fillvalue=sentinel)):raise ValueError('frozen table changed '+table)
        assert len(bound)==len(already)+len(new)
        c.close();src.close();b.close();f.close()
        tmp=Path(tmp);write(tmp/'exact-suffix-delta.jsonl.gz',[new[k] for k in sorted(new)]);write(tmp/'model-rank.jsonl.gz',rows);write(tmp/'remaining-model-scopes.jsonl.gz',[r for k in sorted(pools) for _,r in sorted(pools[k].items())])
        receipt=dict(schema='stage643-fixed642-serial-suffix-replay/1',source_locks=LOCKS,input_index_sha256=INDEX_SHA,base_sha256=BASE_SHA,frequency_sha256=FREQUENCY_SHA,source_commit='edfb2c55858d208c6d3c9fb97accc63f030b8d6d',outside_sha256=digest(outside_path),new_bindings=len(new),new_lexemes=len({r['lexeme'] for r in new.values()}),affected_models=len({r['documented_model'] for r in new.values()}),bindings=len(bound),remaining_admitted=sum(r['authority']!='owner_model_pending' for p in pools.values() for r in p.values()),remaining_owner=sum(r['authority']=='owner_model_pending' for p in pools.values() for r in p.values()),screen=dict(stats),totals=dict(totals),languages={k:dict(v) for k,v in sorted(langs.items())},global_certified=0,membership_changes=0,protected_changes=0,production_changed=False,output_hashes={p.name:digest(p) for p in sorted(tmp.iterdir())})
        (tmp/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');os.rename(tmp,a.out);print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','base','source','frequency','work','auto','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
