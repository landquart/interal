#!/usr/bin/env python3
"""Retire one exact EXT SEQU literal only within the locked recorded rank pool.

The previous formal exclusion and a checked complete frozen literal head census
support a rank-only disposition. No POS identity, new model, archive alteration,
frequency transfer, global rank, corpus or normative method change is performed.
"""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH
from reconcile_national_formation import canon,digest,require
T='stage643_v117_sequ_prior_exact_literal_rank_guard'
BASE={'less':'ed71badd6e2fb04946fe3ae9eca8da4425e22b3ce24866c1da13951633498c01',
      'cond':'133053353057c340dd13bc57dc59e05f7b63a5208ad183ce9c491c4928bd852c'}
V115={'less':'7033aee2f7b350018106c5c2700016d62d98d3cfed2f0c3304493ada77691b64',
      'cond':'386c1e1b650391606e9ff754317712e0f3cad470828c6d17db4441372aeca476'}
M='stage643:model:sequ:en:prefix:forward:pro'
W='pursue'
REP='et11:lexeme:10536'
S='et11:membership:10533'
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
GUARD='1c6d43ea17a6bb01330e7bf49aecce1f4499f00a756d4d671143837d051c1465'
INV='7c8471727681ff3c94aa87d26294c1b8ad5458e50f371ccc7d668bf7d5bca84b'
K='strict_representative_within_documented_and_recorded_residual_pool'
BEFORE='recorded_competitor_not_strictly_bounded'
AFTER='unique_in_documented_and_current_recorded_pool'
RANKS=('stage643_model_rank','stage643_working_rank')
sha=lambda b:hashlib.sha256(b).hexdigest()
def scan(f):
 require(digest(f)==ED,'only the frozen approved English source edition is eligible')
 found=[]
 with gzip.open(f,'rb')as a:
  for i,b in enumerate(a,1):
   if b'pursue' not in b.lower():continue
   j=json.loads(b)
   if j.get('lang_code')=='en' and j.get('word','').casefold()==W:
    found.append((i,sha(b.rstrip(b'\r\n')),j))
 return i,found
def run(n,proof,archive,frozen,policy,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 p=proof/'v115-pursue-bare-exact-guard.jsonl';q=proof/'v115-pursue-complete-inventory.json'
 require(digest(p)==GUARD and digest(q)==INV,'independent exact source guard artifacts changed')
 a,=[g for g in map(json.loads,p.read_bytes().splitlines())if g['lane']==lane]
 inv=json.loads(q.read_bytes())
 require(a['etalon_archive_sha256']==ARCH and a['database_sha256']==V115[lane] and digest(policy)==a['policy_sha256'] and
     a['model']==M and a['is_bare_model_rival'] and a['exact_reference']==W and a['keep_membership_and_corpus_intact'] and a['no_mutation'],
    'archive policy or external comparison scope changed')
 total,found=scan(frozen);i,h,head=found[0]
 f0,=inv['whole_archive_english_casefold_exact'];old,=a['cached_exact_original_inventory']
 require(len(found)==1 and total==inv['total_lines']==1499161 and (i,h,head['word'],head['pos'])==(f0['line'],f0['raw_sha256'],W,'verb') and
  f0['edition']==ED and (i,h,head['etymology_text'])==(old['line'],old['sha256'],old['etymology']) and
  [x['id']for x in head['senses']]==f0['readings'] and len(f0['readings'])==7, 'whole exact literal source cannot be narrowed to the archived chase sense')
 for s in old['senses']:
  j=head['senses'][s['slot']]
  require(j['glosses']==s['glosses'] and j['id']==s['id'] and not j.get('form_of') and not j.get('alt_of'),
     'a whole bare spelling could include unaudited lexical identity')
 for name,v in a['history_authorities'].items():
  z=n/'en-pursue-v117/source'/name
  require(digest(z)==v['original_sha256']and any(normalized(v['locator'])in x for x in text(z)),'published historical scope differs')
 with zipfile.ZipFile(archive)as za:
  groups=a['etalon']
  for nm,vs in list(groups.items())+[('source_rows',a['archive_rows'])]:
   real='decisions' if nm=='same_boundary_archived_removals'else nm
   want={x['sha256']:x['row']for x in vs}
   hits={}
   for b in za.open('database/'+real+'.jsonl'):
    if sha(b) in want:hits[sha(b)]=json.loads(b)
    elif sha(b.rstrip(b'\r\n'))in want:hits[sha(b.rstrip(b'\r\n'))]=json.loads(b)
   require(hits==want,'authoritative original archive record hash changed: '+real)
  d,=groups['decisions'];f,=a['archive_rows'];sr=f['row']['raw'];oldscope=d['row']
  require(oldscope['membership_id']==f['row']['membership_id']==S and oldscope['working_decision']=='excluded_from_working_register' and
   oldscope['exclusion_class']=='provisional_form_screen' and oldscope['correction_status']=='removed' and
   'не сохраняется допустимый различимый корневой элемент' in oldscope['reason'] and sr['archived_model']=='sequ:en:all-pass:pro' and
   sr['pos']=='verb' and sr['word']==W and sr['sense']==head['senses'][0]['glosses'][0],'not exact existing prior form-only exclusion')
  allowed={v['row']['raw']['candidate_form']for v in groups['form_assertions']}
  require(allowed==set('secu seg segu sek sekv sekw sequ sikv'.split()) and not any(q in W for q in allowed),
       'exact preserved root form provenance changed')
 hdir=n/f'active-handoff-v116/{lane}'
 g=hdir/f'{lane}-exact-recorded-competition.jsonl.gz'
 prior=[x for x in map(json.loads,gzip.open(g,'rb'))if x['kind']=='external'and (x.get('ref')or'').split('\t',1)[0].casefold()==W]
 require(prior==[a['exact_export']] and len(prior[0]['prior_occurrences'])==1 and
   prior[0]['prior_occurrences'][0]['possible_origins']==[dict(has_ledger=True,word=W)] and prior[0]['family']=='et11:family:sequ',
   'remaining typed or alternative original live comparator not isolated')
 edits={}
 wheres={'lexical_identity':"lower(word)=? and language='en'",
   'residual':"id=? or (json_extract(payload,'$.word')=? and json_extract(payload,'$.language')='en')",
   'intake_identity':"id=? or (json_extract(payload,'$.word')=? and json_extract(payload,'$.language')='en')",
   'owner_model_resolution':"scope=? or ((json_extract(payload,'$.word')=? or json_extract(payload,'$.lemma')=?) and json_extract(payload,'$.language')='en')",
   'direct_model_review':"scope=? or ((json_extract(payload,'$.word')=? or json_extract(payload,'$.lemma')=?) and json_extract(payload,'$.language')='en')"}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  for table,w in wheres.items():
   args=(W,)if table=='lexical_identity'else (S,)+(W,)*(w.count('?')-1)
   count,=db.execute('select count(*) from '+table+' where '+w,args).fetchone()
   require(count==a['exact_live_membership_and_owner_absence'][table]==0,'new active owner or lexical record would invalidate retirement')
  require(not db.execute('select 1 from membership where id=?',(S,)).fetchone(),'owner-protected archive scope cannot be mutated')
  for x in a['exact_rank_mirrors']:
   t=x['rank_table'];require(t in RANKS,'unrecognized rank mirror')
   pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()
   rr,=db.execute('select payload from '+t+' where model=?',(M,)).fetchone()
   r,p=json.loads(rr),json.loads(pp)
   z=x['logical_row'];i=x['ordinal'];rows=p['recorded_competitors']
   require((sha(pp.encode()),sha(rr.encode()),rows[i])==(x['pool_sha256'],x['rank_sha256'],z) and z[:2]==['external',W] and
    rows.count(z)==r['open_external_competitors'].count(z[1:3])==1 and
    not r['new_or_changed_model_competitor_coverage_requires_recheck']and not(p['coverage_complete']or p['global_certified']) and
    not r[K]and not p['strict_recorded_representative']and p['status']==r['current_recorded_pool_status']==BEFORE,'exact rank-only preimage failed')
   lo=p['representative_F_lower']
   require(p['documented_representative']==r['documented_representative']==x['representative']==REP and
     p['possible_documented_representatives']==r['possible_documented_representatives']==[REP] and lo==x['incumbent_F_lower'] and
     p['unbounded_or_overlapping_recorded_competitors']==[c for c in rows if c[-1]>=lo],'existing winner/intersections do not agree')
   rest=[c for j,c in enumerate(rows)if j!=i]; overlap=[c for c in rest if c[-1]>=lo]
   require(overlap==x['all_other_current_holds'] and max(c[-1]for c in rest)==x['remaining_max_after_hypothetical_removal'] and
     (not overlap)==x['all_remaining_strictly_bounded_if_justified']==(lane=='cond'),'remaining exact intervals disagree')
   strict=REP if not overlap else None;status=AFTER if strict else BEFORE
   r['open_external_competitors']=[c for c in r['open_external_competitors']if c!=z[1:3]]
   r.update(current_recorded_pool_status=status,**{K:strict})
   p.update(recorded_competitors=rest,unbounded_or_overlapping_recorded_competitors=overlap,strict_recorded_representative=strict,status=status)
   verify=dict(rank_table=t,lane=lane,model=M,exact_removed_legacy_comparison=z,prior_exact_pool_sha256=x['pool_sha256'],prior_exact_rank_sha256=x['rank_sha256'],
     preserved_prior_source_occurrence=a['exact_export']['prior_occurrences'],form_only_exclusion_remains_archived=S,original_single_literal_source_head_scope=f0,
     no_lexical_identity_created=True,canonical_membership_and_frequency_unchanged=True,other_exact_unresolved_competitors=len(overlap),
     strict_current_recorded_pool_representative=strict,global_certified=False,proof_input_sha256=GUARD,scope_only=True)
   edits[t]=(p,r,verify)
 require(set(edits)==set(RANKS),'exact both mirrors are required')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for t,(p,r,w)in sorted(edits.items()):
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),M,t))
    db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
    db.execute('insert into '+T+' values (?,?,?)',(t,M,canon(w)))
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),remove_exact_bare_comparator_per_mirror=1,
   new_strict_recorded_pool_only_representative=REP if lane=='cond'else None,global_certified=False,membership_frequency_mutation=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','frozen','policy','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.frozen,a.policy,a.prev,a.out,a.lane)))
