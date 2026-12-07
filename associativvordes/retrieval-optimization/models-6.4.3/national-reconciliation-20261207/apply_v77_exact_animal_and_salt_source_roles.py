#!/usr/bin/env python3
"""Attach exact source roles; preserve salt reshaping and distinct senses."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v77_exact_animal_and_salt_source_roles'
BASE={'less':'d6b917575aa6d5cbad637c58005d5e8f0ab9664f5518520965f89539e1622eca',
      'cond':'ce679ef3c6ad60fdc7e504cb1a5d0e3304e27adbd76e07f5920731ee9d6be494'}
E='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
P='058b62ca13a74d2813dfed6385d4a1a8316ff48b6a9313306a3bf39b496dc086'
sha=lambda b:hashlib.sha256(b).hexdigest()
N={'animal-like','animallike','animal like','animal','salt cellar','salt-cellar','saltcellar','saler','salary','salt','saltshaker','salt shaker'}
def scan(raw):
 require(digest(raw)==E,'frozen English edition drift')
 n=re.compile(rb'"word"\s*:\s*"(' + b'|'.join(re.escape(x.encode()) for x in sorted(N)) +rb')"')
 rows=[]
 with gzip.open(raw,'rb') as f:
  for i,s in enumerate(f,1):
   if not n.search(s):continue
   j=json.loads(s)
   if j['lang_code']=='en' and j['word'] in N:
    rows.append(dict(line=i,raw_sha256=sha(s.rstrip(b'\r\n')),physical_line_sha256=sha(s),raw=s.decode().rstrip('\n'),
       word=j['word'],pos=j['pos'],senses=[{k:x.get(k) for k in ('glosses','id','tags')}for x in j['senses']]))
 return rows
def run(root,proof,prev,out,lane,original,verify=None):
 p=proof/'exact-en-high-impact-source-holds.jsonl'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(p)==P and digest(original)==E,'release preimage or source drift')
 want=list(map(json.loads,(proof/'exact-dump-bases.jsonl').read_bytes().splitlines()))
 census=scan(original) if verify is None else list(map(json.loads,verify.read_bytes().splitlines()))
 require(want==census,'exact original English physical census changed')
 d={(w['word'],w['line']):w for w in census}
 model_names={'animal-like':'stage643:model:anim:en:latin-pivot:animalis','salt cellar':'stage643:model:sal:en:latin-pivot:salarius'}
 variants={'animal-like':{'animal-like','animallike','animal like'},'salt cellar':{'salt cellar','salt-cellar','saltcellar'}}
 lex_bases={'animal-like':{'animal'},'salt cellar':{'saler','salt','saltshaker','salt shaker','salary'}}
 needles={'ahd-animal.html':'neuter of animālis','tlfi-saliere.html':"de l'adj. lat. salarius"}
 h=root/'national'/'active-handoff-v76'/lane
 f=h/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank=list(map(json.loads,gzip.open(f,'rb')))
 f0=root/'national'/'active-handoff-v75'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 ranked={}
 for w,m in model_names.items():
  rr=[x for x in rank if x['kind']=='external' and x['model']==m and x['ref'] and x['ref'].split('\t')[0]==w]
  ranked[m]=rr
 active=list(map(json.loads,gzip.open(h/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz','rb')))
 rows={}; sources={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for x in map(json.loads,p.read_bytes().splitlines()):
   if x['lane']!=lane:continue
   m=x['model']; w=x['word'];pos=x['pos'];r=x['reference'];i=x['source_slot']; key=x['source_sense']
   require(m==model_names[w] and r==w+'\t'+pos and x['source_edition']==E and
       all(x[k] for k in ('no_mutation','no_bare_assignment','no_whole_comparator_retirement')),'role scope widened')
   needed=('word','pos','line','raw_sha256','senses')
   require(x['full_frozen_target_and_spelling_inventory']==[{k:z[k]for k in needed} for z in census if z['word'] in variants[w]] and
       x['base_records']==[{k:v for k,v in z.items() if k!='raw'} for z in census if z['word'] in lex_bases[w]],'full original source role inventory drift')
   z=d[w,x['source_line']]; j=json.loads(z['raw']); s=j['senses'][i]
   require(z['raw_sha256']==x['source_hash'] and j['pos']==pos and s['id']==key and s['glosses']==x['source_glosses']
       and j.get('etymology_text')==x['literal_formation'],'frozen exact sense changed')
   for v in x['independent_originals']:
    if 'blob_sha256' not in v:
     require(w=='salt cellar' and v['url']=='https://www.merriam-webster.com/dictionary/saltcellar','unverified auxiliary locator')
     continue
    n=Path(v['physical_source_path']).name; b=proof/'primary'/n
    require('primary/'+n==v['physical_source_path'] and digest(b)==v['blob_sha256'],'independent dictionary source changed')
    if n not in sources:sources[n]=re.sub(r'\s+',' ',unescape(re.sub(r'<[^<>]*>','',b.read_text())))
    i0=v['normalized_character_offset']; needle=needles[n]
    require(sources[n][i0:i0+len(needle)]==needle and sha(needle.encode())==v['span_utf8_sha256'],'exact original historical locator changed')
   q=x['rank_guards']['75']; rr=ranked[m]
   require(q['stream_sha256']==digest(f0) and q['exact_rows']==[dict(record=z,row_sha256=sha(canon(z).encode())) for z in rr],
           'rank rows or first scope changed between V75 and V76')
   t=[z for z in rr if z['ref']==r]; d0,=t
   raw0,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(raw0.encode())==d0['pool_sha256'] and json.loads(raw0)['recorded_competitors'][d0['rank_ordinal']]==
       ['external',r,d0['old_F_upper'],d0['current_F_upper']],'comparator locator changed')
   a=x['current_active_archive_anchor']; aa=[z for z in active if any(v['scope']==a['scope'] and v['model']==m for v in z['live_scopes'])]; ar,=aa
   raw,=db.execute('select m.payload from membership m join binding b on m.id=b.membership_id where m.id=? and b.model_id=?',(a['scope'],m)).fetchone()
   u=json.loads(raw)
   require(sha(raw.encode())==a['archive_body_sha256'] and (u['gloss'],u['documented_first_component'])==(a['gloss'],a['first']) and
      sha(canon(ar).encode())==a['active_record_sha256'],'approved model anchor changed')
   k=m,r,key
   require(k not in rows,'duplicate exact formation')
   rows[k]=dict(lane=lane,language='en',word=w,pos=pos,classification='hold_'+x['decisional_role'],
                rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(c.isidentifier() for c in cols),'unexpected evidence schema')
   for k in rows:require(not db.execute('select 1 from '+t+' where '+' and '.join(c+'=?' for c in cols[:3]),k).fetchone(),'already recorded exact reading')
 require(len(rows)==3,'unexpected counts')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(v)) for k,v in sorted(rows.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(rows),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out','original'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--verified-census',type=Path);p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.original,a.verified_census)))
