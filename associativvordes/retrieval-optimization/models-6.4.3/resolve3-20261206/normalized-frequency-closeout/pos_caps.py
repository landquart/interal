#!/usr/bin/env python3
"""Recover conservative POS ceilings from previously locked, reconciled corpora.
Never assigns POS aggregate as a point or changes membership or historical evidence.
"""
import argparse,collections,gzip,hashlib,itertools,json,math,os,sqlite3,tempfile
from pathlib import Path
from full_scan import canon,sha,recalc,meet,gzwrite
from resolve_head_ipm import rank_update,TABLES,require
PINS={'reconciled-positive-POS-scope-ceilings':'afcad3988bcd8169972e3f6c5405fb3f28fba14492295076e1e294c1d7160ca4','corpes-original-lemma-pos-scopes':'91166ccb68bafe84e21d080d0d0e408781c69fb773f2ef389ca09299dc401ecc','sharoff-ru-pos-scope-observations':'0d4172f47b3be01547b7484b0dfc498ded1a50f5018e6bf3df1a416c1b126218'}
def read(folder,name):
 b=gzip.open(folder/(name+'.jsonl.gz'),'rb').read();require(hashlib.sha256(b).hexdigest()==PINS[name],'POS proof lock');return list(map(json.loads,b.splitlines()))
def proposals(old,folder,cfg):
 rows=read(folder,'reconciled-positive-POS-scope-ceilings');lookup={}
 for name in ('corpes-original-lemma-pos-scopes','sharoff-ru-pos-scope-observations'):
  for x in read(folder,name):
   k=(name+'.jsonl.gz',x['lexeme_id'],x['sense_id'],x['approved_source_id']);require(k not in lookup,'duplicate POS scope');lookup[k]=x
 counts=collections.Counter();bylex=collections.defaultdict(list)
 for r in rows:
  if r['language'] not in ('es','ru'):continue
  i=r['lexeme'];m=old.execute('select lexeme_id,sense_id,family,language from membership where id=?',(r['scope'],)).fetchone()
  if m!=(i,r['sense'],r['family'],r['language']):counts['scope_not_current']+=1;continue
  if old.execute('select count(*) from membership where lexeme_id=?',(i,)).fetchone()[0]!=1:counts['multiple_scopes']+=1;continue
  for s,p in r['positive_POS_caps_only'].items():
   if p['evidence'] not in ('corpes-original-lemma-pos-scopes.jsonl.gz','sharoff-ru-pos-scope-observations.jsonl.gz'):continue
   x=lookup.get((p['evidence'],i,r['sense'],s));require(x and x['word']==r['word'] and x['language']==r['language'],'POS scope identity')
   if x['family'] not in (None,r['family']):counts['family_conflict']+=1;continue
   if r['language']=='es':
    require(x['source_status']=='reconciled_labeled_lemma_POS','CORPES source status');v=float(x['positive_lemma_POS_ipm']);require(math.isclose(v,math.fsum(float(t[3]) for t in x['exact_POS_loci']),rel_tol=1e-12),'CORPES POS sum')
   else:
    require(x['source_status'] in ('narrower_tag_observation','all_reconciled_frequency_at_requested_tag','merged_adjective_adverb_bin_only'),'Russian POS source status');v=float(x['measured_tag_ipm']);require(float(x['approved_exact_ipm'])==p['prior_approved_spelling_upper_IPM'],'Russian aggregate reconciliation')
   require(math.isclose(v,p['raw_POS_upper_IPM'],rel_tol=1e-7,abs_tol=1e-6),'prior POS cap mismatch')
   q=old.execute('select a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.lexeme_id=? and a.source_id=?',(i,s)).fetchone();require(q,'source row missing');lo,hi,pt,o=q;o=json.loads(o)
   if len(o['exact_rows'])!=1 or o['variant_rows'] or o['observed_exact_spelling_IPM']!=p['prior_approved_spelling_upper_IPM'] or o['source_sha256']!=cfg[s]['sha256']:counts['approved_literal_not_reconciled']+=1;continue
   # Preserve rounding tolerance in the approved six-decimal IPM scale.
   v=math.ceil(max(v,p['raw_POS_upper_IPM'])*1e6)/1e6
   if pt is not None or v<lo:counts['prior_point_or_lower_conflict']+=1;continue
   if hi is not None and v>=hi:counts['not_narrower']+=1;continue
   bylex[i].append({'evidence_id':f'stage643-reconciled-pos-upper:{i}:{s}','lexeme':i,'language':r['language'],'word':r['word'],'source':s,'source_sha256':cfg[s]['sha256'],'IPM':[lo,v],'prior_IPM':[lo,hi],'scope':'reconciled_exact_archive_POS_scope_upper_not_lexeme_point_or_sense','raw_POS_record':x,'raw_POS_record_pin':PINS[p['evidence'].removesuffix('.jsonl.gz')],'prior_ceiling_record':r,'sense_IPM_certified':False,'original_token_level_POS_certified':False})
 return bylex,counts

def run(base,folder,out,base_sha):
 require(sha(base)==base_sha,'input lock');require(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();old=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');old.backup(c);c.execute('pragma foreign_keys=on');cfg={i:json.loads(p)['lock'] for i,p in old.execute('select id,payload from ipm_source order by id')};stats=collections.Counter();proofs=[];held=[];changed=set();targets=collections.defaultdict(list);bylex=collections.defaultdict(list);source_receipts={}
  bylex,stats=proposals(old,folder,cfg);source_receipts={s:{'sha256':lock['sha256'],'records':lock['records']} for s,lock in cfg.items()}
  c.execute('create table stage643_reconciled_pos_upper(lexeme_id text not null,source_id text not null,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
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
    q=c.execute('update ipm_lexeme_source set ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=?',(ipm[s][1],'bounded_reconciled_POS_aggregate',canon(ev),i,s));require(q.rowcount==1,'source update drift');c.execute('insert into stage643_reconciled_pos_upper values(?,?,?)',(i,s,canon(r)));proofs.append(r);stats[l+':bounds']+=1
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
  counts=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null),sum(ipm_lower=ipm_upper) from ipm_lexeme_source').fetchone();c.close();old.close();require(sha(base)==base_sha,'input changed')
  r={'schema':'stage643-reconciled-pos-upper/1','input_index_sha256':base_sha,'sources':source_receipts,'counts':dict(stats),'updated_lexemes':len(changed),'new_upper_bounds':len(proofs),'held_conflicts':len(held),'rank_counts':ranks,'frequency_counts':dict(zip(['pairs','unknown_upper','lexical_points_total','equal_bounds'],counts)),'scope':'research POS upper bound for exact archived scope, not a point or sense allocation','owner_decisions_changed':0,'membership_changes':0,'binding_changes':0,'sense_IPM_certified':False,'global_certified':0,'production_changed':False,'stage_completed':False,'output_hashes':{p.name:sha(p) for p in sorted(d.iterdir())}}
  (d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--index-sha256',required=True);p.add_argument('--proof-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.proof_root,a.out,a.index_sha256)))
