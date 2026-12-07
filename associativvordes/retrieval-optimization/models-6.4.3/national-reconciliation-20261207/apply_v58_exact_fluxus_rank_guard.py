#!/usr/bin/env python3
"""Exclude three fully evidenced exact typed designations from a demonstrably different model only."""
import argparse,base64,gzip,hashlib,itertools,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain,GC
M='stage643:model:flu:en:latin-pivot:fluctus'
T='stage643_v58_exact_wrong_latin_donor_rank_guards'
TABLES=('stage643_model_rank','stage643_working_rank')
WORDS={'fluxbrane','fluxonium','fluxtube'}
CENSUS=WORDS|{'chemiflux'}
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
GUARD='7204c3e9f1e1d62d17444a8d4bc5ae7c6ef769dd4bd6e74ddf2582094324b235'
INV='1b644ebffda1b290a9f5f02f9a44c90bd9a6d3a48efcd05e8f42889347b9d902'
def inventory(f):
 require(digest(f)==ED,'full published lexicon SHA drift')
 needle=re.compile(rb'"word"\s*:\s*"(?:chemiflux|fluxbrane|fluxonium|fluxtube)"',re.I)
 inv={}
 for i,b in enumerate(gzip.open(f,'rb'),1):
  if not needle.search(b):continue
  j=json.loads(b);n=j['word'].casefold()
  if n not in CENSUS or j.get('lang_code')!='en':continue
  require(n not in inv,'more than one physical English head record')
  inv[n]=(i,sha(b.rstrip(b'\r\n')),j)
 require(set(inv)==CENSUS,'whole original lexical census missing')
 return inv
def build(root,prev,base_hash,original,lane,out,prepared=None):
 h=root/'national'; proof=h/'v58-proof'; raw=proof/'legacy-full-original-inventory.json'
 require(not out.exists() and digest(prev)==base_hash and digest(root/'et11.zip')==ARCH and digest(raw)==INV and
         digest(proof/'exact-recovered-fluxus-guards.jsonl.gz')==GUARD,'exact guard input drift')
 I=json.loads(raw.read_bytes())
 require(I['lexicon_sha256']==ED and I['lexicon_size_bytes']==original.stat().st_size and not any(I['archive_subset'].values()),'baseline inventory not exact')
 original_inventory=inventory(original) if prepared is None else prepared
 seen={}
 for x in I['full_dictionary_inventory']:
  n=x['head'];i,ph,d=original_inventory[n]
  require(n in CENSUS and n not in seen and x['raw_json']==d and (i,ph)==(x['line'],x['raw_sha256']),'full original checked record drift')
  s,=d['senses']
  require(d['word']==n and d['pos']=='noun' and not s.get('form_of') and not s.get('alt_of'),'lexical homonym or alternate POS cannot be pruned')
  seen[n]=(i,ph,d,s)
 require(set(seen)==CENSUS,'incomplete reviewed head census')
 old={sha(canon(x).encode()):x for x in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if x['language']=='en'}
 psrc=h/'v44-proof/gcide-0.54.tar.xz'
 require(digest(psrc)==GC,'original printed independent source changed')
 with zipfile.ZipFile(root/'et11.zip') as e:
  for b in e.open('database/lexemes.jsonl'):
   z=json.loads(b)
   require(z['language']!='en' or not (set(z.get('lookup_forms',[])+[z['original_spelling']])&WORDS),'protected/archival scope exists for exact spelling')
 rows=[];verified=set();cache={};out_records={};touched={}
 src_by_url={x['url']:x for x in json.loads((proof/'primary-source-recovery-list.json').read_bytes())}
 with tarfile.open(psrc,'r:xz') as ar,sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  q0=f"select m.id from membership m join lexical_identity l on l.id=m.lexeme_id where m.language='en' and lower(l.word) in ({','.join('?'*len(WORDS))})"
  require(not db.execute(q0,tuple(sorted(WORDS))).fetchall(),'may not remove an admitted English scope')
  for s,p in db.execute('select id,payload from stage643_national_residual_reconciliation'):
   require((json.loads(p).get('word') or '').casefold() not in WORDS,'protected national case cannot be bypassed')
  for q in load(proof/'exact-recovered-fluxus-guards.jsonl.gz'):
   if q['lane']!=lane:continue
   n=q['word'];ref=n+'\tnoun';i,ph,d,s=seen[n]
   require(q['reference']==ref and q['wrong_model']==q['model']==M and q['pos']=='noun' and q['documented_historical_donor'].startswith('Latin fluxus') and
           not q['source_alt_actually_used'] and q['never_delete_membership'] and not q['member_or_lexeme_changes'] and
           (q['source_line'],q['source_row_sha256'],q['source_sense'],q['source_glosses'])==(i,ph,s.get('id'),s.get('glosses')),
           'wrong-model scope was widened')
   require(q['literal_formation'] in ' '.join(d.get('etymology_text','').split()) and q['whole_frozen_head_inventory_count']==q['whole_frozen_pos_inventory_count']==1,
           'formation or entire typed lexical inventory not verified')
   z=old[q['queue_record_sha256']]
   require((z['reference'],z['model'],z['kind'])==(ref,M,'external') and
           z['possible_origins']==[dict(has_ledger=True,word=n)],'archived rank record has another or untyped origin')
   for p in q['independent_base_proof']:
    key=canon(p)
    if key in verified:continue
    if 'member' in p:
     a=p['member']
     if a not in cache:cache[a]=ar.extractfile(a).read()
     v=cache[a];b=v[p['offset']:p['end']]
     require(sha(v)==p['member_sha256'] and sha(b)==p['source_record_sha256'] and p['verified_locator'] in plain(b.decode('latin1')),'Webster explicit donor branch drift')
    else:
     s0=src_by_url[p['url']];f=proof/'source'/s0['file'];require(f.name==s0['file'] and digest(f)==s0['sha256']==p['source_original_sha256'],'original specialist source not exact')
     if i0:=p.get('physical_page'):
      b=subprocess.check_output(['pdftotext','-layout','-f',str(i0),'-l',str(i0),str(f),'-']);v=' '.join(b.decode(errors='replace').split())
      require(p['verified_locator'].casefold() in v.casefold(),'original specialist page no longer verifies exact terminology')
     else:
      v=plain(f.read_text(errors='replace'))
      require(all(a.casefold() in v.casefold() for a in p['verified_locators']),'publisher lexical base witness drift')
    verified.add(key)
   q0,=q['latest_pool_witnesses']
   rr=q['strict_current_pool_record'];i0=rr['rank_ordinal'];raw_row=['external',ref,rr['old_F_upper'],rr['current_F_upper']]
   require((q0['rank_ordinal'],q0['ref'])==(i0,ref) and n not in touched,'duplicate or mismatched rank ordinal')
   touched[n]=(ref,i0,raw_row,q0,q)
  require(set(touched)==WORDS,'all three proven comparative roles required')
  for t in TABLES:
   rp=db.execute('select payload from '+t+' where model=?',(M,)).fetchone()[0]
   pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()[0]
   r,p=json.loads(rp),json.loads(pp)
   require(r['language']==p['language']=='en' and r['family']==p['family']=='et11:family:flu' and not p['global_certified'] and not p['coverage_complete'],'protected range')
   allrows=p['recorded_competitors']; dropped=[]; raw_pairs=[]
   for n,(ref,i0,rr,q0,q) in sorted(touched.items()):
    require((t!='stage643_model_rank' or sha(pp.encode())==q0['pool_sha256']) and allrows[i0]==rr and
            allrows.count(rr)==1 and r['open_external_competitors'].count(rr[1:3])==1,'one exact model comparison was replaced or regrouped')
    dropped.append(rr);raw_pairs.append(rr[1:3])
   rest=[x for x in allrows if x not in dropped]; f=p['representative_F_lower']
   overlap=[x for x in rest if f is None or x[3]>=f]
   require(not p['strict_recorded_representative'] and p['status']=='recorded_competitor_not_strictly_bounded'
           and len(rest)==5 and len(overlap)==5 and not r['strict_representative_within_documented_and_recorded_residual_pool'],
           'new leader or incomplete strict replay; cannot reuse old disposition')
   r['open_external_competitors']=[rr for rr in r['open_external_competitors'] if rr not in raw_pairs]
   p['recorded_competitors']=rest;p['unbounded_or_overlapping_recorded_competitors']=overlap
   audit=dict(lane=lane,language='en',rank_table=t,model=M,exact_removed_comparison_rows=dropped,previous_rank_sha256=sha(rp.encode()),
      previous_pool_sha256=sha(pp.encode()),remaining_rows=len(rest),remaining_overlap=len(overlap),immutable_inventory_receipt=INV,
      primary_source_guard_manifest=GUARD,scope_only_wrong_model_no_membership_frequency_or_spelling_change=True)
   out_records[t]=(p,r,audit)
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  dst=Path(tmp)/'index.sqlite';shutil.copyfile(prev,dst)
  with sqlite3.connect(dst) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for t,(p,r,a) in out_records.items():
    db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),M,t))
    db.execute('insert into '+T+' values(?,?,?)',(t,M,canon(a)))
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(dst,out)
 return dict(lane=lane,input_sha256=base_hash,output_sha256=digest(out),rank_only_exact_external_roles_removed=3,rank_tables_maintained=2,
             strict_recorded_or_global_certifications_added=0,member_freq_changes=0)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','prev','original','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--base-hash',required=True);p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(build(a.root,a.prev,a.base_hash,a.original,a.lane,a.out)))
