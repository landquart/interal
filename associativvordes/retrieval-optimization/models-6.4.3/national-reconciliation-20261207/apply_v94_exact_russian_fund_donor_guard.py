#!/usr/bin/env python3
"""Retire only two proved wrong-family-branch typed comparators from the recorded FUND pool."""
import argparse,collections,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,unicodedata,zipfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_v91_exact_estate_predate_and_staat_roles import text,normalized
T='stage643_v94_exact_russian_fund_donor_rank_guards'
BASE={'less':'5705911d9ce5b22b5b24c518394025f8f8494ab1fb1326f1c6254c45a134d336',
      'cond':'b2be227b97d1418af7a88c88489b65a5496061a9dca7b53ba8437813922c2542'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
SCAN='1d17183f19a0b35f6cf43876c6adebb5166445e223063db9c0105837f353d8ca'
RANK='c283bc0bfc6cfa5b4936f8954dfcece6037dc555c2adebe863468bf0f522cdb7'
TYPES=('stage643_model_rank','stage643_working_rank')
K='strict_representative_within_documented_and_recorded_residual_pool'
M='stage643:model:fund:ru:latin-pivot:fundo'
W=('конфуз','фондю')
REF=[w+'\tnoun' for w in W]
REP='s642:lexeme:cd5f9e43eb257650707660171828fcaa6345a9e2da0e0c0f60ec776d0135800b'
BEFORE='recorded_competitor_not_strictly_bounded'
AFTER='unique_in_documented_and_current_recorded_pool'
SOURCES_SHA256='77f15f27178d683402d17d4460b03114418d8d35dacc698e668a8f5097ed16c1'
sha=lambda b:hashlib.sha256(b).hexdigest()
def exact_dictionaries(source_paths,tree,archive):
 # Compare all exact Russian noun head sections in each pinned edition, not
 # merely the first hit. Other language homographs are not ranked or modified.
 for p in source_paths:
  g=tree[p.name];required=[x for x in g['rows']if x['head']['lang_code']=='ru'and x['head']['word'] in W and x['head']['pos']=='noun']
  require(digest(p)==g['sha256'] and len(required)==2,'complete original dictionary edition drift')
  rows=[];bs=[w.encode('utf-8')for w in W]
  with gzip.open(p,'rb')as f:
   for i,b in enumerate(f,1):
    if not any(w in b for w in bs):continue
    try:x=json.loads(b)
    except json.JSONDecodeError:continue
    if x.get('lang_code')=='ru' and x.get('pos')=='noun' and unicodedata.normalize('NFC',x.get('word','')).lower() in W:
     rows.append(dict(line=i,raw_sha256=sha(b),head=x))
  require(rows==required and {x['head']['word']for x in rows}==set(W),'exact native noun coverage changed')
 with zipfile.ZipFile(archive)as z:
  loc=tree['archive'];q={a for a in z.namelist()if a.startswith('database/')and a.endswith('.jsonl')}
  require(q==set(loc),'archive coverage drift')
  for m in sorted(q):
   needles=[w.encode()for w in W]
   require(not any(any(w in b for w in needles)for b in z.open(m)),'old admission or owner archive exact literal appears: '+m)
def verify_origin_sources(n,o):
 require(o['model']==M and o['latest_checkpoint']==93 and o['frozen_native_audit_sha256']==SCAN and o['live_audit_sha256']=={'92':RANK,'93':RANK}
         and o['no_mutation_applied'] and set(o['cases'])==set(W),'independent corroboration scope drift')
 d=n/'ru-fund-rank-v93'
 markers={'confus.html':'latin confusus, participe passé de confundere','fondue.html':'participe passé de fondre',
          'fondre.html':'du latin fundere, « répandre ; fondre','fonder.html':'du latin fundare, de même sens, dérivé de fundus'}
 seen=set()
 for w,a in o['cases'].items():
  require(len(a['frozen_noun_inventories'])==2 and a['primary_modern_chain'][0]=={'конфуз':'fundere (pour/cast)','фондю':'fundere (pour/cast/melt)'}[w],'exact locked sense interpretation drift')
  for q in a['primary']:
   p=d/q['path'];require(p.parent==d and digest(p)==q['sha256'],'original authorial source bytes changed')
   if p.name in markers:require(any(normalized(markers[p.name])in x for x in text(p)),'exact donor distinction no longer present')
   seen.add(p.name)
 require(seen==set(markers)|{'vasmer.pdf','vasmer-315.png','vasmer-173.png'} and o['cases']['конфуз']['alternative_chain'][0]=='Dutch kombuis','independent nautical homonym proof missing')
def run(n,proof,archive,ru,native,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'immutable release input changed')
 p=proof/'scan.json';a=proof/'rank-audit.json';ss=proof/'verified-independent-origins.json'
 require(digest(p)==SCAN and digest(a)==RANK and digest(ss)==SOURCES_SHA256,'source sidecars not the reviewed inputs')
 scan=json.loads(p.read_bytes());g=json.loads(a.read_bytes())[lane];original=json.loads(ss.read_bytes())
 exact_dictionaries([ru,native],scan,archive)
 verify_origin_sources(n,original)
 mods={}
 previous_typed={}
 q=n.parent/'inputs'/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
 for z in map(json.loads,gzip.open(q,'rb')):
  if z['model']!=M:continue
  if z['kind']=='external'and z['reference']in REF:previous_typed[z['reference']]=z
  else:raise ValueError('there is another old exact or bare origin envelope')
 require(set(previous_typed)==set(REF) and all(x['possible_origins']==[dict(has_ledger=True,word=r.split('\t',1)[0])] and x['required_review']=='family_membership_model_eligibility_or_strict_frequency_bound'for r,x in previous_typed.items()),'prior retrieval provenance drift')
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  for t,xs in g['archive_and_owner'].items():
   require(not xs and t.isidentifier(),'owner/protected preimage has values')
   cols=[z[1] for z in db.execute('pragma table_info('+t+')')]
   if t in {'membership','intake_identity','residual','archive_group'}:
    require('payload' in cols,'old inspected owner schema drift');cols=['payload']
   require(cols and all(c.isidentifier()for c in cols),'unclear owner table schema')
   sql=' or '.join(f'instr(CAST("{c}" AS TEXT),?) > 0' for c in cols for _ in W)
   require(not db.execute('select 1 from '+t+' where '+sql+' limit 1',list(W)*len(cols)).fetchone(),'owner/protection prior now exists: '+t)
  for b in g['anchors']:
   d,s,m,lo,hi=db.execute('select x.payload,x.sense_id,t.model_id,t.F_lower,t.F_upper from membership x join binding t on t.membership_id=x.id where x.id=?',(b['scope'],)).fetchone()
   require((sha(d.encode()),s,m,lo,hi)==(b['payload_sha256'],b['sense'],M,0.0,100.0),'admitted FUND sense or F changed')
  require(len(g['anchors'])==2 and dict(db.execute('select id,payload from model where id=?',(M,)).fetchall())==g['model'],'unique active model identity drift')
  for t in TYPES:
   z=g['rank'][t];pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()
   rp,=db.execute('select payload from '+t+' where model=?',(M,)).fetchone()
   p,r=json.loads(pp),json.loads(rp)
   require(sha(pp.encode())==z['pool_sha256'] and sha(rp.encode())==z['rank_sha256'] and p==z['pool'] and r==z['rank'] and
        not p['coverage_complete'] and not p['global_certified'] and not r['new_or_changed_model_competitor_coverage_requires_recheck'] and
        r[K] is None and p['status']==r['current_recorded_pool_status']==BEFORE,'scoped rank or its historical status changed')
   require(p['documented_representative']==r['documented_representative']==REP and p['possible_documented_representatives']==r['possible_documented_representatives']==[REP] and
        len(r['documented_candidates'])==1 and r['documented_candidates'][0]['lexeme']==REP and r['documented_candidates'][0]['F']==[0.0,100.0] and p['representative_F_lower']==0.0 and
        not r['open_prior_competitors'] and not r['open_internal_competitors'],'there is another documented or internal candidate')
   old=p['recorded_competitors'];expected=[[i,x]for i,x in enumerate(old)if x[:2]in [['external',r]for r in REF]]
   require(len(old)==len(expected)==2 and not z['retained'] and expected==z['source_records'] and [x[1]for x in expected]==p['unbounded_or_overlapping_recorded_competitors'] and
        [x[1][1:3]for x in expected]==r['open_external_competitors'],'two exact outside comparisons only')
   for rr in REF:
    prior=db.execute('select * from stage643_national_competitor_evidence where model=? and reference=?',(M,rr)).fetchall()
    known={q['payload_sha256']for q in g['historical_ledgers']['stage643_national_competitor_evidence']}
    require(len(prior)==1 and sha(prior[0][-1].encode())in known and json.loads(prior[0][-1])['status']=='wrong_model_for_exact_dictionary_reading','old proof-only provenance changed')
   p.update(recorded_competitors=[],unbounded_or_overlapping_recorded_competitors=[],strict_recorded_representative=REP,status=AFTER)
   r.update(open_external_competitors=[],current_recorded_pool_status=AFTER,**{K:REP})
   w0,=[z for z in original['guards']if z['version']==93 and z['lane']==lane and z['rank_table']==t]
   require((w0['pool_sha256'],w0['rank_sha256'],w0['proposed_after_pool'],w0['proposed_after_rank'])==(z['pool_sha256'],z['rank_sha256'],p,r),'independent rank replay disagrees')
   row=dict(language='ru',model=M,rank_table=t,lane=lane,pure_rank_only=True,
      exact_removed_comparison_rows=old,exact_removed_ordinals=[0,1],prior_pool_sha256=z['pool_sha256'],prior_rank_sha256=z['rank_sha256'],
      source_sha256=SOURCES_SHA256,prior_original_retrieval_scopes_retained=previous_typed,
      representative=REP,local_documented_and_recorded_pool_only=True,coverage_complete=False,global_certified=False,F_changed=False,
      membership_or_frequency_changed=False,founding_root='fundus → fundāre',pouring_root='fundere',nautical_homonym_preserved=True)
   mods[t]=p,r,row
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for t,(p,r,row)in sorted(mods.items()):
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),M,t))
    db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
    db.execute('insert into '+T+' values (?,?,?)',(t,M,canon(row)))
   db.commit();require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),model_scopes_changed=1,exact_typed_rank_removals_per_mirror=2,
    recorded_pool_only_representative=REP,global_representative_certified=False,frequency_membership_changed=False)

if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','ru','native','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.ru,a.native,a.prev,a.out,a.lane)))
