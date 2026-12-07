#!/usr/bin/env python3
"""Replay exact tied source leads without identifying untyped records or admitting new words."""
import argparse,base64,gzip,hashlib,json,math,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from html.parser import HTMLParser
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH,CACHES
from apply_v44_parent_reading_disambiguation import GC,plain
from apply_national_recovered_exact_cohorts import load_printed_members
T='stage643_v82_exact_tail_en_de_source_roles'
BASE={'less':'b44779d8c65f9b3d782dbc327b310c4b3408e7202ebee8c2d7df71b8e149497c',
      'cond':'547205ba8b663cfbe3da4e213f6fbcf8161729ed0a085c4db52ccc6ab661c1ed'}
PACK=(
 ('v81-v82-exact-english-tail-source-roles.jsonl','f28fe1ca503880c56d39593c2dae88499da7a13c67b64c27d58bd8bcd62af76a'),
 ('v82-de-exact-new-roles.jsonl','85d676808fe75d63a0dff95fd784e87082939f848eb4305227aec7a84f469ecb'))
sha=lambda b:hashlib.sha256(b).hexdigest()
class Text(HTMLParser):
 def handle_data(self,d):self.a.append(d)
def go(root,proof,prev,out,lane):
 h=root/'national'; f=h/'sealed-source-cache/en-physical-rows.jsonl.gz'; gc=h/'v44-proof/gcide-0.54.tar.xz'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(f)==CACHES['en'] and digest(gc)==GC and digest(root/'et11.zip')==ARCH,'immutable release source drift')
 def load(pair):
  n,s=pair;p=proof/n;require(digest(p)==s,'reviewed exact input drift')
  return [x for x in map(json.loads,p.read_bytes().splitlines()) if x['lane']==lane]
 en,de=map(load,PACK); require(len(en)==len(de)==2,'scope coverage changed')
 ids={x['source_line'] for x in en}; native={x['line']:x for x in map(json.loads,gzip.open(f,'rb')) if x['line'] in ids}
 named={z['member'] for x in en for z in x['independent_base_proof'] if 'member' in z}
 print_scope=load_printed_members(gc,named); rank=h/'active-handoff-v81'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rlines=gzip.open(rank,'rb').readlines(); rh=digest(rank)
 legacy=h/'v51-reused-legacy-provenance/legacy-grouped-external-source-records.jsonl.gz'
 leglines={x['legacy_locus']['pack_line'] for x in de if x['legacy_locus']}
 with gzip.open(legacy,'rb') as lg: ll={i:b for i,b in enumerate(lg,1) if i in leglines}
 scope_lines={x['base_scope']['line'] for x in de}
 with zipfile.ZipFile(root/'et11.zip') as ar:
  archive={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i in scope_lines}
 result={}; physical={}
 def html(key,p):
  if key not in physical:
   t=Text();t.a=[];t.feed(p.read_text(errors='replace'));physical[key]=' '.join(' '.join(t.a).split())
  return physical[key]
 def put(x,l,m,w,p,k,c):
  r=w+'\t'+p; a=m,r,k
  require(a not in result,'duplicate slot in reviewed queue')
  result[a]=dict(lane=lane,language=l,word=w,pos=p,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def base(id0,m):
   q,=db.execute('select m.payload from membership m join binding t on m.id=t.membership_id where m.sense_id=? and t.model_id=?',(id0,m)).fetchone()
   return q
  def pool(t,m):
   q,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
   return q,json.loads(q)['recorded_competitors']
  for x in en:
   m=x['model'];w=x['word'];pos=x['pos'];s=x['source_sense'];l=x['source_line'];n=x['source_slot'];ref=x['reference']
   require(ref==w+'\t'+pos and x['no_equivalent_active_sense_implied'] and not any(x[k] for k in ('frequency_changed','rank_changed','membership_admitted')),
       'would equate distinct senses')
   z=native[l];b=base64.b64decode(z['raw_base64'],validate=True);j=json.loads(b);f0=j['senses'][n]
   require(sha(b)==z['raw_sha256']==x['source_hash'] and (j['word'],j['lang_code'],j['pos'],f0['id'],f0['glosses'])==(w,'en',pos,s,x['source_glosses']),
       'frozen exact scope drift')
   a=x['source_archival_anchor'];q=base(a['record']['sense'],m)
   require(sha(q.encode())==a['hash'] and json.loads(q)==a['record'],'admitted independent anchor drift')
   require({z['table'] for z in x['active_v81_rank_scopes']}=={'stage643_model_rank','stage643_working_rank'},'two mirror guards not supplied')
   for z in x['active_v81_rank_scopes']:
    t=z['table'];p,L=pool(t,m);q,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    require(sha(p.encode())==z['pool_sha256'] and sha(q.encode())==z['rank_sha256'] and L[z['ordinal']]==z['record'] and
       z['record'][:2]==['external',ref],'exact live English rank role drift')
   for z in x['independent_base_proof']:
    if 'member' in z:
     hs,b=print_scope[z['member']];a=b[z['offset']:z['end']]
     require(hs==z['member_sha256'] and sha(a)==z['source_record_sha256'] and z['locator'].casefold() in plain(a.decode('latin1')).casefold(),'printed witness drift')
    else:
     n=z['file'];p=proof/'source-en'/n
     require(n==p.name and digest(p)==z['sha256'],'original author witness bytes changed')
     if page:=z['physical_page']:
      t=' '.join(subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(p),'-']).decode().split())
     else:t=html(('en',n),p)
     require(z['locator'].casefold() in t.casefold(),'original publisher wording drift')
   put(x,'en',m,w,pos,s,'hold_exact_sourced_formation_distinct_lexical_reading')
  for x in de:
   m=x['model'];w=x['word'];ref=x['ref'];a=x['base_scope'];z=x['exact_recorded_source_locus'];b=rlines[z['line']-1];rr=json.loads(b)
   require(ref==w+'\tnoun' and z['file_sha256']==rh and z['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and
     (rr['model'],rr['ref'],rr['lane'],rr['rank_ordinal'],rr['proof_links'])==(m,ref,lane,x['rank_ordinal'],[]) and x['status']=='new_exact_documentary_model_role_only','current exact German role changed')
   p,L=pool('stage643_model_rank',m); require(sha(p.encode())==rr['pool_sha256']==x['exact_recorded_pool_sha256'] and
       L[x['rank_ordinal']]==['external',ref,rr['old_F_upper'],rr['current_F_upper']],'German live index comparator drift')
   b=archive[a['line']];j=json.loads(b)
   require(a['raw_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and (j['id'],j['gloss'])==(a['id'],a['gloss']) and json.loads(base(a['id'],m))['gloss']==a['gloss'],
       'German exact archived/live base diverged')
   if d:=x['legacy_locus']:
    b=ll[d['pack_line']];j=json.loads(b);p=proof/'source-de'/Path(d['path']).name
    q=base64.b64decode(j['raw_base64'],validate=True);j0=json.loads(q)
    require(sha(b)==d['pack_row_sha256'] and (j['archive_sha256'],j['line'])==(d['pinned_archive_sha256'],d['physical_line']) and
        q==p.read_bytes() and sha(q)==d['whole_sha256'] and j0['senses'][d['slot']]['glosses']==[d['gloss']],
        'older original label or source slot drift')
   for d in x['sources']:
    n=Path(d['path']).name;p=proof/'source-de'/n;require(d['path']=='source/'+n and digest(p)==d['sha256'],'German original evidence changed')
    if 'markers' in d:require(all(v in html(('de',n),p) for v in d['markers']),'German proof source marker drift')
    else:require(w=='Kontaktdruck' and 'Ein Kontaktdruck ist ein Druck' in p.read_text(),'indexed original limited context drift')
   k='external-original:'+sha(canon([w,'noun',x['sources'][0]['sha256'],a['id']]).encode())
   put(x,'de',m,w,'noun',k,'documented_exact_original_donor_first_event')
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in result:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(result.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(result),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(go(a.root,a.proof,a.prev,a.out,a.lane)))
