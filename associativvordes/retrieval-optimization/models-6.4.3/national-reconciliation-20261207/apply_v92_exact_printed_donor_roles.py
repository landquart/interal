#!/usr/bin/env python3
"""Replay actual printed exact-sense donor evidence; semantic retrieval alone is not proof."""
import argparse,collections,gzip,hashlib,json,os,re,shutil,sqlite3,sys,tarfile,tempfile,unicodedata
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v92_exact_printed_donor_source_roles'
P='2a42454a1c1074e6de38f124144d6bd2bbf594ecbe586e4fc4acf8696bb4a1fc'
OLD='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
NATIVE='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
MAPPING={'altern\tadj':('alternus','et11:lexeme:1717'),'fundament\tnoun':('fundamentum','et11:lexeme:4600'),
         'regimen\tnoun':('regimen','et11:lexeme:12917')}
sha=lambda b:hashlib.sha256(b).hexdigest()
def plain(s):
 return ' '.join(unicodedata.normalize('NFC',s).casefold().split()).strip(' .,;:!?')
def latin(s):return ''.join(c for c in unicodedata.normalize('NFD',s)if unicodedata.category(c)!='Mn').casefold()
def run(n,proof,raw,gcide,pinned_code,prev,out,lane):
 sys.path.insert(0,str(pinned_code))
 from audit_english_gcide_historical_cues import ENT,ETY,POS,text
 from audit_english_gcide_exact_historical_roles import classify
 base=json.loads((n/'live-v91'/f'{lane}.repeat1.json').read_text())['output_sha256']
 require(not out.exists() and digest(prev)==base and digest(raw)==NATIVE and digest(gcide)==OLD and digest(proof)==P,'replay source input mismatched')
 rr=[x for x in map(json.loads,proof.read_bytes().splitlines())if x['lane']==lane]
 require(len(rr)==4 and {a['ref']for a in rr}==set(MAPPING),'wrong scope count')
 native={}
 coords={x['source_line']for x in rr}
 with gzip.open(raw,'rb')as f:
  for i,s in enumerate(f,1):
   if i in coords:
    b=s.rstrip(b'\r\n');native[i]=(sha(b),json.loads(b))
    if len(native)==len(coords):break
 require(len(native)==len(coords),'source positions not found')
 want=collections.defaultdict(dict)
 for x in rr:
  a=x['approved_original_archive'];want[a['member']][a['byte_offset']]=None
 with tarfile.open(gcide,'r|xz')as z:
  done=0
  for f in z:
   if f.name not in want:continue
   b=z.extractfile(f).read()
   for o in want[f.name]:
    e=ENT.match(b,o);require(e,'not original entry start')
    q=ENT.search(b,o+1);want[f.name][o]=b[o:q.start()if q else len(b)]
   done+=1
   if done==len(want):break
 p=n/'active-handoff-v91'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 ranks={(a['model'],a['ref'],a['rank_ordinal']):a for a in map(json.loads,gzip.open(p,'rb'))}
 D=re.compile(rb'<def>(.*?)</def>',re.S|re.I)
 output={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  for x in rr:
   m,r,k=x['model'],x['ref'],x['exact_lexical_reading'];w,pos=r.split('\t');pv,lexeme=MAPPING[r]
   require(m.endswith(':latin-pivot:'+pv),'classical formative target drift')
   d,j=native[x['source_line']];s=j['senses'][x['source_slot']]
   require((d,j['word'],j['pos'],s.get('id'),s.get('glosses'),j.get('etymology_text'))==(x['source_line_sha256'],w,pos,k,x['glosses'],x['literal_formation']) and not s.get('form_of') and not s.get('alt_of'),'current exact native sense drift')
   require(re.search(r'\blatin '+re.escape(pv)+r'\b',latin(j['etymology_text'])) is not None,'current head literal donor does not align')
   a=x['approved_original_archive'];b=want[a['member']][a['byte_offset']]
   eh=ENT.match(b);ph=POS.search(b);et=ETY.search(b);g=list(D.finditer(b))[a['definition_ordinal']]
   require(sha(b)==a['block_sha256'] and plain(text(eh[1]))==plain(w) and text(ph[1])==a['article_POS'] and sha(g[1])==a['definition_sha256'] and
           {plain(v)for v in s['glosses']}&{plain(text(g[1]))} and et and sha(et[1])==a['etymology_sha256'] and classify(text(et[1]),pv)=='explicit_Latin_source_for_exact_reading',
           'pinned printed definition or direction unavailable')
   qb=ranks[m,r,x['rank_ordinal']]
   require(qb['pool_sha256']==x['recorded_comparison']['pool_sha256'] and qb['kind']=='external' and not any(g['reading_key']==k for g in qb['proof_links']),'live exact comparator changed')
   p0,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,'stage643_model_rank')).fetchone()
   require(sha(p0.encode())==qb['pool_sha256'] and json.loads(p0)['recorded_competitors'][qb['rank_ordinal']]==['external',r,qb['old_F_upper'],qb['current_F_upper']],'current exact ranking changed')
   anchors=db.execute('select m.id,m.sense_id,m.payload from binding t join membership m on t.membership_id=m.id where m.lexeme_id=? and t.model_id=? order by m.id',(lexeme,m)).fetchall()
   require(anchors,'active same formative pair unavailable')
   aa=[]
   for mid,sid,pp in anchors:
    au=json.loads(pp);first=au.get('documented_first_component')
    if au.get('authority') in {'exact_confirmed_archive_scope','stage642_admitted_experimental'} and first:
      aa.append(dict(id=mid,sense=sid,first=first,archive_body_sha256=sha(pp.encode())))
   require(aa,'active allowed model anchor not found')
   require((m,r,k)not in output,'duplicate exact evidence')
   output[m,r,k]=dict(lane=lane,language='en',word=w,pos=pos,classification='documented_exact_original_printed_donor_role_only',
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x,active_documented_anchors=aa,
    copying_or_shared_lexicographic_source_is_possible=True)
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','raw','gcide','pinned-code','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.raw,a.gcide,a.pinned_code,a.prev,a.out,a.lane)))
