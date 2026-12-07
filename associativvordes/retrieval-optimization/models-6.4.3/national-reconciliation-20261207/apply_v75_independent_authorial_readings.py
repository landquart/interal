#!/usr/bin/env python3
"""Replay source-scoped original-author readings without changing any comparator."""
import argparse,gzip,hashlib,io,json,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH
T='stage643_v75_exact_independent_authorial_national_readings'
BASE={'less':'46d55b6e95295aee91b2ffa73e44729b88d134b8710f128b778d76b577eb7fa1',
      'cond':'019987028b4dc7bf7667eb54e3d8f8fda65bdca3d6a6e91307f87f5683d2ec67'}
E=('exact-separate-mental-source-roles.jsonl','8df040f0947210884bdd5e7216ccd134e7ebc451ba433762fdb73f3cf95d3b94')
D=('v75-de-sektor-exact-documentary.jsonl','91f2d2ae4de4c183ca42e79fa856f61db04253adabcd23487b7e9c70adc6a02f')
sha=lambda b:hashlib.sha256(b).hexdigest()
M='stage643:model:ment:en:latin-pivot:mentalis'
S='stage643:model:sec:de:latin-pivot:sector'
TOK={'ahd-mental.html':'from Late Latin mentālis','kaptelinin-nardi.pdf':'"premental" life, that is, life pro- cesses prior to the emergence of psyche',
'strydom.html':'postmental or social gain by reinstating mentalism'}
SEG='alternative post-mental, social and scientism-relativising development'
def go(root,proof,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH,'immutable release input changed')
 export=root/'national'/'active-handoff-v74'/lane
 f=export/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank_bytes=gzip.open(f,'rb').read().splitlines(); byhash={sha(x):json.loads(x) for x in rank_bytes}; rh=digest(f)
 frequency=export/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz'
 fh=digest(frequency); frows=[x for x in map(json.loads,gzip.open(frequency,'rb')) if x['lexeme']=='et11:lexeme:7023']
 require(len(frows)==1,'exact English admitted anchor is not unique')
 active=frows[0]; checks={}
 def verify_path(name,prefix,h):
  p=proof/name
  require(name==prefix+p.name and digest(p)==h,'physical capture changed: '+name)
  return p
 def source(w,needle):
  name=w['physical_source_path']; p=verify_path(name,'primary/',w['blob_sha256'])
  ck=(name,w['physical_page'])
  if ck not in checks:
   if w['physical_page']:
    n=str(w['physical_page']); t=subprocess.check_output(['pdftotext','-layout','-f',n,'-l',n,str(p),'-']).decode()
   else:t=unescape(re.sub(r'<[^<>]*>','',p.read_text()))
   checks[ck]=re.sub(r'\s+',' ',t)
  t=checks[ck]; i=w['normalized_character_offset']
  require(t[i:i+len(needle)]==needle and sha(needle.encode())==w['span_utf8_sha256'],'authorial span drift')
 def packet(pair):
  p=proof/pair[0]; require(digest(p)==pair[1],'reviewed packet drift')
  return [x for x in map(json.loads,p.read_bytes().splitlines()) if x['lane']==lane]
 rows={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def pool(m,ref,q):
   p,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(p.encode())==q['pool_sha256'] and (q['lane'],q['model'],q['ref'])==(lane,m,ref) and
       json.loads(p)['recorded_competitors'][q['rank_ordinal']]==['external',ref,q['old_F_upper'],q['current_F_upper']],'typed comparator changed')
  for x in packet(E):
   ref=x['reference']; assert ref==x['word']+'\tadj'
   g=x['typed_comparison_guards']['74']; q=byhash[g['exact_typed_rank_row_sha256']]
   require(rh==g['rank_view_sha256'] and q['proof_links']==g['original_scope_proof_links'] and
           (g['pool_sha256'],g['rank_ordinal'])==(q['pool_sha256'],q['rank_ordinal']),'English exact export proof changed')
   pool(M,ref,q)
   a=x['active_approved_anchor']; require((a['active_approved_source_sha256'],a['active_approved_anchor_record_sha256'])==
       (fh,sha(canon(active).encode())) and {'scope':a['membership'],'sense':a['sense'],'model':M} in active['live_scopes'],'approved anchor locator drift')
   raw,=db.execute('select m.payload from membership m join binding b on m.id=b.membership_id where m.id=? and m.sense_id=? and b.model_id=?',
       (a['membership'],a['sense'],M)).fetchone()
   y=json.loads(raw); require(sha(raw.encode())==a['archive_payload_sha256'] and y['gloss']==a['gloss'] and y['documented_first_component']==a['first'],
       'English active anchor changed')
   source(x['base'],TOK['ahd-mental.html']); w=x['source']; source(w,TOK[Path(w['physical_source_path']).name])
   if x['word']=='postmental':source(w['same_document_hyphen_segmentation_corroboration'],SEG)
   key='external-original:'+sha(canon([x['word'],'adj',w['independent_source_id'],w['blob_sha256'],w['normalized_character_offset']]).encode())
   require(key==x['reading_key'] and all(x[n] for n in ('no_bare_scope_assignment','no_anatomical_source_migration','no_admission','no_rank_or_frequency_mutation','no_whole_retirement')),
           'unapproved reading widening')
   rows[M,ref,key]=x
  x,=packet(D); q=x['rank_locus']; rb=rank_bytes[q['line']-1]; d=json.loads(rb)
  require(q['row_sha256'] in {sha(rb),sha(rb+b'\n')} and d==q['record'] and (x['word'],x['pos'])==('Sektorwandel','noun') and x['no_admission_or_rank_mutation'],
          'German exact current record not recovered')
  pool(S,'Sektorwandel\tnoun',d)
  a=x['active_scope']
  raw,=db.execute('select m.payload from membership m join binding b on m.id=b.membership_id where m.sense_id=? and b.model_id=?',(a['sense'],S)).fetchone()
  require(json.loads(raw)['gloss']==a['gloss'],'German active gloss drift')
  with zipfile.ZipFile(root/'et11.zip') as ar:
   row=next(b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i==a['line'])
   require(a['row_sha256'] in {sha(row),sha(row.rstrip(b'\n'))} and json.loads(row)['id']==a['sense'],'German physical scope changed')
  for v in x['primary_publications']:
   p=verify_path(v['path'],'source/',v['sha256'])
   if v['mode']=='original_pdf_and_layout':
    n=str(v['page']); t=subprocess.check_output(['pdftotext','-layout','-f',n,'-l',n,str(p),'-'])
    require(t==verify_path(v['text_path'],'source/',v['text_sha256']).read_bytes() and
       v['marker'] in t.decode().splitlines()[v['exact_text_line']-1],'German physical citation drift')
   else:require(v['marker'] in p.read_text().splitlines()[v['line']-1],'German dictionary citation drift')
  key='external-original:'+sha(canon(['Sektorwandel','noun',x['primary_publications'][0]['sha256'],16,25]).encode())
  rows[S,'Sektorwandel\tnoun',key]=x
  from national_model_frequency_handoff import TABLES
  ledgers={r[0] for r in db.execute('select name from sqlite_schema')} & set(TABLES)
  for t in ledgers:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(c.isidentifier() for c in cols),'unexpected evidence schema')
   for k in rows:require(not db.execute('select 1 from '+t+' where '+' and '.join(c+'=?' for c in cols[:3]),k).fetchone(),'already recorded exact reading')
 require(len(rows)==3,'reviewed lane count drift')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(dict(lane=lane,language=x['language'],word=x['word'],pos=x['pos'],classification='documented_exact_original_authorial_reading',rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x))) for k,x in sorted(rows.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(rows),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args(); print(canon(go(a.root,a.proof,a.prev,a.out,a.lane)))
