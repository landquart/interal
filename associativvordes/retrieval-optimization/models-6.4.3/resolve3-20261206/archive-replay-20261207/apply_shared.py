#!/usr/bin/env python3
"""Reuse exact shared-head constraints in two isolated projections.
All source values and previous decisions remain traceable; no production promotion.
"""
import argparse,collections as C,itertools,json,os,sqlite3,tempfile
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,meet,recalc
from resolve_head_ipm import require,rank_update,TABLES
from recorded_pool import classify
PINS={'less_conditional':('ecca53f4dda0847a79b7c3901b0fa0e3990fe47655bfc35b38a365b181a4c651','21620a9c20b389422f940f77cd0feffaf11dc045306d42fcbfcbe33f93adfb79'),'conditional':('2d7ee6efab6aba4d7533af3335ea0dfe1918aca56e0599f68ac53b0fda47bf61','3ad7fe583787ef64b1f74d292a15efd47b1edf3f03205e83b40c137302d011d9')}

def common_slots(g):
 return set.intersection(*(set(t for s in g['scope_loci'][i] for t in s['slots']) for i in g['ids']))

def intersect_group(g,lex,cfg):
 ids=g['ids'];require(len(ids)>1 and bool(common_slots(g)),'no shared lexical sense locus');require(all(lex[i]['word']==g['word'] and lex[i]['language']==g['language'] and not lex[i].get('conflicts') and not lex[i].get('sense_IPM_certified') for i in ids),'lexical identity or scope');common=dict(lex[ids[0]]['IPM']);iv=lex[ids[0]]['F']
 for i in ids[1:]:
  require(set(common)==set(lex[i]['IPM']),'source roster');common={s:meet(z,lex[i]['IPM'][s]) for s,z in common.items()};iv=meet(iv,lex[i]['F'])
 f,cats=recalc({s:cfg[s] for s in common},common);iv=meet(f,iv)
 for i in ids:
  for _,z in lex[i].get('legacy_F_constraints',[]):iv=meet(iv,z)
 return common,f,cats,iv

def run(base,external,proof,out,lane):
 pin,ext=PINS[lane];check(base,pin);check(external,ext);require(not out.exists(),'output exists');out.parent.mkdir(exist_ok=True,parents=True)
 proof_receipt=json.loads((proof/'receipt.json').read_text());check(proof/'head-equivalences.jsonl.gz',proof_receipt['outputs']['head-equivalences.jsonl.gz']);groups=[g for g in gzread(proof/'head-equivalences.jsonl.gz') if common_slots(g)];require(len({i for g in groups for i in g['ids']})==sum(len(g['ids']) for g in groups),'overlapping identity groups')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');cfg={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};lex={i:json.loads(p) for i,p in a.execute('select id,payload from ipm_lexeme')};points={(i,s):p for i,s,p in a.execute('select lexeme_id,source_id,lexical_point_ipm from ipm_lexeme_source')};freq={i:(v['F'],bool(v['typed_frequency'])) for i,v in lex.items()};applied=[];held=[];linked=[];changed=set()
  c.execute('create table stage643_shared_head_identity(lexeme_id text primary key,payload text not null,foreign key(lexeme_id) references ipm_lexeme(id)) without rowid');c.execute('create table stage643_shared_head_bound(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for g in groups:
   ids=g['ids'];w=g['word'];l=g['language']
   try:
    common,f,cats,iv=intersect_group(g,lex,cfg)
    for i in ids:
     for m in g['scope_loci'][i]:require(a.execute('select lexeme_id from membership where id=?',(m['scope'],)).fetchone()==(i,),'scope drift')
   except ValueError as exc:held.append(dict(word=w,language=l,ids=ids,reason=str(exc)));continue
   # Identity-only proof excludes the previous projection's numeric changes.
   ident={k:g[k] for k in ('language','word','ids','head','scope_loci')};ident.update(shared_slots=sorted(common_slots(g)),same_head_not_sum=True)
   linked.append(ident)
   donor_ipm={j:dict(lex[j]['IPM']) for j in ids}
   for i in ids:
    c.execute('insert into stage643_shared_head_identity values(?,?)',(i,canon(ident)));v=lex[i];old=dict(v['IPM']);new=[]
    for s,z in sorted(common.items()):
     if z==old[s]:continue
     donors=[dict(lexeme=j,IPM=donor_ipm[j][s],lexical_point_ipm=points[j,s]) for j in ids];point=next((x['lexical_point_ipm'] for x in donors if x['lexical_point_ipm'] is not None and z[0]==z[1]==x['lexical_point_ipm']),None)
     require(points[i,s] is None,'prior point cannot change');ev=json.loads(a.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);q=dict(lexeme=i,language=l,word=w,source=s,source_sha256=cfg[s]['sha256'],prior_IPM=old[s],IPM=z,donors=donors,head=ident,lexical_point_ipm=point,scope='same_exact_pinned_dictionary_head_and_common_sense_slot',sense_IPM_certified=False,conditional_projection=lane,evidence_id=f'stage643-shared-head:{i}:{s}');ev.setdefault('proofs',[]).append(q);new.append(q);c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*z,point,'shared_head_point' if point is not None else 'shared_head_interval',canon(ev),i,s));c.execute('insert into stage643_shared_head_bound values(?,?,?)',(i,s,canon(q)));applied.append(q)
    if new or iv!=v['F']:
     v.setdefault('source_evidence',[]).extend(new);v.update(IPM=common,source_F=f,categories=cats,F=iv,typed_frequency=bool(v['typed_frequency'] or any(x['lexical_point_ipm'] is not None for x in new)));c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*iv,canon(v),i));c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id in (select id from membership where lexeme_id=?)',(*iv,int(v['typed_frequency']),i));rp=json.loads(a.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);rp.update(IPM=common,source_F=f,categories=cats,F=iv,typed_frequency=v['typed_frequency']);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(rp),i));freq[i]=(iv,v['typed_frequency']);changed.add(i)
  c.execute('update direct_preferred_model set F_lower=(select F_lower from ipm_lexeme where id=lexeme_id),F_upper=(select F_upper from ipm_lexeme where id=lexeme_id)');c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
  ex={(x['language'],x['word']):x for x in gzread(external)};require(len(ex)==5897,'external roster');internal=dict(c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id'));ledger=[];stats={};gains=[];overlap=C.Counter()
  c.execute('create table stage643_shared_head_disposition(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
  for tab,name in TABLES.items():
   cnt=C.Counter();rr=[]
   for mid,p in a.execute('select model,payload from '+tab+' order by model'):
    r,prev,oldposs=rank_update(json.loads(p),freq);pr=classify(r,ex,internal);winner=r['documented_representative'];poss=r['possible_documented_representatives'];strict=pr['strict_recorded_representative'];oldstrict=r['strict_representative_within_documented_and_recorded_residual_pool'];require(not oldstrict or oldstrict==strict,'strict regression');r.update(strict_representative_within_documented_and_recorded_residual_pool=strict,current_recorded_pool_status=pr['status']);cnt[pr['status']]+=1;cnt['new_documented_winners']+=bool(winner and not prev);cnt['new_recorded_winners']+=bool(strict and not oldstrict);cnt['eliminated_documented_candidates']+=len(oldposs)-len(poss)
    if winner and not prev:gains.append(dict(table=tab,model=mid,lexeme=winner,word=lex[winner]['word'],F=freq[winner][0]))
    if tab=='stage643_model_rank' and len(poss)>1:overlap['unknown_upper' if any(z[1] is None for i in poss for z in json.loads(c.execute('select payload from ipm_lexeme where id=?',(i,)).fetchone()[0])['IPM'].values()) else 'finite_overlap']+=1
    z={**pr,'rank_table':tab,'projection':lane};ledger.append(z);c.execute('insert into stage643_shared_head_disposition values(?,?,?)',(tab,mid,canon(z)));c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(pr),tab,mid));c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid));rr.append(r)
   stats[tab]=dict(cnt);gzwrite(d/name,rr)
  gzwrite(d/'model-dispositions.jsonl.gz',ledger);gzwrite(d/'applied-IPM-bounds.jsonl.gz',applied);gzwrite(d/'held-conflicts.jsonl.gz',held);gzwrite(d/'new-representatives.jsonl.gz',gains);gzwrite(d/'shared-head-identities.jsonl.gz',linked);c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');mutable={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model','stage643_current_recorded_pool',*TABLES};frozen=0
  for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
   if t in mutable:continue
   n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t);frozen+=1
  require(a.execute('select membership_id,model_id from binding order by 1').fetchall()==c.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identity drift');require(a.execute('select lexeme_id,source_id,observed_spelling_ipm from ipm_lexeme_source order by 1,2').fetchall()==c.execute('select lexeme_id,source_id,observed_spelling_ipm from ipm_lexeme_source order by 1,2').fetchall(),'raw observation drift');n=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null) from ipm_lexeme_source').fetchone();a.close();c.close();check(base,pin);r=dict(schema='stage643-shared-exact-head-replay/1',projection=lane,input_index_sha256=pin,external_input_sha256=ext,head_proof_sha256=proof_receipt['outputs']['head-equivalences.jsonl.gz'],groups=len(linked),changed_lexemes=len(changed),changed_source_pairs=len(applied),held_conflicts=len(held),rank_counts=stats,overlap_reasons=dict(overlap),frequency_counts=dict(zip(['pairs','unknown_upper','lexical_points'],n)),model_dispositions=len(ledger),frozen_tables=frozen,production_changed=False,global_certified=0,stage_completed=False,output_hashes={p.name:sha(p) for p in sorted(d.iterdir())});(d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--external',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--lane',choices=PINS,required=True);a=p.parse_args();print(canon(run(a.index,a.external,a.proof,a.out,a.lane)))
