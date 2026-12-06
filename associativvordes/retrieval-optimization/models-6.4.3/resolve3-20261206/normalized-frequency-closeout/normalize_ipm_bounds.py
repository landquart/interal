#!/usr/bin/env python3
"""Research-only bounds on observed normalized approved-list entries.
The existing lookup trims, lowercases and NFC-normalizes. Missing normalized
keys remain unknown. No allocation of aggregate mass to homonyms or senses.
"""
import argparse,collections,contextlib,itertools,json,math,os,sqlite3,tempfile,unicodedata
from pathlib import Path
from full_scan import canon,sha,check,scan_source,recalc,meet,gzwrite
from resolve_head_ipm import rank_update,TABLES
BASE='5e5988aff318081a713d66cc93074a02e1fe3807e18d33bd6e078711e6d1d1ae'
LOADER_COMMIT='92e5ab212b2768a065bbe686276201668c46e159'
LOADER_BLOB='3d09268f0a50c143781585286ac94b3f9e592db3'
def require(cond,msg):
 if not cond: raise ValueError(msg)
def key(w):return unicodedata.normalize('NFC',w.strip().lower())
def cap(word,obs):
 rows=obs['exact_rows']+obs['variant_rows']
 if not any(key(r[1])==key(word) for r in rows):return None
 require(len({r[0] for r in rows})==len(rows),'duplicated source rank')
 require(all(math.isfinite(r[2]) and r[2]>=0 for r in rows),'bad source IPM')
 return math.fsum(r[2] for r in rows)
def run(base,folder,out):
 require(sha(base)==BASE,'input lock');require(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();old=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');old.backup(c);c.execute('pragma foreign_keys=on');cfg={i:json.loads(p)['lock'] for i,p in old.execute('select id,payload from ipm_source order by id')};stats=collections.Counter();proofs=[];held=[];changed=set();targets=collections.defaultdict(list);bylex=collections.defaultdict(list);source_receipts={}
  for i,s,l,w,lo,p in old.execute('select a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.ipm_upper is null order by a.lexeme_id,a.source_id'):
   o=json.loads(p);require(o['source_sha256']==cfg[s]['sha256'],'source pin mismatch');v=cap(w,o)
   if v is not None:targets[s].append((i,l,w,lo,o,v))
  for s,lock in sorted(cfg.items()):
   p=folder/s;check(p,lock['sha256'],lock['bytes']);ts=targets[s];source_receipts[s]={'sha256':lock['sha256'],'records':lock['records'],'targets':len(ts)}
   if not ts:continue
   fresh=scan_source(lock,p,{x[2] for x in ts})
   for i,l,w,lo,o,v in ts:
    require(fresh[w]==o and cap(w,fresh[w])==v,'raw source observation drift')
    if v<lo:stats['prior_lower_conflict']+=1;continue
    bylex[i].append({'evidence_id':f'stage643-normalized-list-upper:{i}:{s}','lexeme':i,'language':l,'word':w,'source':s,'source_sha256':lock['sha256'],'loader_commit':LOADER_COMMIT,'loader_blob':LOADER_BLOB,'IPM':[lo,v],'prior_IPM':[lo,None],'scope':'approved_list_NFC_lower_observed_bucket_upper_not_corpus_token_or_sense','raw_rows':o['exact_rows']+o['variant_rows'],'sense_IPM_certified':False,'original_token_level_POS_certified':False})
   print(s,len(ts),flush=True)
  c.execute('create table stage643_normalized_list_upper(lexeme_id text not null,source_id text not null,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for i,new in sorted(bylex.items()):
   l,w,lo,hi,p=old.execute('select language,word,F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();v=json.loads(p);ipm=dict(v['IPM'])
   if v.get('conflicts'):held.append({'lexeme':i,'word':w,'reason':'prior_frequency_conflict','candidate_source_count':len(new)});continue
   try:
    for r in new:ipm[r['source']]=meet(ipm[r['source']],r['IPM'])
    f,cats=recalc({s:cfg[s] for s in ipm},ipm);final=meet(f,[lo,hi])
    for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
   except ValueError as exc:held.append({'lexeme':i,'word':w,'reason':str(exc),'candidate_source_count':len(new)});continue
   require(final[0]==lo and final[1]<=hi,'not a conservative upper-bound increment');v.update(IPM=ipm,source_F=f,categories=cats,F=final)
   for r in new:
    s=r['source'];row=c.execute('select evidence,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone();ev=json.loads(row[0]);require(row[1] is None,'unexpected point');ev.setdefault('proofs',[]).append(r);v.setdefault('source_evidence',[]).append(r)
    q=c.execute('update ipm_lexeme_source set ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=? and ipm_upper is null',(ipm[s][1],'bounded_normalized_list_aggregate',canon(ev),i,s));require(q.rowcount==1,'source update drift');c.execute('insert into stage643_normalized_list_upper values(?,?,?)',(i,s,canon(r)));proofs.append(r);stats[l+':bounds']+=1
   c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,canon(v),i));c.execute('update binding set F_lower=?,F_upper=? where membership_id in (select id from membership where lexeme_id=?)',(*final,i));rp=json.loads(c.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);rp.update(F=final,IPM=ipm,source_F=f,categories=cats);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(rp),i));changed.add(i);stats['narrowed_F']+=final[1]<hi
  c.execute('update direct_preferred_model set F_lower=(select F_lower from ipm_lexeme where id=lexeme_id),F_upper=(select F_upper from ipm_lexeme where id=lexeme_id)')
  c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
  freq={i:([lo,hi],bool(json.loads(p)['typed_frequency'])) for i,lo,hi,p in c.execute('select id,F_lower,F_upper,payload from ipm_lexeme')};ranks={};gains=[];remaining=[]
  for tab,name in TABLES.items():
   records=[];cnt=collections.Counter()
   for mid,p in old.execute('select model,payload from '+tab+' order by model'):
    r,prev,oldposs=rank_update(json.loads(p),freq);win=r['documented_representative'];poss=r['possible_documented_representatives'];cnt['unique' if win else 'multiple' if poss else 'empty']+=1;cnt['candidate_eliminations']+=len(oldposs)-len(poss);cnt['strict_recorded_pool']+=r['strict_representative_within_documented_and_recorded_residual_pool'] is not None;cnt['captured_prior_coverage']+=r['captured_representative_with_previous_coverage'] is not None
    if win and prev is None:gains.append({'table':tab,'model':mid,'lexeme':win,'F':freq[win][0],'previous_candidates':sorted(oldposs)})
    if not win and tab=='stage643_model_rank':remaining.append({'model':mid,'family':r['family'],'language':r['language'],'candidates':[x for x in r['documented_candidates'] if x['lexeme'] in poss],'reason':'no_confirmed_candidate' if not poss else 'overlapping_F_intervals','global_certified':False})
    records.append(r);c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid))
   gzwrite(d/name,records);ranks[tab]=dict(cnt)
  c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
  for t in ['membership','lexical_identity','model','residual','owner_model_resolution','intake_identity','archive_group','evidence_event','ipm_source','ipm_spelling','stage643_ipm_rescan','stage643_spelling_rescan','stage643_working_formation','direct_model_review','restored_binding_provenance','suspended_experimental_binding']:
   n=len(old.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(a==b for a,b in itertools.zip_longest(old.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t)
  require(c.execute('select membership_id,model_id from binding order by 1').fetchall()==old.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identity drift')
  for name,rows in [('new-IPM-upper-evidence.jsonl.gz',proofs),('held-conflicts.jsonl.gz',held),('new-representatives.jsonl.gz',gains),('remaining-models.jsonl.gz',remaining)]:gzwrite(d/name,rows)
  gzwrite(d/'all-lexeme-source-IPM.jsonl.gz',({'lexeme':i,'source':s,'IPM':[lo,hi],'state':state,'lexical_point_ipm':point,'raw_observation':json.loads(o)} for i,s,lo,hi,state,point,o in c.execute('select a.lexeme_id,a.source_id,a.ipm_lower,a.ipm_upper,a.state,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) order by 1,2')))
  gzwrite(d/'lexeme-F.jsonl.gz',(json.loads(p) for p, in c.execute('select payload from stage643_frequency_replay order by lexeme_id')))
  gzwrite(d/'frequency-assignment.jsonl.gz',({'scope':m,'source':s,'lexeme':i,'IPM':[lo,hi],'lexical_point_ipm':pt,'observed_spelling_ipm':o,'state':st} for m,s,i,lo,hi,pt,o,st in c.execute('select * from stage643_membership_ipm order by scope,source_id')))
  counts=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null),sum(ipm_lower=ipm_upper) from ipm_lexeme_source').fetchone();c.close();old.close();require(sha(base)==BASE,'input changed')
  r={'schema':'stage643-normalized-approved-list-upper/1','input_index_sha256':BASE,'sources':source_receipts,'counts':dict(stats),'updated_lexemes':len(changed),'new_upper_bounds':len(proofs),'held_conflicts':len(held),'rank_counts':ranks,'frequency_counts':dict(zip(['pairs','unknown_upper','lexical_points_total','equal_bounds'],counts)),'scope':'research projection of approved-list spelling lookup, not original token/sense frequency or proof of unlisted aliases','owner_decisions_changed':0,'membership_changes':0,'binding_changes':0,'sense_IPM_certified':False,'global_certified':0,'production_changed':False,'stage_completed':False,'output_hashes':{p.name:sha(p) for p in sorted(d.iterdir())}}
  (d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.source_root,a.out)))
