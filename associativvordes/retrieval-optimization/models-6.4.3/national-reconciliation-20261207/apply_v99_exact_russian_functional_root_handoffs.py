#!/usr/bin/env python3
"""Replay exact Russian root-form evidence without automatic candidate admission."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
from apply_v98_exact_port_jac_formalis import normalized,text
T='stage643_v99_exact_ru_functional_root_handoffs'
BASE={'less':'6e4d45803277d472b8e06cd5dcc98fe9b76d5d48725d4708fd8c555e9f070f39',
      'cond':'7b3e4053eb833abd12f991d7ad4cd1165241d029349d49f4e88c3e5d18fecd5a'}
P='7d5e83bfea2d92adf6cca6c4438dba8bd6e8fbca59cd71c76e0653e85f1df104'
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
MAP={'мебель':('mov','hold_exact_contracted_mobilis_allomorph_requires_scope_adjudication'),
 'рояль':('reg','hold_exact_retained_g_reflex_but_rederivation_route_and_admission_open'),
 'штат':('st','documented_exact_regular_root_form_reflex_admission_open')}
def sha(b):return hashlib.sha256(b).hexdigest()
def run(n,proof,archive,prev,out,lane):
 p=proof/'ru-three-functional-root-public-proof.json'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(p)==P and digest(archive)==ARCH,'immutable release source input changed')
 q=json.loads(p.read_bytes());require(not q['changes_applied'] and q['version']==96 and set(q['study'])==set(MAP) and 'methodology_paragraphs'not in q['authority'],'exact protected source-scope drift')
 z=gzip.open(n/'active-handoff-v96'/lane/f'{lane}-exact-recorded-competition.jsonl.gz','rb').readlines()
 wh=q['guards'][lane]
 require(digest(n/'active-handoff-v96'/lane/f'{lane}-exact-recorded-competition.jsonl.gz')==wh['file_sha256'],'immutable old export drift')
 now={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,gzip.open(n/'active-handoff-v98'/lane/f'{lane}-exact-recorded-competition.jsonl.gz','rb'))}
 D=n/'ru-form-scope-v98'
 marks={'lex-mobile.html':['for movibilis, from moveo'],'meuble.html':['issu du latin mobilis'],
        'anglade-63.html':['regalem > reial, royal'],'academie-royal.pdf':['regiel','issu du latin regalis'],
        'ids-staat.html':['ʃtaːt'],'duden-staat.html':['ist aus lateinisch-mittellateinisch status'],
        'tcyganenko.html':['staat усвоено в звучании начальных [шт]','штат1','штат2']}
 with zipfile.ZipFile(archive)as ar:
  a=ar.open('database/families.jsonl');rr={i:b for i,b in enumerate(a,1) if i in {v['line']for v in q['authority']['family_roots'].values()}}
  for f,k in q['authority']['family_roots'].items():
   b=rr[k['line']]
   require(k['raw_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and json.loads(b)==k['authority'] and k['authority']['source_family_id']==f,'family root boundary drift')
 outrows={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  for a in wh['comparisons']:
   old=a['row'];m=old['model'];ref=old['ref'];w,pos=ref.split('\t');k=m,ref,old['rank_ordinal'];word=MAP[w]
   require(old['lane']==lane and old['kind']=='external' and old['family']=='et11:family:'+word[0] and now[k]==old and json.loads(z[a['line']-1])==old and
       a['sha256'] in {sha(z[a['line']-1]),sha(z[a['line']-1].rstrip(b'\n'))},'exact archived and current comparator changed')
   for t,g in wh['rank_guards'][w].items():
    p0,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
    r0,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    require((sha(p0.encode()),sha(r0.encode()))==(g['old_pool_SHA256'],g['old_rank_SHA256']),'exact old mirrored candidate proof drift')
   for b in wh['approved_pivot_witnesses'][w]:
    pl,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.id=? and m.sense_id=? and t.model_id=?',(b['scope'],b['sense'],m)).fetchone()
    require(sha(pl.encode())==b['payload_sha256'] and json.loads(pl)['documented_first_component']==b['component'],'active exact model anchor changed')
   require(not db.execute('select 1 from lexical_identity where language=? and word=?',('ru',w)).fetchone(),'would misuse a fresh outside form as established active')
   for hit in q['study'][w]['source']:
    f=D/hit['path'];require(f.parent==D and digest(f)==hit['sha256'],'original authorial source bytes drift')
    if f.name=='tcyganenko.html': raw=f.read_bytes().decode('utf-8','replace');v=(normalized(re.sub(r'<[^>]+>',' ',raw)),normalized(re.sub(r'<[^>]+>','',raw)))
    elif f.suffix=='.pdf':v=(normalized(subprocess.check_output(['pdftotext','-layout','-f','50','-l','50',str(f),'-']).decode('utf-8')),)
    else:v=text(f)
    require(all(any(normalized(s) in z for z in v)for s in marks[f.name]),'exact root-donor or form marker missing: '+f.name)
   native,=[x for x in q['exact_frozen_scope'][w]if x['source']!='ru.gz']
   support=native['senses'] if w=='штат'else native['senses'][:1]
   if w=='штат':require(len(support)==3 and '[ʂtat]'in native['ipa'],'native root-scope set changed')
   for s in support:
    rk=f"root-form-review:{native['source_sha256']}:{native['line']}:{s['slot']}"
    require(not any(g['reading_key']==rk for g in old['proof_links']),'duplicate exact root-form evidence')
    outrows[m,ref,rk]=dict(lane=lane,language='ru',word=w,pos=pos,classification=word[1],
      frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,
      apply_as_admission_automatically=False,verification_scope=s,record_cause=q['study'][w],methodology_digest=q['authority']['methodology_extraction_sha256'])
  require(len(outrows)==5,'scope counts drift')
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cc=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cc)==4 and all(s.isidentifier()for s in cc),'unknown prior proof schema')
   for k in outrows:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cc[:3]),k).fetchone(),'scope reprocessed')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(outrows.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(outrows),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
