#!/usr/bin/env python3
"""Apply source-locked recorded-spelling bounds and close the recorded rank ledger.
No imputation of lexical points, no formation or membership edits.
"""
import argparse,collections as C,itertools,json,math,sqlite3,os,tempfile
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,meet,recalc,broad
from recorded_pool import classify
from resolve_head_ipm import rank_update
from recover_caps import need
BASE="23686129e014cb96fa821384a7a3a34242f40120e02c3444cf0af26ddd721771"
FLOOR_BASE="ecca53f4dda0847a79b7c3901b0fa0e3990fe47655bfc35b38a365b181a4c651"
from wac_envelope import nkey
TABLES={'stage643_model_rank':'F-only-representatives.jsonl.gz','stage643_working_rank':'working-F-only-representatives.jsonl.gz'}
def read_caps(folders,cfg):
 caps={};proofs={};held=[]
 for folder in folders:
  r=json.loads((folder/'receipt.json').read_text());need(r['input_index_sha256']==BASE,'base pin')
  for p in r['sources']:
   s=p['source'];need(s in cfg and s not in proofs,'source roster')
   if p.get('held'):held.append(p);continue
   check(folder/p['file'],p['sha256']);proofs[s]=p;den=p['proof']['normalizer'];need(den>0,'denominator')
   n=0
   for row in gzread(folder/p['file']):
    n+=1;k=(row['language'],row['word'],s);need(k not in caps and row['source']==s and row['language']==cfg[s]['language'] and row['approved_sha256']==cfg[s]['sha256'],'cap identity')
    vals=[]
    for z in row['raw_buckets']:
     count=z[-2];upper=z[-1];need(isinstance(count,int) and count>=0 and upper==((count*10**12+den-1)//den)/1e6,'raw count normalization');vals.append(upper)
    conditional='cutoff_floor_on_upper' in row
    key=nkey if conditional else broad
    floor=row.get('cutoff_floor_on_upper',0)
    if conditional:
     need(p['proof']['approved_alpha_buckets']==p['proof']['approved_alpha_buckets_dominated'] and not p['proof']['held_keys'],'all observed buckets dominated')
     need(p['proof']['approved_integer_total']==den and p['proof']['approved_minimum_count']==100 and floor==((100*10**12+den-1)//den)/1e6,'cutoff proof')
     need(row['normalization_key']==key(row['word']) and all(key(z[1])==row['normalization_key'] for z in row['raw_buckets']) and len({z[0] for z in row['raw_buckets']})==len(row['raw_buckets']),'raw normalization scope')
    need(all(key(x[0])==key(row['word']) and x[1]>=0 for x in row['approved_broad_rows']),'approved broad scope')
    need(row['IPM_upper']==max(floor,math.fsum(vals),math.fsum(x[1] for x in row['approved_broad_rows'])) and row['original_absent']==(not row['raw_buckets']),'cap arithmetic');
    if not row["original_absent"]:caps[k]=row
   need(n==p['rows'],'cap row count')
 return caps,proofs,held

def apply_cap(iv,cap):return meet(iv,[0,cap])
def envelope_witnesses(pool,possible):
 # Witnesses demonstrate insufficiency of the stored independent F intervals, not observed IPM.
 return [{'candidate':i,'candidate_at_upper':pool[i][1],'max_other_lower':max((v[0] for j,v in pool.items() if j!=i),default=0),'interpretation':'interval-envelope witness only; not an observed joint corpus distribution'} for i in possible]
def read_floors(folder,cfg):
 if folder is None:return {},None
 r=json.loads((folder/'receipt.json').read_text());need(r['input_index_sha256']==FLOOR_BASE,'floor base pin');check(folder/'surface-floors.jsonl.gz',r['output_sha256']);res={}
 for x in gzread(folder/'surface-floors.jsonl.gz'):
  s=x['source'];k=(x['lexeme'],s);need(k not in res and x['source_sha256']==cfg[s]['sha256'] and x['language']==cfg[s]['language'],'floor identity');need(x['raw_preimage_sha256']==r['source_proofs'][s]['proof']['preimages_sha256'] and x['den']==r['source_proofs'][s]['proof']['normalizer'],'floor source proof');rows=x['all_contributors'];u=[z['row'] for z in x['unambiguous_contributors']];need(all(z in rows for z in u) and len({z[0] for z in u})==len(u),'floor contributor identity');need(sum(z[3] for z in u)==x['original_count'] and x['IPM_lower']==x['original_count']*10**12//x['den']/10**6,'floor arithmetic');need(x['IPM_lower']<=x['approved_IPM'] and not x['sense_IPM_certified'],'floor scope');res[k]=x
 need(len(res)==r['counts'].get('new_lower',0),'floor census');return res,r

def run(base,external,folders,out,floors=None):
 check(base,BASE);need(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');cfg={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};caps,proofs,heldsources=read_caps(folders,cfg);floor_rows,floor_receipt=read_floors(floors,cfg);bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}};held=[];updates=[];counts=C.Counter();scope='conditional original normalization and dictionary-head bounds; not token-level POS or sense';source_changes=C.Counter()
  c.execute('create table stage643_surface_lemma_bound (lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for i,l,w,lo,hi,p in a.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'):
   v=json.loads(p);ipm=dict(v['IPM']);new=[]
   if v.get('conflicts'):counts['prior_conflict_lexemes']+=1;continue
   try:
    for s,iv in sorted(ipm.items()):
     q=caps.get((l,w,s))
     fl=floor_rows.get((i,s))
     if q is None and fl is None:continue
     z=apply_cap(iv,q['IPM_upper']) if q is not None else iv
     if fl is not None:
      need((fl['word'],fl['language'])==(w,l),'floor lexeme scope')
      need(iv[0]>=fl['prior_IPM'][0] and (fl['prior_IPM'][1] is None or iv[1] is not None and iv[1]<=fl['prior_IPM'][1]),'floor predecessor interval')
      z=meet(z,[fl['IPM_lower'],None])
     if z==iv:continue
     pt=a.execute('select lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0];need(pt is None,'attempt to change lexical point')
     new.append(dict(lexeme=i,source=s,word=w,language=l,prior_IPM=iv,IPM=z,raw_envelope=q,surface_floor=fl,source_proof_sha256=proofs[s]['sha256'] if q is not None else None,scope=scope,sense_IPM_certified=False));ipm[s]=z
    if not new:continue
    f,cats=recalc(bylang[l],ipm);final=meet(f,[lo,hi])
    for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
   except ValueError as exc:held.append(dict(lexeme=i,language=l,word=w,reason=str(exc)));continue
   for x in new:
    s=x['source'];iv=x['IPM'];ev=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);ev.setdefault('proofs',[]).append(x);v.setdefault('source_evidence',[]).append(x);c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*iv,'bounded_original_surface_and_normalization',canon(ev),i,s));c.execute('insert into stage643_surface_lemma_bound values(?,?,?)',(i,s,canon(x)));updates.append(x);source_changes[s]+=1;counts['unknown_to_finite']+=x['prior_IPM'][1] is None and x['IPM'][1] is not None;counts['lower_tightened']+=x['IPM'][0]>x['prior_IPM'][0]
   v.update(IPM=ipm,source_F=f,categories=cats,F=final);c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,canon(v),i));c.execute('update binding set F_lower=?,F_upper=? where membership_id in (select id from membership where lexeme_id=?)',(*final,i));rp=json.loads(c.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);rp.update(F=final,IPM=ipm,source_F=f,categories=cats);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(rp),i));counts['changed_lexemes']+=1
  c.execute('update direct_preferred_model set F_lower=(select F_lower from ipm_lexeme where id=lexeme_id),F_upper=(select F_upper from ipm_lexeme where id=lexeme_id)');c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
  ex={}
  for x in gzread(external):
   l,w=x['language'],x['word'];y=dict(x);ipm=dict(x['IPM']);new=[]
   for s,iv in sorted(ipm.items()):
    q=caps.get((l,w,s))
    if q is not None:
     z=apply_cap(iv,q['IPM_upper']);ipm[s]=z
     if z!=iv:new.append(dict(source=s,prior_IPM=iv,IPM=z,source_proof_sha256=proofs[s]['sha256']));counts['external_caps_tightened']+=1
   f,_=recalc(bylang[l],ipm);need(f[1]<=x['F_upper']+1e-10,'external rank regression');y.update(IPM=ipm,F_upper=min(f[1],x['F_upper']),original_caps=new);ex[l,w]=y
  need(len(ex)==5897,'external roster');gzwrite(d/'external-spelling-bounds.jsonl.gz',(v for k,v in sorted(ex.items())))
  freq={i:([lo,hi],bool(json.loads(p)['typed_frequency'])) for i,lo,hi,p in c.execute('select id,F_lower,F_upper,payload from ipm_lexeme')};internal=dict(c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id'));source_intervals={i:json.loads(p)['IPM'] for i,p in c.execute('select id,payload from ipm_lexeme')};stats={};ledger=[]
  c.execute('create table stage643_surface_model_disposition(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
  for tab,name in TABLES.items():
   rr=[];cnt=C.Counter()
   for mid,p in a.execute('select model,payload from '+tab+' order by model'):
    r,prev,oldposs=rank_update(json.loads(p),freq);pr=classify(r,ex,internal);winner=r['documented_representative'];poss=r['possible_documented_representatives'];pool={x['lexeme']:x['F'] for x in r['documented_candidates']};floor=max((x[0] for x in pool.values()),default=0);status=pr['status'];oldstrict=r['strict_representative_within_documented_and_recorded_residual_pool'];strict=pr['strict_recorded_representative'];need(not oldstrict or oldstrict==strict,'prior strict regression');r.update(strict_representative_within_documented_and_recorded_residual_pool=strict,current_recorded_pool_status=status,recorded_pool_proof_table='stage643_current_recorded_pool');cnt[status]+=1;cnt['new_documented_winners']+=bool(winner and not prev);cnt['new_recorded_winners']+=bool(strict and not oldstrict);cnt['eliminated_documented_candidates']+=len(oldposs)-len(poss)
    unresolved=[]
    if not winner:
     for i in poss:
      iv=source_intervals[i];unresolved.append(dict(lexeme=i,F=pool[i],unknown_upper_sources=[s for s,z in iv.items() if z[1] is None],nonpoint_sources={s:z for s,z in iv.items() if z[0]!=z[1]}))
    external_blockers=[dict(candidate=q[1],F_upper=q[-1],nonpoint_sources=ex[r['language'],q[1].split('\t',1)[0]]['IPM']) for q in pr['unbounded_or_overlapping_recorded_competitors'] if q[0]=='external']
    z=dict(rank_table=tab,model=mid,family=r['family'],language=r['language'],status=status,documented_representative=winner,strict_recorded_representative=strict,documented_candidates=r['documented_candidates'],possible_documented_representatives=poss,dominance_floor=floor,interval_envelope_witnesses=envelope_witnesses(pool,poss) if len(poss)>1 else [],unresolved_documented_source_intervals=unresolved,recorded_competitors=pr['recorded_competitors'],recorded_competitor_blockers=pr['unbounded_or_overlapping_recorded_competitors'],external_blocker_source_intervals=external_blockers,coverage_recheck_required=r['new_or_changed_model_competitor_coverage_requires_recheck'],proof_scope=scope,global_certified=False);ledger.append(z);c.execute('insert into stage643_surface_model_disposition values(?,?,?)',(tab,mid,canon(z)));c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(pr),tab,mid));c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid));rr.append(r)
   stats[tab]=dict(cnt);gzwrite(d/name,rr)
  gzwrite(d/'model-dispositions.jsonl.gz',ledger);gzwrite(d/'applied-IPM-caps.jsonl.gz',updates);gzwrite(d/'held-conflicts.jsonl.gz',held);c.commit();need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');mutable={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model','stage643_current_recorded_pool',*TABLES};frozen=0
  for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
   if t in mutable:continue
   n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));need(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t);frozen+=1
  need(a.execute('select membership_id,model_id from binding order by 1').fetchall()==c.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identity drift');need(a.execute('select lexeme_id,source_id,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source order by 1,2').fetchall()==c.execute('select lexeme_id,source_id,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source order by 1,2').fetchall(),'point drift');n=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null),sum(ipm_lower=ipm_upper) from ipm_lexeme_source').fetchone();nulls=dict(c.execute('select source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by 1'));a.close();c.close();check(base,BASE);r=dict(schema='stage643-conditional-surface-lifcach/1',surface_floor_receipt=floor_receipt,input_index_sha256=BASE,external_input_sha256=sha(external),sources=proofs,held_sources=heldsources,counts=dict(counts),changed_source_pairs=len(updates),source_changes=dict(source_changes),held_conflicts=len(held),rank_counts=stats,frequency_counts=dict(zip(['pairs','unknown_upper','lexical_points','equal_bounds'],n)),unknown_upper_by_source=nulls,model_dispositions=len(ledger),frozen_tables=frozen,production_changed=False,global_certified=0,stage_completed=False,recorded_scope_disposition_complete=True,output_hashes={p.name:sha(p) for p in sorted(d.iterdir())});(d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--external',type=Path,required=True);p.add_argument('--caps',nargs='+',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--floors',type=Path);a=p.parse_args();print(canon(run(a.index,a.external,a.caps,a.out,a.floors)))
