#!/usr/bin/env python3
"""Apply the exact DATE scope cohort, extent adverb and guarded German reprojections."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v107_exact_date_and_verified_rejoins'
BASE={'less':'e6fb743dcf83c6cfb3b1664a389895c43d6683f7878197961ea7070a7309121b',
      'cond':'60b648b1b812d5a1c4ec1c9b5a989d38a45274cbbbdc0cf13e952ad111495742'}
WIT={'less':'b779591189aa0df2e11e8375221f219a0bd0abbeebb80d3c40b1284f014eea50',
     'cond':'7ba2b737fb3f4e34d0c794ca328202b642e28a7be02b212676292588b6b348ce'}
FILES={'v105-dates-positive.jsonl':'4018a3ea3109be63c93a04c4ecf7a66f40cf528e928c8a2e7a4ad5dba7b41fe4',
       'v105-dates-boundary.jsonl':'3eba007982fc3ad25ad2b52673a885d095808699b4c0790cfec2dacbf6cc6c51',
       'intermediately-v104-exact-roles.jsonl':'0018d71707849e2f0e205d720e7d1432ee8a10ba9177e976f61c0b0410bb393b',
       'de-crosslane-exact-fresh.jsonl':'0e961eb811b75b8b24392dce84670df0543d35779baa9493c28083f3e7b0ac4f'}
sha=lambda s:hashlib.sha256(s).hexdigest()
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 pair=[]
 for name,want in FILES.items():
  p=proof/name;require(digest(p)==want,'review packet changed')
  pair.append([x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane])
 date,other,guard,de=pair; fine=date+other
 require(len(date)==13 and len(other)==1 and len(guard)==1 and len(de)==(6 if lane=='cond' else 0),'packet counts')
 gr,=guard
 g=n/'v91-bulk-exact/gcide-0.54.tar.xz';require(digest(g)==GC,'GCIDE version drift')
 with tarfile.open(g,'r:xz') as ar:
  members={c:ar.extractfile(c).read()for c in tuple('gcide-0.54/CIDE.'+x for x in ('A','P','U','I'))}
 old=n/f'active-handoff-v104/{lane}/{lane}-exact-recorded-competition.jsonl.gz'
 q=gr['exact_recorded_source_locus']
 require(digest(old)==q['file_sha256'],'V104 exact comparator file')
 rb=gzip.open(old,'rb').readlines()[q['line']-1]; require(sha(rb)==q['row_sha256'],'V104 exact comparator row')
 now=n/f'active-handoff-v106/{lane}/{lane}-exact-recorded-competition.jsonl.gz'
 cmp={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,gzip.open(now,'rb'))}
 for x in other:
  ks=[k for m,r,k in cmp if (m,r)==(x['model'],x['reference'])];require(len(ks)==1,'botanical exact comparator not uniquely identified');x['rank_ordinal']=ks[0]
 keys={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']) for x in fine+guard}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 require(digest(typed)=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','frozen physical source census drift')
 coords={}
 for a in map(json.loads,gzip.open(typed,'rb')):
  k=a['model'],a['reference'],a['rank_ordinal']
  if a['lane']==lane and k in keys: coords[k]=a['source_readings']
 ans={}; asset={}
 def marker(p,d,s):
  require(digest(p)==d,'source hash drift '+str(p))
  if p not in asset:asset[p]=text(p)
  require(any(normalized(s) in t for t in asset[p]),'exact source locus moved '+str(p))
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for x in fine+guard:
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']
   w,p=r.split('\t'); ar=cmp[m,r,k]
   require(ar['kind']=='external','nonexternal proof not admissible')
   if x is gr:
    v=x['base_scope']; line=v['archive_sense_line']
    with zipfile.ZipFile(archive) as az:
     o=next(b0 for j,b0 in enumerate(az.open('database/senses.jsonl'),1) if j==line)
    p0,=db.execute('select m.payload from membership m join binding b on b.membership_id=m.id where m.id=? and m.sense_id=? and b.model_id=?',(v['live_scope'],v['id'],m)).fetchone()
    require(v['archive_sense_line_sha256'] in {sha(o),sha(o.rstrip(b'\n'))} and json.loads(o)['gloss']==json.loads(p0)['gloss']==v['gloss'],'exact action base scope changed')
    require(json.loads(rb)==ar and ar['proof_links']==x['protected_prior_unchanged'] and ar['pool_sha256']==x['exact_recorded_pool_sha256'],'exact ACTION competitors drift')
    require(x['no_rank_admission_or_frequency_changes'] and x['no_new_positive_typed_F_witness'] and x['other_readings_remain_open'] and x['classification']=='documented_exact_original_donor_first_event','idiomatic scope expanded')
    us=(x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],x['source_sense'],x['exact_gloss'],x['source_etymology'])
    for z in x['sources']:
     if z.get('member'):
      b0=members[z['member']];b=b0[z['byte_offset']:z['byte_stop']]
      require(z['archive_sha256']==GC and sha(b0)==z['member_sha256'] and sha(b)==z['block_sha256'],'exact archived action etymology moved')
     else:
      for mk in z['markers']:marker(n/'en-guard-v106'/z['path'],z['body_sha256'],mk)
   else:
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'FINE proof expanded')
    if 'source_edition' in x:
     us=(x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],x['reading_key'],x['glosses'],x['literal_formation'])
     rr=x['exact_rank_witnesses'];require(len(rr)==2 and {g['rank_table']for g in rr}==MIRRORS,'missing rank mirror')
    else:
     require(x['classification']=='exact_separate_unda_branch_never_whole_typed_exclusion' and r=='undated\tadj' and any(v['reference']==r for v in date),
             'botanical boundary cannot exclude any typed contender')
     d0,=[v for v in coords[m,r,k] if (v['physical_line'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'])==(x['physical_line'],x['slot'],x['reading_key'],x['glosses'])]
     us=(d0['physical_line'],d0['source_edition'],d0['raw_sha256'],d0['slot']['slot'],d0['slot']['id'],d0['slot']['glosses'],d0['formation_literal'])
     rr=x['exact_rank_witnesses'];require(len(rr)==2 and {g['rank_table']for g in rr}==MIRRORS,'missing botanical rank mirror')
     for t in MIRRORS:
      pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
      require(['external',r,ar['old_F_upper'],ar['current_F_upper']] in json.loads(pv)['recorded_competitors'],'botanical comparison no longer current')
    for z in rr:
     t=z['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(z['database_sha256']==WIT[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][z['ordinal']])==(z['pool_sha256'],z['rank_sha256'],z['row']),'exact FINE ranking drift')
    require(x['active_base_memberships'],'exact FINE anchors not present')
    for mid,si,w0,ds in x['active_base_memberships']:
     v=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
     require(v is not None and (sha(v[0].encode()),v[1],v[2])==(ds,si,w0),'exact active base membership drift')
    for z in x['sources']+x.get('shared_historical_branch_sources',[]):
     p1=n/'en-pivot-v107/source'/z['extract_name']
     locus=z.get('locator')
     if z.get('member'):
      b0=members[z['member']];bb=p1.read_bytes();of=z['byte_offset']
      require(z['library_archive_sha256']==GC and sha(b0)==z['member_sha256'] and b0[of:of+len(bb)]==bb,'GCIDE original exact byte drift')
      if z['definition_ordinal'] is not None:
       def0=list(re.finditer(rb'<def>(.*?)</def>',bb,re.S))[z['definition_ordinal']][1]
       require(sha(def0)==z['definition_sha256'],'GCIDE exact definition drift')
      require(digest(p1)==z['extract_sha256'] and (not locus or any(normalized(locus) in normalized(re.sub(r'<[^>]+>',sep,bb.decode('utf-8','replace')))for sep in (' ',''))),'GCIDE physical source marker')
     elif z.get('acquisition')=='publisher_text_excerpt_not_original_bytes':
      pref='DMLBS finare #1, source text capture: '
      require(z['original_sha256'] is None and locus.startswith(pref),'captured text must not be presented as original bytes')
      marker(p1,z['extract_sha256'],locus.removeprefix(pref))
     else:
      require(z['original_sha256']==z['extract_sha256'],'original HTML fingerprint differs from pinned extract')
      marker(p1,z['extract_sha256'],locus)
   key=us[4]
   crs=[v for v in coords[m,r,k] if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==us]
   require(len(crs)==1 and not crs[0]['existing_proof_links'] and not any(g['reading_key']==key for g in ar['proof_links']),'replayed or inexact source reading')
   require((m,r,key) not in ans,'duplicate proof')
   ans[m,r,key]=dict(lane=lane,language='en',word=w,pos=p,classification=x['classification'],frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  if de:
   less_file=n/'active-handoff-v105/less/less-exact-recorded-competition.jsonl.gz'
   less={(z['model'],z['ref']):z for z in map(json.loads,gzip.open(less_file,'rb')) if z['kind']=='external'}
   cond_file=n/'active-handoff-v105/cond/cond-exact-recorded-competition.jsonl.gz'
   cond_lines=gzip.open(cond_file,'rb').readlines();th=digest(typed);tl=gzip.open(typed,'rb').readlines()
   base_file=n/'active-handoff-v105/cond/cond-approved-lexeme-frequency-intervals.jsonl.gz'
   base_lines=gzip.open(base_file,'rb').readlines()
   for x in de:
    m,r,k=x['model'],x['ref'],x['rank_ordinal']; ar=cmp[m,r,k];w,p=r.split('\t')
    loc=x['exact_recorded_source_locus'];b=cond_lines[loc['line']-1]
    require(digest(cond_file)==loc['export_sha256'] and loc['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and json.loads(b)==ar
            and ar['pool_sha256']==x['exact_recorded_pool_sha256'] and x['can_affect_representative']==ar['comparator_can_affect_representative'],'immutable current exact comparator')
    loc=x['physical_coverage_anchor']; b=tl[loc['line']-1]; ii=json.loads(b)
    require(th==loc['export_sha256'] and loc['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and (ii['lane'],ii['model'],ii['reference'],ii['rank_ordinal'])==(lane,m,r,k)
       and x['physical_source_reading'] in ii['source_readings'],'exact frozen German source track moved')
    base=x['current_base_scope'];q=x['current_base_preimage'];b=base_lines[q['line']-1]
    require(digest(base_file)==q['export_sha256'] and q['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))}
       and any(v['scope']==base and v['model']==m for v in json.loads(b)['live_scopes'])
       and db.execute('select 1 from binding where membership_id=? and model_id=?',(base,m)).fetchone(),'exact German active model anchor unavailable')
    prior=x['prior_less_documentary_preimage'];key=x['direct_reading_key']
    require(prior in less[m,r]['proof_links'] and not any(g['reading_key']==key for g in ar['proof_links']) and prior['scope_only'] and
     x['no_rank_membership_frequency_change'] and not x['count_as_new_source_or_lexical_reading']
     and x['matched_evidence_kind'] in ('exact_frozen_coordinate','exact_literal_scope_independent_edition'),'older physical scope not exactly crosslinked')
    require((m,r,key) not in ans,'duplicate German proof')
    cls='reused_exact_prior_documentary_reading_in_conditional_projection'
    if x['matched_evidence_kind']=='exact_literal_scope_independent_edition':cls='reused_literal_scope_not_derivational_admission'
    ans[m,r,key]=dict(lane=lane,language='de',word=w,pos=p,classification=cls,
      frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)==({'less':15,'cond':21}[lane]),'exact per-lane count expected')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(ans.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(ans),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
