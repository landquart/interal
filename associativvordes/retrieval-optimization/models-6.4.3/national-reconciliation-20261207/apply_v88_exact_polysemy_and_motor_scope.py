#!/usr/bin/env python3
"""Replay tightly scoped real, fine, and native Motor documentary roles."""
import unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v88_exact_polysemy_and_motor_scope'
BASE={'less':'e94776602babce853f68205760a4a117cd1949136eda5a7b6293899461d0889c',
      'cond':'20d4378d0c9671f2e33e25fb3d4cd0570646aca9a7e153c23446fea6d13cc403'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
'fine-exact-v87-nine-readings.jsonl':'5bdc98658d252de4148c91cff158739c4456f169004cf6c9cc0d39f3ea40abc6',
'headword-inventory-24375-24381.jsonl':'1f1c91a5348eebe8737ee30f2ba6f9c6c44072b27fc109cb433c3737c9656c72',
'real-head-inventory.jsonl':'fd97f5c05e764bdbac251d30be7119e2fc1f5e68849da37bf907b4a36365d909',
'v87-real-contrary.jsonl':'c9cac7e8815d4848878117da0e3693b61bf7ea7561be0a13c6e3513df473efee',
'v87-real-exact-audit.jsonl':'86eebb5c468637bbf3a252ee683f1fc7b51f3b9c7a2db41479c9085694246088',
'v87-real-hold.jsonl':'6760312ad2f84faf29de965275b43997f93c9338bbc09c12d79986599ee64139',
'v87-real-positive.jsonl':'0ee25bb7ab870af543f54b5fbff3515ffea56e0cc4088680838a3bdb4d26064a',
'v88-de-motor-second-locus-exact.jsonl':'732dfe4645775e5c12c9f3fc2f173d9d1c0987f67c90ec5df54082e76870ab37'}
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def normalized(s):
 return ' '.join(unicodedata.normalize('NFC', unescape(s)).split()).casefold()
def text(p):
 b=p.read_bytes()
 try: s=b.decode('utf-8')
 except UnicodeDecodeError:
  require(p.name=='Motorblock.html','unexpected non-UTF8 exact source')
  s=b.decode('cp1252')
 if p.suffix!='.html':return (normalized(s),)
 return tuple(normalized(re.sub(r'<[^>]+>',j,s))for j in ('',' '))
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'immutable release source drift')
 G={}
 for k,s in PACK.items():
  p=proof/k;require(digest(p)==s,'reviewed source packet bytes differ: '+k)
  G[k]=list(map(json.loads,p.read_bytes().splitlines()))
 raw7=[x for f in ('v87-real-positive.jsonl','v87-real-contrary.jsonl','v87-real-hold.jsonl')for x in G[f] if x['lane']==lane]
 fine=[x for x in G['fine-exact-v87-nine-readings.jsonl']if x['lane']==lane]
 de=[x for x in G['v88-de-motor-second-locus-exact.jsonl']if x['lane']==lane]
 require(len(raw7)==len(fine)==9 and len(de)==6,'exact intended per-language count changed')
 real_inventory={x['line']:x for x in G['real-head-inventory.jsonl']}
 fine_inventory={(x['line'],x['slot']):x for x in G['headword-inventory-24375-24381.jsonl']}
 rank=n/'active-handoff-v87'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank_bytes=gzip.open(rank,'rb').readlines();rh=digest(rank)
 now={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,rank_bytes)}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 require(digest(typed)=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','target source coverage changed')
 phys={}
 tkeys={(x['model'],x['ref'],x['rank_ordinal']) for x in de}
 for b in gzip.open(typed,'rb'):
  x=json.loads(b); s=(x['model'],x['reference'],x['rank_ordinal'])
  if x['lane']==lane and s in tkeys:phys[s]=x['source_readings']
 az={x['base_scope']['line'] for x in fine+de}
 with zipfile.ZipFile(archive) as ar:
  L={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i in az}
 output={}; assets={}
 def put(x,l,m,ref,k,c):
  w,p=ref.split('\t',1);i=m,ref,k
  require(i not in output,'duplicate exact evidence slot')
  output[i]=dict(lane=lane,language=l,word=w,pos=p,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
 def src(directory,q,rmode=False):
  local=q['extract_name'] if rmode else Path(q['path']).name
  p=proof/directory/local
  require(p.name==local and digest(p)==(q['extract_sha256'] if rmode else q['sha256']),'original pinned source/extract mismatch')
  if (directory,local) not in assets:assets[directory,local]=text(p)
  markers=[q['locator']] if rmode else q.get('markers',[])
  marker_overrides={('ahd.html','from Late Latin reālis , from Latin rēs , thing'):'from Late Latin reālis, from Latin rēs, thing'}
  require(all(any(normalized(marker_overrides.get((local,t),t)) in rendering for rendering in assets[directory,local])for t in markers),'exact source marker unavailable: '+local+': '+str(markers))
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def pool(t,m):
   q,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
   return q,json.loads(q)['recorded_competitors']
  def ranked(x):
   m=x['model'];ref=x['ref'];j=x['rank_ordinal'];z=x['exact_recorded_source_locus'];b=rank_bytes[z['line']-1];rr=json.loads(b)
   require(z['file_sha256']==rh and z['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and rr==now[m,ref,j] and
        rr['lane']==lane and rr['pool_sha256']==x['exact_recorded_pool_sha256'],'current exact rank scope changed')
   p,L0=pool('stage643_model_rank',m)
   require(sha(p.encode())==rr['pool_sha256'] and L0[j]==['external',ref,rr['old_F_upper'],rr['current_F_upper']],'stored comparison changed')
   return rr
  def active(x):
   a=x['base_scope'];b=L[a['line']];k=json.loads(b)
   p,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.sense_id=? and t.model_id=?',(a['id'],x['model'])).fetchone()
   j=json.loads(p)
   require((k['id'],k['gloss'],j['gloss'])==(a['id'],a['gloss'],a['gloss']) and a['raw_sha256'] in {sha(b),sha(b.rstrip(b'\n'))},
       'exact live/archive base changed')
  for x in raw7:
   m=x['model'];ref=x['reference'];k=x['reading_key'];a=real_inventory[x['physical_line']];b=base64.b64decode(a['raw_base64'],validate=True);j=json.loads(b);s=j['senses'][x['slot']]
   require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'] and ref=='real\tnoun' and
        (a['edition'],a['raw_sha256'],sha(b),j['word'],j['pos'],s.get('id'),s.get('glosses'),j.get('etymology_text'))==
        (x['source_edition'],x['raw_sha256'],x['raw_sha256'],'real','noun',k,x['glosses'],x['literal_formation']),
        'exact real lexical scope changed')
   gg=x['exact_rank_witnesses'];require(len(gg)==2 and {g['rank_table'] for g in gg}==MIRRORS,'two exact comparison guards missing')
   for g in gg:
    t=g['rank_table'];pv,ps=pool(t,m);rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    require(g['database_sha256']==BASE[lane] and (sha(pv.encode()),sha(rp.encode()),ps[g['ordinal']])==
         (g['pool_sha256'],g['rank_sha256'],g['row']),'real rank guard changed')
   for q in x['sources']:src('real-source',q,True)
   c=x['classification']
   require(c in {'same_first_event_exact_independent_source_reading','differing_historical_branch_exact_reading_only','preserve_distinct_or_conflicting_reading_no_transfer'},'unknown classification')
   if c!='same_first_event_exact_independent_source_reading':c='hold_'+c
   put(x,'en',m,ref,k,c)
  for x in fine:
   rr=ranked(x); active(x);a=fine_inventory[x['line'],x['slot']]
   require(x['ref']=='fine\tnoun' and a['source_sense']==x['source_sense'] and a['source_line_sha256']==x['source_line_sha256'] and
     a['gloss']==x['gloss'] and a['source_etymology']==x['source_etymology'] and x['no_rank_admission_or_frequency_changes'] and
     not any(v['reading_key']==x['source_sense'] for v in rr['proof_links']),'fine exact forms or existing tenancy hold changed')
   for q in x['sources']:src('fine-source',q)
   put(x,'en',x['model'],x['ref'],x['source_sense'],'hold_'+x['classification'])
  for x in de:
   rr=ranked(x); active(x);s=x['physical_source_reading'];k=x['direct_reading_key']
   require(s in phys[x['model'],x['ref'],x['rank_ordinal']] and s['slot']['slot']==0 and not rr['proof_links'] and not rr['prior_occurrences'] and
        k==f"{s['source_edition']}:{s['physical_line']}:0",'German physical second-locus slot or existing rank debt differs')
   for q in x['source_pin']:src('motor-source',q)
   put(x,'de',x['model'],x['ref'],k,'documented_exact_original_motor_source_reading')
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==24,'wrong exact reviewed scope count')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
