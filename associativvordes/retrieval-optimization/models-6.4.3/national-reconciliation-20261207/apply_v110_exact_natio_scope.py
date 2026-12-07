#!/usr/bin/env python3
"""Replay the exact English NASC/natio scopes while preserving independent interval bounds."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v110_exact_natio_scope'
BASE={'less':'5a85af65a60c6bfc5af719c6c71add598520d0ae05161107d4cdd514f0565279',
      'cond':'60261630d5a11b342a99e27aeffc79c2553f7d3f9799103ef542f9468978add1'}
PACK={'en-natio-v110':('en-natio-v108-exact-roles.jsonl','df36d4e7f393b5f7fce11d7a11e165692ccbc45db126b133727665e239ccb9ed',1,12)}
sha=lambda b:hashlib.sha256(b).hexdigest()
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 rows=[]
 for directory,(name,d,a,b) in PACK.items():
  p=proof/name;require(digest(p)==d,'exact review packet changed')
  rr=[x for x in map(json.loads,p.read_bytes().splitlines()) if x['lane']==lane]
  require(len(rr)==(a if lane=='less'else b),'exact review packet multiplicity')
  rows.extend((directory,x)for x in rr)
 ans={}; asset={}; sources={}; members={}
 def raw(p,q):
  if p not in sources:sources[p]=digest(p)
  require(sources[p]==q,'source byte digest drift: '+str(p))
 def read(p,o):
  if p not in asset:asset[p]=(digest(p),gzip.open(p,'rb').readlines())
  hh,lines=asset[p];b=lines[o['line']-1]
  require(o.get('export_sha256',o.get('file_sha256'))==hh and o['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))},'independently pinned source locator moved')
  return json.loads(b)
 def marker(p,d,markers):
  raw(p,d)
  samples=text(p)
  if p.suffix=='.html':
   from html.parser import HTMLParser
   class Page(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.a=[]
    def handle_data(self,d):self.a.append(d)
   pp=Page();pp.feed(p.read_text(encoding='utf-8'));samples=(*samples,normalized(' '.join(pp.a)),normalized(''.join(pp.a)))
  require(all(any(normalized(s) in v for v in samples) for s in markers),'exact source locus moved '+str(p)+' '+repr(markers))
 def gmember(m,h):
  if m not in members:
   g=n/'v91-bulk-exact/gcide-0.54.tar.xz';raw(g,GC)
   with tarfile.open(g,'r:xz')as a:members[m]=a.extractfile(m).read()
  b=members[m];require(sha(b)==h,'GCIDE member SHA drift');return b
 h7=n/f'active-handoff-v108/{lane}'
 h8=n/f'active-handoff-v109/{lane}'
 rank7=h7/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank8=h8/f'{lane}-exact-recorded-competition.jsonl.gz'
 q8={(a['model'],a['ref'],a['rank_ordinal']):a for a in map(json.loads,gzip.open(rank8,'rb'))if a['kind']=='external'}
 cv=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 raw(cv,'5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28')
 loc={(a['model'],a['reference'],a['rank_ordinal']):a for a in map(json.loads,gzip.open(cv,'rb'))if a['lane']==lane}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db,zipfile.ZipFile(archive)as ar:
  lines=ar.read('database/senses.jsonl').splitlines(keepends=True)
  def base(m,mid):
   return db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
  def exact_current(m,r,k,a):
   pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(pp.encode())==a['pool_sha256'] and json.loads(pp)['recorded_competitors'][k]==['external',r,a['old_F_upper'],a['current_F_upper']],'current exact ranking witness drift')
  for directory,x in rows:
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'];word,pos=r.split('\t');now=q8[m,r,k]
   exact_current(m,r,k,now)
   old=read(rank7,x['exact_recorded_source_locus'])
   require(old==now and old['proof_links']==x['protected_prior_unchanged'] and x['exact_recorded_pool_sha256']==now['pool_sha256'] and
       x['no_rank_admission_or_frequency_changes'] and x['no_new_positive_typed_F_witness'] and x['other_readings_remain_open'],'exact NASC proof scope changed')
   us=(x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],x['source_sense'],x['exact_gloss'],x['source_etymology'])
   a=x['base_scope'];bb=lines[a['archive_sense_line']-1];bp,si,_=base(m,a['live_scope'])
   require(si==a['id'] and a['archive_sense_line_sha256'] in {sha(bb),sha(bb.rstrip(b'\n'))} and
       json.loads(bb)['gloss']==json.loads(bp)['gloss']==a['gloss'],'exact NASC active archive evidence changed')
   for s in x['sources']:
    if 'member' in s:
     b=gmember(s['member'],s['member_sha256'])[s['byte_offset']:s['byte_stop']]
     require(s['archive_sha256']==GC and sha(b)==s['block_sha256'],'approved Webster section changed')
     for tag,lab in ((b'ety','etymology_sha256_list'),(b'def','definition_sha256_list')):
      require([sha(z)for z in re.findall(rb'<'+tag+rb'>(.*?)</'+tag+rb'>',b,re.S)]==s[lab],'exact Webster scope changed')
    else:marker(n/directory/s['path'],s['body_sha256'],s['markers'])
   w=x['approved_independent_same_model_witness']
   pp,=db.execute('select lexeme_id from membership m join binding t on t.membership_id=m.id where m.id=? and t.model_id=?',(w['scope'],m)).fetchone()
   t,=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()
   cc,=[e for e in json.loads(t)['documented_candidates']if e['lexeme']==pp]
   require(cc['F'][0]==w['F_lower'] and x['current_F_upper']==now['current_F_upper'] and
        x['current_F_upper']<w['F_lower'] and w['strict_order_only'],'unsupported independent frequency priority bound')
   cls=x['classification'];la='en'
   key=us[4]
   matches=[v for v in loc[m,r,k]['source_readings']if
           (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id']or f"{v['source_edition']}:{v['physical_line']}:{v['slot']['slot']}",v['slot']['glosses'],v['formation_literal'])==us]
   require(len(matches)==1 and not matches[0]['existing_proof_links'] and not any(g['reading_key']==key for g in now['proof_links'])
    and not matches[0]['slot']['form_of'] and not matches[0]['slot']['alt_of'],'inexact or double-counted source scope')
   require((m,r,key) not in ans,'duplicate scope')
   ans[m,r,key]=dict(lane=lane,language=la,word=word,pos=pos,classification=cls,
     rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)==len(rows),'exact scope count')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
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
