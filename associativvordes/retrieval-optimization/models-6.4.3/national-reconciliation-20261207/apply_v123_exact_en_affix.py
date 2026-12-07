#!/usr/bin/env python3
"""Replay reviewed English chained suffix evidence without altering lexemes or rank."""
import argparse,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zlib
from html.parser import HTMLParser
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v123_exact_en_affix'
BASE={'less':'03a7da8fea5e60628c2e71ad8c91f5be2f3a7eaa21e3c4b833981539020e80a1','cond':'6365448086134220153d65b79bb2cd60fa77d0f725f41889818322804a7cde2c'}
P='a265d8a999c00354590e8ed15927a41cf8708b304ba3f8195ab36525cd51f698'
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
G='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def sha(b): return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def norm(s): return ' '.join(s.casefold().split())
class Text(HTMLParser):
 def __init__(self): super().__init__(convert_charrefs=True); self.parts=[]
 def handle_data(self,d): self.parts.append(d)
def check_reference(db,q):
 m=q['model']; r=q['reference']; o=q['rank_ordinal']
 require({a['rank_table']for a in q['exact_rank_witnesses']}==MIRRORS and len(q['exact_rank_witnesses'])==2,'exact old dual rank IDs')
 for a in q['exact_rank_witnesses']:
  t=a['rank_table']; (p,),=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)); (b,),=db.execute('select payload from '+t+' where model=?',(m,))
  v=json.loads(p)
  require(a['database_sha256']==BASE[q['lane']] and (sha(p),sha(b),o,v['recorded_competitors'][o],v['status'],v['representative_F_lower'])==
      (a['pool_sha256'],a['rank_sha256'],a['ordinal'],a['row'],a['status'],a['representative_F_lower']) and a['row'][:2]==['external',r],'rank witness differs')
 for mid,s,w,ph in q['active_base_memberships']:
  (v,si,h),=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m))
  require((sha(v),si,h)==(ph,s,w),'independent active lexical anchor moved')
def build(root,proof,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(proof)==P,'invalid input baseline')
 cohort=root/'en-v123-affix-review/source'; package=root/'v91-bulk-exact/gcide-0.54.tar.xz'
 original=root/'v107-original-cache/en-original-lexical-cache.sqlite'
 require(digest(package)==G and digest(original)=='bc3e7c565e210795ccb7c95da894dc71bf4de352c5e263f178f233157ef8aec5','source edition changed')
 rows={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)as db,sqlite3.connect(original.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)as raw,tarfile.open(package,'r:xz')as tar:
  for q in map(json.loads,proof.read_text().splitlines()):
   if q['lane']!=lane:continue
   require(q['snapshot']==122 and q['scope_only'] and q['no_rank_frequency_membership_or_whole_head_change'],'expanded approval')
   check_reference(db,q)
   w,p=q['reference'].split('\t');k=(q['model'],q['reference'],q['reading_key'])
   (h,b),=raw.execute('select sha256,body_z from raw where line=? and word=? and pos=?',(q['physical_line'],w,p))
   b=zlib.decompress(b);d=json.loads(b);s=d['senses'][q['slot']]
   require(q['source_edition']==ED and h==sha(b)==q['raw_sha256'] and
       (s['id'],s['glosses'],d.get('etymology_text'))==(k[2],q['glosses'],q['literal_formation']) and not s.get('form_of') and not s.get('alt_of'),'nonexact source reading')
   for a in q['sources']:
    xp=cohort/a['extract_name'];x=xp.read_bytes();require(sha(x)==a['extract_sha256'],'original publisher evidence moved')
    if a['acquisition']=='publisher_text_excerpt_not_original_bytes':
     require(a['original_sha256'] is None and xp.name.endswith('.capture.txt'),'capture mislabeled')
     # The short locator must be independently present in the retained printed scan extraction.
     pg=cohort/'intact.pdf'
     require(w=='intactness' and digest(pg)=='e5ee634e1b6bc48686378f224f49f37914a6d488a9fa374c76971cf8f78a868d','original Century scan moved')
     pt=subprocess.check_output(['pdftotext','-layout','-f','152','-l','152',str(pg),'-'])
     require(sha(pt)=='d004144297e81774ae7667d470e132e1905603310e805acfd4a71ebb5dd70893' and
        'intactness (in-takt' in norm(pt.decode()) and 'intact or unimpaired; completeness.' in norm(pt.decode()),'printed source locus missing')
    else:
     require(a['original_sha256']==sha(x),'original publisher digest moved')
     z=Text();z.feed(x.decode('utf-8'));text=norm(' '.join(z.parts))
     require(norm(a['locator']) in text or norm(a['locator']) in norm(''.join(z.parts)),'exact contextual marker moved')
   for a in q['shared_historical_branch_sources']:
    src=tar.extractfile(a['member']).read();x=(cohort/a['extract_name']).read_bytes();o=a['byte_offset']
    require(a['library_archive_sha256']==G and sha(src)==a['member_sha256'] and sha(x)==a['extract_sha256'] and x==src[o:o+len(x)],'printed GCIDE source locus changed')
    et=re.findall(rb'<ety>(.*?)</ety>',x,re.S|re.I)
    require(any(sha(z)==a['etymology_sha256'] and norm(a['etymology_locator']) in norm(z.decode('latin1')) for z in et),'first-formative chain locus changed')
   for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
    cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
    require(len(cols)==4 and all(s.isidentifier()for s in cols),'prior evidence schema drift')
    require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope already entered')
   require(k not in rows,'duplicate proof ID')
   rows[k]=dict(lane=lane,language='en',word=w,pos=p,classification=q['classification'],rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=q)
 require(len(rows)=={'less':2,'cond':4}[lane],'wrong lane count')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(vv))for k,vv in sorted(rows.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(rows),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(build(a.root,a.proof,a.prev,a.out,a.lane)))
