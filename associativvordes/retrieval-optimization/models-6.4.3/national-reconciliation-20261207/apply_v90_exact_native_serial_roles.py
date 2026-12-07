#!/usr/bin/env python3
"""Replay source-scoped exact native serial routes and independent English readings."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_v89_exact_process_labor_transport_roles import normalized,text
from derive_v89_native_structured_serial_evidence import templates,meaningful,words,ROLES
from national_model_frequency_handoff import TABLES
T='stage643_v90_exact_english_serial_or_independent_roles'
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
ST={'less':12,'cond':17}
PACK={
 'v87-next-a-positive.jsonl':'28c051cad68ae981d60b226d2ba1c97390dbfb9557ba6951ac195fbbbab1a7ac',
 'v87-next-a-hold.jsonl':'09cfd2e2974fc52f1cc7ba9f622b0af8ce389e5a6f355547d1049ce15416b23c',
 'exact-unambiguous-base-inheritance-evidence.jsonl':'b57559498db8ecb49e0d30dd38e16f23760e09ea3a05ffc7798a668f8eca0d31'}
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
V87={'less':'e94776602babce853f68205760a4a117cd1949136eda5a7b6293899461d0889c',
      'cond':'20d4378d0c9671f2e33e25fb3d4cd0570646aca9a7e153c23446fea6d13cc403'}
def run(n,proof,raw,prev,out,lane):
 base=json.loads((n/'live-v89'/f'{lane}.repeat1.json').read_text())['output_sha256']
 require(not out.exists() and digest(prev)==base and digest(raw)==ED,'immutable replay input changed')
 rows={}
 for f,d in PACK.items():
  p=proof/f;require(digest(p)==d,'proof changed: '+f)
  rows[f]=[x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]
 extra=[x for f in ('v87-next-a-positive.jsonl','v87-next-a-hold.jsonl')for x in rows[f]]
 serial=rows['exact-unambiguous-base-inheritance-evidence.jsonl']
 require(len(extra)==7 and len(extra)+len(serial)==ST[lane],'exact packet size drift')
 lines={x['physical_line'] for x in extra}|{x['source_line'] for x in serial}|{x['existing_active_older_model_anchor']['physical_native_line'] for x in serial}
 source={}
 with gzip.open(raw,'rb') as f:
  for i,s in enumerate(f,1):
   if i in lines:
    b=s.rstrip(b'\r\n');source[i]=sha(b),json.loads(b)
    if len(source)==len(lines):break
 require(len(source)==len(lines),'original frozen source loci missing')
 p=n/'active-handoff-v89'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,gzip.open(p,'rb'))}
 output={};cached_assets={}
 def put(x,m,r,k,c):
  w,p=r.split('\t');z=m,r,k
  require(z not in output,'duplicate candidate reading')
  output[z]=dict(lane=lane,language='en',word=w,pos=p,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def pool(t,m):return db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
  def scope(line,source_hash,ref,slot,read,gloss,et):
   d,j=source[line]
   require((d,j['word']+'\t'+j['pos'],j.get('etymology_text'))==(source_hash,ref,et),'frozen historical word scope changed')
   s=j['senses'][slot];require((s['id'],s['glosses'])==(read,gloss),'frozen lexical reading changed')
   return j,s
  for x in extra:
   m,r,k=x['model'],x['reference'],x['reading_key']
   require(x['source_edition']==ED and x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'non-scope-only payload')
   scope(x['physical_line'],x['raw_sha256'],r,x['slot'],k,x['glosses'],x['literal_formation'])
   a=rank[m,r,x['rank_ordinal']]
   require(not any(p['reading_key']==k for p in a['proof_links']),'exact reading already reviewed')
   gg=x['exact_rank_witnesses'];require(len(gg)==2 and {g['rank_table']for g in gg}==MIRRORS,'two immutable rank witnesses required')
   for g in gg:
    t=g['rank_table'];pv=pool(t,m);rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    require(g['database_sha256']==V87[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][g['ordinal']])==
           (g['pool_sha256'],g['rank_sha256'],g['row']),'immutable previous rank evidence lost')
   for q in x['sources']:
    p=n/'en-next-a'/'source'/q['extract_name']
    require(digest(p)==q['extract_sha256'],'original source receipt changed')
    if p not in cached_assets:cached_assets[p]=text(p)
    loc=q['locator']
    require(any(normalized(loc) in s for s in cached_assets[p]),'source locator not present: '+str(p))
   c=x['classification'];require(c in {'same_first_event_exact_independent_source_reading','preserve_distinct_reading_no_transfer'},'unknown reading classification')
   put(x,m,r,k,c if c.startswith('same')else 'hold_'+c)
  for x in serial:
   m,r,k=x['model'],x['reference'],x['source_sense']
   require(x['source_scope_only'] and not any(x[t]for t in ('rank_changed','membership_admitted','frequency_changed')),'non-scope serial payload')
   require(x['source_edition']==ED,'unexpected derivative source edition')
   j,s=scope(x['source_line'],x['source_sha256'],r,x['source_slot'],k,x['source_glosses'],x['literal_formation'])
   st,sf,t=templates(j)
   require(t==x['source_structured_later_suffix_template'] and meaningful(s,st,sf) and j['word']==st+sf[1:] and not s.get('form_of') and not s.get('alt_of'),'serial relation no longer valid')
   b=x['existing_active_older_model_anchor']
   hs,j0=source[b['physical_native_line']];s0,=j0['senses']
   require((hs,j0['word'],j0['pos'],s0['id'],s0['glosses'])==(b['physical_native_source_sha256'],b['word'],b['pos'],b['native_source_sense'],b['native_source_glosses']) and not s0.get('form_of') and not s0.get('alt_of') and
     st==b['word'] and ROLES[sf]==(b['pos'],j['pos']),'exact independent archived base no longer valid')
   mp,si,w=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(b['id'],m)).fetchone()
   p0=json.loads(mp)
   require((si,w,sha(mp.encode()),p0['gloss'],p0['documented_first_component'])==(b['sense'],st,b['archive_body_sha256'],b['archived_gloss'],b['first']) and
    words(p0['gloss']) in {words(g) for g in s0['glosses']} and p0['authority'] in {'exact_confirmed_archive_scope','stage642_admitted_experimental'},'archived first formative or lexical sense drift')
   e=x['exact_rank_row'];a=rank[m,r,e['rank_ordinal']]
   require(all(a[j]==e[j] for j in ('lane','model','ref','kind','rank_ordinal','pool_sha256','current_F_upper')) and
     not any(v['reading_key']==k for v in a['proof_links']),'exact rank position drift')
   pv=pool('stage643_model_rank',m)
   require(sha(pv.encode())==a['pool_sha256'] and json.loads(pv)['recorded_competitors'][a['rank_ordinal']]==['external',r,a['old_F_upper'],a['current_F_upper']],'primary recorded serial comparator drift')
   put(x,m,r,k,'documented_exact_original_serial_first_formative')
  live=set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}
  for t in live:
   cc=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cc)==4 and all(s.isidentifier()for s in cc),'unknown prior proof schema')
   for z in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cc[:3]),z).fetchone(),'scope reprocessed')
 require(len(output)==ST[lane],'wrong resulting lane proof count')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit();require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','raw','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.raw,a.prev,a.out,a.lane)))
