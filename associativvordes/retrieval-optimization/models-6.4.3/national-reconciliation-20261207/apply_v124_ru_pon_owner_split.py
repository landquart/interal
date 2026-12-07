#!/usr/bin/env python3
"""Apply a source-exact owner-directed model split, preserving archived decisions and IPM."""
import argparse,copy,hashlib,json,math,sqlite3,sys,os,zipfile,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
PIN='3a4f0be2ed41340584f2b0086f90199f54a3de0780773564ca29ce1e228817fe'
OLD='stage643:model:pon:ru:prefix:together:con'
NEW={9222:'stage643:model:pon:ru:latin-pivot:componens',9223:'stage643:model:pon:ru:latin-pivot:compositio'}
FORM={9222:'present_participial_-nt-',9223:'action_or_result_noun_-tio'}
FAMILY='et11:family:pon'
X='stage643_owner_postroot_model_split'
RANK=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
sha=lambda a:hashlib.sha256(a if isinstance(a,bytes) else a.encode()).hexdigest()
def one(db,sql,args=()):
 x=db.execute(sql,args).fetchall(); require(len(x)==1,'wrong row multiplicity: '+sql);return x[0]
def proof(p,ar,cache,assets):
 require(digest(p)==PIN,'owner split evidence drift')
 z=json.loads(p.read_bytes())
 require(digest(ar)==z['etalon_sha256']=='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72','baseline archive altered')
 with zipfile.ZipFile(ar) as az:
  for t,rows in z['archive'].items():
   path=next((x for x in az.namelist() if x=='database/'+t+'.jsonl'),None)
   require(bool(path),'missing original archive member '+t)
   want={r['row']['id']:r for r in rows}
   for b in az.read(path).splitlines(keepends=True):
    try:v=json.loads(b)
    except ValueError:continue
    a=want.pop(v.get('id'),None)
    if a:require(a['row']==v and a['line_sha256']==sha(b.rstrip(b'\r\n')),'exact archive proof changed')
   require(not want,'archived record missing for '+t)
 require(digest(cache)=='667d8297eead4114b31d3776807bac31ca5e7479aebf8ac6b1b64f3fcef3fd68','pinned RU dictionary census drift')
 with sqlite3.connect(cache.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)as rd:
  for q in z['cache']:
   h,body=one(rd,'select sha256,body_z from raw where line=? and word=? and pos=?',(q['physical_line'],q['word'],q['pos']))
   b=zlib.decompress(body);j=json.loads(b)
   require(h==sha(b)==q['raw_sha256'] and j['etymology_text']==q['history'] and
     [dict(slot=i,id=a['id'],glosses=a['glosses'])for i,a in enumerate(j['senses'])]==q['senses'],'frozen exact etymology changed')
 for s,f in zip(z['original_sources'],('gramota.html','kuznetsov.html','vasmer-c.html','vasmer-r.html'),strict=True):
  require(digest(assets/f)==s['response_sha256'],'original recipient source pin differs')
 return z
def apply(db,z,lane):
 # Reads validate the exact old scopes and BOTH ranked mirrors before any edit.
 q,=[x for x in z['current'] if x['lane']==lane]
 require(q['current_merged_model']==OLD,'wrong legacy model')
 m=one(db,'select family,language,payload from model where id=?',(OLD,))
 require(m[:2]==(FAMILY,'ru') and not db.execute('select 1 from suspended_experimental_binding where model_id=?',(OLD,)).fetchone(),'scope not safely separable')
 src={}
 for a in q['exact_bindings']:
  i=int(a['membership'].split(':')[-1])
  si,le,fa,lg,p,f0,f1,tf=one(db,'select m.sense_id,m.lexeme_id,m.family,m.language,m.payload,b.F_lower,b.F_upper,b.typed_frequency from membership m join binding b on m.id=b.membership_id where m.id=? and b.model_id=?',(a['membership'],OLD))
  require((si,le,fa,lg,sha(p),[f0,f1],tf)==(a['sense'],a['lexeme'],FAMILY,'ru',a['membership_hash'],a['f'],a['typed_frequency'])
   and a['word']==z['proposal'][str(i)]['native_word'] and z['proposal'][str(i)]['suggested_new_stable_key']==NEW[i],
   'archived documented membership scope changed')
  f=one(db,'select word,F_lower,F_upper from ipm_lexeme where id=?',(le,))
  require(f==(a['word'],f0,f1),'active frequency mirror different')
  src[i]=(a,p)
 require(set(src)==set(NEW) and db.execute('select membership_id from binding where model_id=? order by membership_id',(OLD,)).fetchall()==[(src[i][0]['membership'],)for i in sorted(src)],'unexpected live legacy roster')
 require(not db.execute("select 1 from membership where id='et11:membership:9231' or lexeme_id='et11:lexeme:9231'").fetchone(),'prior archive exclusion was reopened')
 prior={}
 for t0 in q['exact_rank_mirrors']:
  t=t0['table']; require(t in RANK and t not in prior,'rank table')
  r=one(db,'select payload from '+t+' where model=?',(OLD,))[0]
  p=one(db,'select payload from stage643_current_recorded_pool where model=? and rank_table=?',(OLD,t))[0]
  k=json.loads(p)
  cmp0=[['external','композитор',55.65300519442191,55.65300519442191]]
  require((sha(r),sha(p),k['recorded_competitors'],k['strict_recorded_representative'])==
       (t0['rank_sha'],t0['pool_sha'],cmp0,None) and t0['current_row']==cmp0[0] and t0['ordinal']==0,
       'legacy known comparator scope changed')
  prior[t]=(r,p)
 require(set(prior)==set(RANK),'both rank mirrors required')
 require(not db.execute('select 1 from model where id in (?,?)',tuple(NEW.values())).fetchone(),'model collision')
 disjoint=dict(formative_models=[NEW[i]for i in sorted(NEW)],shared_ancestor='compōnō',bare_original_comparator=q['old_external_bare_rank'],
   exact_agent_proof=z['proposal']['9231'],archived_exclusion_decision=z['archive']['decisions'][-1],status='retain_unassigned_bare_comparator_no_cross_branch_transfer',
   rank_global_or_recorded_certificate_not_inferred=True,coverage_recheck_required=True)
 require(disjoint['archived_exclusion_decision']['row']['membership_id']=='et11:membership:9231','wrong protected archive pointer')
 db.execute('begin immediate')
 db.execute('create table '+X+'(legacy_model text primary key,payload text not null) without rowid')
 db.execute('insert into '+X+' values (?,?)',(OLD,canon(dict(lane=lane,authority='user_direct_correction',proof_sha256=PIN,original_model=m[2],
   original_rank=prior,original_membership_payloads={str(i):p for i,(a,p) in src.items()},
   exact_scope_lookup={a['membership']:NEW[i]for i,(a,p) in src.items()},unassigned_old_external=disjoint,
   no_broad_prefix_alias=True,authoritative_owner_rule='shared_prefix_not_sufficient_when_root_adjacent_formative_differs'))))
 for i,(a,p) in sorted(src.items()):
  new=NEW[i];l=a['lexeme'];s=a['membership'];f=a['f']
  assert all(math.isfinite(x)for x in f)and 0<=f[0]<=f[1]<=100
  source=z['proposal'][str(i)]
  rp=dict(model=new,family=FAMILY,language='ru',status='coverage_recheck_required_after_owner_model_split',
      historical_superseded_model=OLD,first_postroot_formative=FORM[i],donor=source['donor'],
      shared_prefix_not_a_model_merge_key=True,frontier_replay_required=True,
      candidates=[dict(F=f,exact_lexeme_frequency=bool(a['typed_frequency']),lexeme=l,scopes=[s],senses=[a['sense']],word=a['word'])],
      proof=dict(archived_scopes_retained=[l],possible_lexemes=[l],open_competitors=[],representative_lexeme=l,
         representative_scope=s,reason='singleton_documented_only_new_model_inventory_pending'),
      working_representative=None,conditional_representative=None,global_representative_certified=False,unassigned_intake_competitors=[])
  db.execute('insert into model values (?,?,?,?)',(new,FAMILY,'ru',canon(rp)))
  x=json.loads(p)
  # Do not rewrite archived donor data or lexical POS. Add the scoped, current decision.
  x.update(documented_model=new,prior_model_superseded_by_owner=OLD,
     first_postroot_formative=FORM[i],current_donor_branch=source['donor'],owner_model_split_proof_sha256=PIN)
  db.execute('update membership set payload=? where id=?',(canon(x),s))
  db.execute('update binding set model_id=? where membership_id=?',(new,s))
  for t in RANK:
   before=json.loads(prior[t][0])
   r=dict(before,model=new,documented_candidates=[z0 for z0 in before['documented_candidates'] if z0['lexeme']==l],
     documented_representative=l,possible_documented_representatives=[l],frequency_bounds=f,
     open_external_competitors=[],open_internal_competitors=[],open_prior_competitors=[],
     new_or_changed_model_competitor_coverage_requires_recheck=True,coverage_complete=False,global_certified=False,
     captured_representative_with_previous_coverage=None,historical_strict_representative_before_recorded_pool_recheck=None)
   r[KEY]=None
   pp=classify(r,{},{});require(pp['documented_representative']==l and pp['status']=='coverage_recheck_required' and not pp['strict_recorded_representative'],'new model incorrectly certified')
   r['current_recorded_pool_status']=pp['status']
   db.execute('insert into '+t+' values (?,?)',(new,canon(r)))
   db.execute('insert into stage643_current_recorded_pool values (?,?,?)',(t,new,canon(pp)))
 for t in RANK:db.execute('delete from '+t+' where model=?',(OLD,))
 db.execute('delete from stage643_current_recorded_pool where model=?',(OLD,))
 db.execute('delete from model where id=?',(OLD,))
 require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 db.commit()
 return dict(lane=lane,binding_changes=2,model_changes=dict(added=2,archived=1),unassigned_provenance=1,frequency_changes=0,strict_certifications=0)
if __name__=='__main__':
 arg=argparse.ArgumentParser()
 for k in ('index','proof','archive','cache','assets','pinned_pos_dir'):arg.add_argument('--'+k.replace('_','-'),type=Path,required=True)
 arg.add_argument('--lane',choices=('less','cond'),required=True)
 a=arg.parse_args();sys.path.insert(0,str(a.pinned_pos_dir))
 require(digest(a.pinned_pos_dir/'recorded_pool.py')=='598eccf7cb26c3b3e49f79b41dcbed0bbdc8fe196167c9e094f5c5889d3c7e58','immutable original interval code drift')
 from recorded_pool import classify
 g=proof(a.proof,a.archive,a.cache,a.assets)
 with sqlite3.connect(a.index) as db:
  db.execute('pragma foreign_keys=on');o=apply(db,g,a.lane)
 print(canon(o))
