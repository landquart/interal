#!/usr/bin/env python3
"""Replay surviving English typed documentary roles without overwriting earlier holds."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tempfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v83_exact_remaining_english_typed_roles'
BASE={'less':'61396053bdac8f209e2e00cde87ad55e184252536f9e69fdff85c9c4f799fc6f',
      'cond':'dfb9c533d750ab86c970032782f8dc1d53e12b92a69f52e38ee9ea6f3f26b3a7'}
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
D='13119f25b5b66b256ddcd59a88f6c1002e03c0b2fb538f75202894f9d50a5914'
PACK={
'frozen-exact-positive-roles.jsonl':('1452a64cd57808116244a05184bf9fefa358d1355ee2c2037982755a78296aaa',6),
'frozen-exact-distinct-holds.jsonl':('98c504184b996f7913245533c2f9a4cb6f7bdab9375de0be728c50e6ca1ca490',5),
'external-original-undevolved-roles.jsonl':('0b7d8a07678250689aad7b0b6b18bc908179aa8b9350a93a744df0a6c0a3d2f4',1)}
N={'absolute state','quester','undevolved'}
MARK={'ahd-absolute.html':'absolūtus','ahd-state.html':'from Latin status','ahd-quest.html':'from Latin quaesta','ahd-devolve.html':'Latin dēvolvere',
      'scotlaw.pdf':'reserved or undevolved fields','gaullieur.txt':'absolute state did not exist'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def scan(raw):
 require(digest(raw)==ED,'whole original enabled source drift')
 rx=re.compile(rb'"word"\s*:\s*"(' +b'|'.join(w.encode() for w in sorted(N))+rb')"')
 rows=[]
 with gzip.open(raw,'rb') as f:
  for i,s in enumerate(f,1):
   if not rx.search(s):continue
   j=json.loads(s)
   if j['lang_code']=='en' and j['word'] in N:
    rows.append(dict(line=i,raw_sha256=sha(s.rstrip(b'\r\n')),physical_line_sha256=sha(s),raw=s.decode().rstrip('\n'),
       word=j['word'],pos=j['pos'],senses=[{k:x.get(k) for k in ('glosses','id','tags')}for x in j['senses']]))
 return [dict(line=r['line'],raw_sha256=r['raw_sha256'],raw=r['raw'],word=r['word'],pos=r['pos']) for r in rows]
def run(root,proof,prev,out,lane,original,receipt=None):
 h=root/'national'; require(not out.exists() and digest(prev)==BASE[lane] and digest(original)==ED,'immutable released source drift')
 dump=proof/'exact-dump-bases.jsonl';require(digest(dump)==D,'old exact evidence scan changed')
 expect=[{k:x[k] for k in ('line','raw_sha256','raw','word','pos')} for x in map(json.loads,dump.read_bytes().splitlines()) if x['word'] in N]
 inventory=scan(original) if receipt is None else list(map(json.loads,receipt.read_bytes().splitlines()))
 require(inventory==expect,'original exact senses/spellings not fully reproduced'); inv={v['line']:v for v in inventory}
 f=h/'active-handoff-v82'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank={sha(x.rstrip(b'\n')):json.loads(x) for x in gzip.open(f,'rb')}
 rh=digest(h/'active-handoff-v81'/lane/f'{lane}-exact-recorded-competition.jsonl.gz')
 freq={x['lexeme']:x for x in map(json.loads,gzip.open(h/'active-handoff-v82'/lane/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz','rb')) if x['language']=='en'}
 docs={}
 def doc(z):
  n=Path(z['physical_source_path']).name; b=proof/'primary'/n
  key=n,z.get('physical_page')
  if key not in docs:
   require(z['physical_source_path']=='primary/'+n and digest(b)==z['blob_sha256'],'independent source capture drift')
   if z.get('extraction')=='ocr':
    p=str(z['physical_page']); im=subprocess.check_output(['pdftoppm','-f',p,'-l',p,'-r','150','-png','-singlefile',str(b)])
    txt=subprocess.run(['tesseract','stdin','stdout'],input=im,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True).stdout.decode()
   else:
    txt=b.read_text()
    if not z.get('extraction'):txt=unescape(re.sub(r'<[^<>]*>','',txt))
   docs[key]=re.sub(r'\s+',' ',txt)
  t=docs[key]; i=z['normalized_character_offset'];s=MARK[n]
  require(t[i:i+len(s)]==s and z['span_utf8_sha256']==sha(s.encode()),'exact source span moved')
 rows={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for fn,(checksum,n) in PACK.items():
   p=proof/fn; require(digest(p)==checksum,'reviewed exact scope packet changed')
   pp=[x for x in map(json.loads,p.read_bytes().splitlines()) if x['lane']==lane]
   require(len(pp)==n,'reviewed exact scopes not fully sustained')
   for x in pp:
    m=x['model'];w=x['word'];part=x['pos'];r=x['reference'];g=x['rank_guard'];z=rank[g['exact_record_sha256']]
    require(w in N and r==w+'\t'+part and x['no_frequency_rank_bare_or_admission_change'] and
       (z['lane'],z['model'],z['ref'],z['rank_ordinal'],z['kind'],z['pool_sha256'])==
       (lane,m,r,g['ordinal'],'external',g['pool_sha256']) and g['stream_sha256']==rh,'exact active comparator guard drift')
    q,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
    require(sha(q.encode())==z['pool_sha256'] and json.loads(q)['recorded_competitors'][z['rank_ordinal']]==
       ['external',r,z['old_F_upper'],z['current_F_upper']],'active record does not match old sealed source')
    a=x['independent_active_anchor'];t=freq[a['lexeme']]
    q,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.id=? and m.sense_id=? and t.model_id=?',
       (a['scope'],a['sense'],m)).fetchone()
    j=json.loads(q);require((j.get('gloss'),j['documented_first_component'])==(a['gloss'],a['first']) and sha(q.encode())==a['archive_body_sha256'] and
       {'scope':a['scope'],'sense':a['sense'],'model':m} in t['live_scopes'] and sha(canon(t).encode())==a['active_record_sha256'],'exact existing archived or owner anchor changed')
    doc(x['independent_base_doc'])
    if fn.startswith('external-'):
     y=x['source'];doc(y)
     key='external-original:'+sha(canon([w,part,y['independent_source_id'],y['blob_sha256'],y['normalized_character_offset']]).encode())
     require(key==x['reading_key'] and w=='undevolved' and not x['anatomical_or_original_dictionary_slot_inherited'],'source-specific scope widened')
     c='documented_exact_original_document_use'
    else:
     y=inv[x['source_line']];j0=json.loads(y['raw']);s=j0['senses'][x['source_slot']]
     require(x['source_edition']==ED and (x['source_hash'],w,part,x['source_sense'],x['source_glosses'],x['literal_formation'])==
        (y['raw_sha256'],j0['word'],j0['pos'],s['id'],s['glosses'],j0.get('etymology_text')),'original frozen dictionary sense drift')
     if x.get('exact_original_usage_receipt'):doc(x['exact_original_usage_receipt'])
     prior=[p for p in z['proof_links'] if p['reading_key']==s['id']]
     require(prior==x['old_same_slot_preserved'],'existing exact unmodified hold bridge drift')
     if prior:
      require(fn.startswith('frozen-exact-positive') and len(prior)==1 and len(z['proof_links'])==8,'do not replace an older hold')
      key='corroborating-original:'+sha(canon([s['id'],prior[0]['source_proof_sha256'],x['independent_base_doc']['span_utf8_sha256']]).encode())
      c='hold_prior_reading_preserved_new_distinct_corroborating_authority'
     else:
      key=s['id'];c='documented_exact_rejoined_source_reading' if fn.startswith('frozen-exact-positive') else 'hold_exact_original_source_limit'
    k=m,r,key
    require(k not in rows,'duplicate reviewed exact locus')
    rows[k]=dict(lane=lane,language='en',word=w,pos=part,classification=c,
       rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in rows:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(rows)==12,'protected continuation scope count changed')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(rows.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(rows),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out','original'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--verified-census',type=Path);p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.original,a.verified_census)))
