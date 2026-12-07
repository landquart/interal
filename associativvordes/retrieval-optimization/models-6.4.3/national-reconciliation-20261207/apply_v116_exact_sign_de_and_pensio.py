#!/usr/bin/env python3
"""Replay English exact SIGN/FAC, German native scopes, and Russian PENSIO."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile,zlib
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v116_exact_sign_de_and_pensio'
BASE={'less':'7033aee2f7b350018106c5c2700016d62d98d3cfed2f0c3304493ada77691b64',
      'cond':'386c1e1b650391606e9ff754317712e0f3cad470828c6d17db4441372aeca476'}
PACK={
 'en-sign-v115-normalized-fresh-roles.jsonl':'121ff5fb11c97144239aa18ebf6e4d11ab87e6209a6ef137917824e144ea0eed',
 'de-natio-sport-independent-typed.jsonl':'5f47666539c582843ef3736b162e13ea5bc45d52727ad405bf15f43f062d9ec5',
 'de-manip-exact-lexical.jsonl':'8bf04c2d22e187e1572004e5c1b5c8238097897cb95552078fd24f7270da03c2',
 'ru-pensioner-pensio-exact-scope-receipt.json':'7ce6cfe1e7ce166a91d87a7b5129e23920942ed41bb34ba7bec3b902147c5276'}
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(n,proof,archive,native,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 def load(f):
  p=proof/f;require(digest(p)==PACK[f],'immutable review receipt changed: '+f)
  return [x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]if f.endswith('.jsonl')else json.loads(p.read_bytes())
 signs=load(next(k for k in PACK if k.startswith('en-')))
 nat=load(next(k for k in PACK if k.startswith('de-natio')))
 man=[x for x in load(next(k for k in PACK if k.startswith('de-manip'))) if 'physical_source_reading'in x]
 ru=load(next(k for k in PACK if k.startswith('ru-')))
 require((len(signs),len(nat),len(man))==({'less':3,'cond':5}[lane],1,2),'exact non-RU cohort position count')
 h4=n/f'active-handoff-v114/{lane}';h5=n/f'active-handoff-v115/{lane}'
 r4=h4/f'{lane}-exact-recorded-competition.jsonl.gz'
 r5=h5/f'{lane}-exact-recorded-competition.jsonl.gz'
 f4=h4/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz'
 cov=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 require(digest(cov)=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','wrong frozen scope inventory')
 scoped={(z['model'],z['reference'],z['rank_ordinal']):z for z in map(json.loads,gzip.open(cov,'rb'))if z['lane']==lane}
 now={(z['model'],z['ref'],z['rank_ordinal']):z for z in map(json.loads,gzip.open(r5,'rb'))if z['kind']=='external'}
 buf={};assets={};members={};entries={}
 def read(p,o):
  if p not in buf:buf[p]=(digest(p),gzip.open(p,'rb').readlines())
  hh,lines=buf[p];b=lines[o['line']-1]
  require(o.get('export_sha256',o.get('file_sha256'))==hh and o['row_sha256']in {sha(b),sha(b.rstrip(b'\n'))},'physical source/export locator changed')
  return json.loads(b)
 def raw(p,q):
  if p not in assets:assets[p]=digest(p)
  require(assets[p]==q,'source bytes drift '+str(p))
 def marker(p,d,markers):
  raw(p,d);tests=text(p)
  require(all(any(normalized(z)in t for t in tests)for z in markers),'publisher exact marker does not occur '+str(p))
 def get(m,meta):
  if meta not in members:
   g=n/'v91-bulk-exact/gcide-0.54.tar.xz';raw(g,GC)
   with tarfile.open(g,'r:xz')as t:members[meta]=t.extractfile(meta).read()
  v=members[meta];require(sha(v)==m,'exact historical member differs');return v
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db,zipfile.ZipFile(archive)as ar:
  def base(m,j):return db.execute('select m.payload,m.sense_id from membership m join binding t on t.membership_id=m.id where m.id=? and t.model_id=?',(j,m)).fetchone()
  def lock(m,r,k):
   x=now[m,r,k];pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(pp.encode())==x['pool_sha256'] and json.loads(pp)['recorded_competitors'][k]==['external',r,x['old_F_upper'],x['current_F_upper']],'stored comparison changed')
   return x
  def append(m,r,k,key,cla,x,la):
   q=lock(m,r,k);w,p=r.split('\t')
   require((m,r,key) not in entries and not any(g['reading_key']==key for g in q['proof_links']),'duplicate documentary role across runs')
   entries[m,r,key]=dict(lane=lane,language=la,word=w,pos=p,classification=cla,
    rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for x in signs:
   m,r,k=x['model'],x['reference'],x['rank_ordinal'];q=lock(m,r,k)
   require(q==x['rank_lock'] and q['proof_links']==x['prior_proof_links_preserved'] and
     q['prior_occurrences']==x['old_prior_links_preserved'] and x['no_rank_no_frequency_no_admission_no_merge'] and
     read(r4,x['exact_recorded_source_locus'])==q,'SIGN/FAC exact comparator historical context changed')
   cx=read(cov,x['physical_coverage_anchor'])
   s=x['physical_source_reading'];key=x['reading_key']
   require(cx==scoped[m,r,k] and s in cx['source_readings'] and not s['existing_proof_links'] and not x['preflight_v114_exact_links'] and not x['preflight_v87_exact_links'],'fresh SIGN display exact guard')
   require((s['physical_line'],s['raw_sha256'],s['slot']['slot'],s['slot']['id'],s['slot']['glosses'])==
    (x['physical_line'],x['raw_sha256'],x['slot'],key,x['glosses']),'wrong live reading')
   d=n/'en-sign-v115';p=d/x['native_head']['file'];raw(p,s['raw_sha256']);j=json.loads(p.read_bytes())
   require(j['senses'][x['slot']]['id']==key and j['senses'][x['slot']]['glosses']==x['glosses'],'exact frozen word reading altered')
   for k0 in ('active_anchor_scope_not_replaced','active_sense_not_replaced'):
    yy=x[k0];bb=ar.read(yy['member']);b=bb.splitlines(keepends=True)[yy['line1']-1]
    require(sha(bb)==yy['member_sha256'] and yy['line_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and json.loads(b)==yy['record'],'protected canonical anchor ID altered')
   a=x['active_anchor_scope_not_replaced']['record'];p0,si=base(m,a['id'])
   require(si==a['sense_id']==x['active_sense_not_replaced']['record']['id'],'exact active model membership cannot serve unrelated family')
   for s in x['webster_loci']:
    p=d/s['file'];raw(p,s['raw_sha256']);z=get(s['member_sha256'],s['member']);o=s['offset0']
    require(s['archive_sha256']==GC and p.read_bytes()==z[o:o+s['length']],'historical derivation physical span changed')
   for s in x['independent_public']:
    p=d/s['file'];raw(p,s['sha256']);require(p.stat().st_size==s['size'],'exact publisher bytes incomplete')
   append(m,r,k,key,x['classification'],x,'en')
  for x in man:
   m,r,k=x['model'],x['ref'],x['rank_ordinal'];q=lock(m,r,k)
   require(read(r4,x['exact_recorded_source_locus'])==q and not q['comparator_can_affect_representative'] and x['no_admission_frequency_rank_mutation'],'same exact DE current scope not dominated')
   z=read(cov,x['physical_coverage_anchor']);p=x['physical_source_reading'];key=x['direct_reading_key']
   require(z==scoped[m,r,k] and p in z['source_readings'] and not p['existing_proof_links'] and all(s['raw_original_html_recovered'] is False for s in x['source_pin']),
    'retrieval excerpts cannot substitute for original physical proof')
   a=read(f4,x['base_scope_current_locus']);b=x['base_scope']
   require(any(j['model']==m and j['scope']==b for j in a['live_scopes'])and base(m,b),'documented manipul- active base not found')
   append(m,r,k,key,'hold_exact_native_lexical_reading_active_branch_identity_not_documented',x,'de')
  for x in nat:
   m=x['model'];r=x['source_ref'];h,k=x['exact_typed_pool_and_ordinal'];q=lock(m,r,k)
   require(read(r4,x['exact_typed_rank_locus'])==q and h==q['pool_sha256'] and
    x['source_only_no_bare_candidate_identity_inferred'],'separate exact uppercase comparator missing')
   old=read(r4,x['exact_legacy_rank_locus'])
   require((old['pool_sha256'],old['rank_ordinal'])==tuple(x['exact_legacy_pool_and_ordinal']) and old['ref']==x['legacy_reference'] and old['ref']!=r,
    'uppercase comparison must never replace a legacy spelling row')
   f=x['frozen'];key=x['physical_reading_key'];z=scoped[m,r,k]
   p,=[j for j in z['source_readings']if (j['physical_line'],j['raw_sha256'],j['slot']['slot'])==(f['physical_line'],f['raw_sha256'],0)]
   require(p['slot']['glosses']==f['physical_readings'][0]['gloss'] and not p['existing_proof_links'] and
     key==f"{p['source_edition']}:{p['physical_line']}:0",'source-only exact sports lexical reading changed')
   for b,j in x['current_base_loci'].items():
    a=read(f4,j);require(any(e['scope']==b and e['model']==m for e in a['live_scopes'])and base(m,b),'exact live original lexical anchor missing')
   for g in x['source_pins']:marker(n/'de-case-v116'/g['path'],g['raw_sha256'],g['markers'])
   append(m,r,k,key,x['classification'],x,'de')
  # Shared frozen RU native source and separate already-normalized English-edition lexical reading.
  native_proof=ru['edition_guards']['RU-native'];en=ru['edition_guards']['EN-ed']
  require(digest(native)==native_proof['edition_sha256']=='98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','RU native original edition mismatch')
  with gzip.open(native,'rb')as f:
   b=next(b0 for j,b0 in enumerate(f,1)if j==native_proof['line'])
  u=json.loads(b);require(sha(b)==native_proof['raw_sha256'] and (u['word'],u['pos'])==(native_proof['word'],native_proof['pos'])and
     [z['glosses']for z in u['senses']]==[z['gloss']for z in native_proof['senses']],'Russian original native sense locus changed')
  q0=ru['ranking'][lane];m=ru['model'];r=ru['reference'];q1=q0['rank_rows']['exact-recorded-competition'];k=q1['rank_ordinal'];q=lock(m,r,k)
  require(q==q1 and not q['comparator_can_affect_representative'] and q['current_F_upper']<q['confirmed_F_floor'] and not q0['global_certified'],
     'Russian proof is not an excuse to change a current recorded rank')
  ed,=[s for s in scoped[m,r,k]['source_readings']if s['slot']['id']==en['id']]
  require(ed['source_edition']==en['edition_sha256'] and ed['physical_line']==en['line']and ed['raw_sha256']==en['raw_line_sha256']and ed['slot']['glosses']==en['gloss'],'separate EN-ed exact source changed')
  p=n/'ru-pens-v115/shap-2.pdf';raw(p,ru['sources']['shaposhnikov']['asset_sha256'])
  b=subprocess.check_output(['pdftotext','-layout','-f','118','-l','118',str(p),'-'])
  require(sha(b)=='51cedea375377ff48356a3cee482b551569b856a4019d44306f6ad33667554d2' and 'чает пенсию' in b.decode(),'printed original historical Russian description drift')
  for si in (0,1,2):
   ids=[z for z in ru['reading_results']if f"ru:{native_proof['line']}:{si}"in z['keys']]
   require(len(ids)==1,'native Russian scope not separately documented')
   key=f"{native_proof['edition_sha256']}:{native_proof['line']}:{si}"
   append(m,r,k,key,ids[0]['decision'],dict(verified_exact_scope=native_proof['senses'][si],documentary_decision=ids[0],source_receipt=ru),'ru')
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in entries:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(entries)=={'less':9,'cond':11}[lane],'exact immutable whole-batch count')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(entries.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(entries),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','native','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.native,a.prev,a.out,a.lane)))
