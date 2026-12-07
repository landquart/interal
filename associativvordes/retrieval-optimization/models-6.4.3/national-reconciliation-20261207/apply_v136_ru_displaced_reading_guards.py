#!/usr/bin/env python3
"""Attach precise contradictory or separated readings without rehoming their bare comparators."""
import argparse,collections,gzip,hashlib,itertools,json,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v136_ru_displaced_exact_reading_notes'
P='a8b24f70aa4f7bee68ee59244069012b5df64ed37d964dcbe7f2e10e42d60ad5'
sha=lambda a:hashlib.sha256(a if isinstance(a,bytes) else a.encode()).hexdigest()
uri=lambda p:p.resolve().as_uri()+'?mode=ro&immutable=1'
def read(p,pos,h,obj):
 with gzip.open(p,'rb')as f:
  x=next(itertools.islice(f,pos-1,pos),None)
 require(x is not None and h in {sha(x),sha(x.rstrip(b'\r\n'))} and json.loads(x)==obj,'historical exact source line differs')
def apply(root,dbp,packet,lane):
 require(digest(packet)==P,'reviewed exact reading packet drift')
 rows=[(json.loads(b),sha(b))for b in packet.read_bytes().splitlines() if json.loads(b)['lane']==lane]
 require(len(rows)==2,'cold exact proof count differs')
 cache=root/'v107-original-cache/ru-original-lexical-cache.sqlite'
 require(digest(cache)=='667d8297eead4114b31d3776807bac31ca5e7479aebf8ac6b1b64f3fcef3fd68','pinned RU dictionary census drift')
 ex=root/f'active-handoff-v135/{lane}'
 verified=[]
 with sqlite3.connect(uri(cache),uri=True)as rd,sqlite3.connect(dbp)as db:
  db.execute('pragma foreign_keys=on');db.execute('begin immediate')
  for x,h in rows:
   q=x['exact_reading'];i,k=map(int,x['selector'].split(':'));w=q['word']
   lat=q['pos']; (hv,zb),=rd.execute('select sha256,body_z from raw where line=? and word=? and pos=?',(i,w,lat)).fetchall()
   b=zlib.decompress(zb); d=json.loads(b)
   require(sha(b)==hv==q['raw_sha256'] and d['etymology_text']==q['fixture'] and d['senses'][k]['glosses']==q['glosses'] and len(d['senses'])==q['article_scope_count'],'literal physical dictionary slot differs')
   require(x['no_membership_or_rank_or_frequency_mutation'] and x['sources'] and bool(x['latin']),'scope limit lost')
   if w=='процедура':
    require(x['cross_model']=='neither_processus_nor_processio','wrong exact proof role')
    a,=x['exact_legacy_preimages'];read(ex/f'{lane}-model-split-unassigned-comparators.jsonl.gz',*a)
    m=a[2]['legacy_model']
    z,=db.execute('select payload from stage643_owner_postroot_batch_model_split where legacy_model=?',(m,)).fetchall()
    z=json.loads(z[0]);require(not z['legacy_model_survives'] and z['lane']==lane,'retired prefix missing')
    for r in z['original_rank'].values():require(json.loads(r[1])['recorded_competitors']==a[2]['underlying_provenance'],'retired comparator cap evidence drift')
   else:
    require(w=='конкурс' and x['cross_model']=='not_concurrentia_exact_archive_3319','broken competing identities')
    g,=db.execute("select b.model_id,m.sense_id from binding b join membership m on b.membership_id=m.id where m.id='et11:membership:3319'").fetchall()
    require(g[1]=='et11:sense:3319','contrast anchor sense changed')
    for a in x['exact_current_preimages']:
     read(ex/f'{lane}-exact-recorded-competition.jsonl.gz',*a);j=a[2];m=j['model']
     pp=db.execute('select payload from stage643_current_recorded_pool where model=? order by rank_table',(m,)).fetchall()
     require(len(pp)==2,'missing exact comparison mirrors')
     for z, in pp:
      require(sha(z)==j['pool_sha256'] and json.loads(z)['recorded_competitors'][j['rank_ordinal']]==[j['kind'],j['ref'],j['old_F_upper'],j['current_F_upper']],'current bare/untyped bound drift')
   verified.append((w,x['selector'],canon(dict(lane=lane,proof_sha256=h,exact_documentary_record=x,
       no_whole_comparator_retirement=True,rank_membership_frequency_untouched=True,external_candidate_identity_uncertain=True))))
  db.execute('create table '+T+'(word text,exact_reading text,payload text not null,primary key(word,exact_reading)) without rowid')
  db.executemany('insert into '+T+' values (?,?,?)',sorted(verified))
  require(db.execute('pragma quick_check').fetchall()==[('ok',)]and not db.execute('pragma foreign_key_check').fetchall(),'sqlite provenance invalid')
  db.commit()
 return dict(lane=lane,scope_only_readings=len(verified),no_rank_or_membership_or_frequency_mutation=True)
def audit(pre,post,lane):
 with sqlite3.connect(uri(post),uri=True)as db:
  db.execute('attach ? as anchor',(uri(pre),))
  d=lambda sc:dict(db.execute(f'select name,sql from {sc}.sqlite_schema where name not like \'sqlite_%\''))
  a,b=d('anchor'),d('main')
  require(b.keys()-a.keys()=={T} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
  for t, in db.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   q='"'+t+'"'
   require(all(a==b for a,b in itertools.zip_longest(db.execute('select * from anchor.'+q),db.execute('select * from main.'+q))),'unrelated table changed '+t)
  rows=db.execute('select word,exact_reading,payload from '+T+' order by 1,2').fetchall()
  require(len(rows)==2 and all(json.loads(x[2])['lane']==lane and json.loads(x[2])['no_whole_comparator_retirement'] for x in rows),'scope not separately reported')
  return dict(lane=lane,preimage_sha256=digest(pre),output_sha256=digest(post),exact_held_reading_proposals=[list(x[:2])for x in rows],
      no_coverage_rank_or_membership_change=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('verb',choices=['apply','audit'])
 for k in ('root','index','packet','predecessor'):p.add_argument('--'+k,type=Path)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args()
 print(canon(apply(a.root,a.index,a.packet,a.lane)if a.verb=='apply'else audit(a.predecessor,a.index,a.lane)))
