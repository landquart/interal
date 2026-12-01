#!/usr/bin/env python3
"""Documentary review of the fixed 164-article source sample; not an independent test.
Every relation is retained. Article spelling or a mention of an etymon never
establishes normative identity, correspondence, membership or a model.
"""
import collections,hashlib,json,sqlite3,sys
from pathlib import Path
PIN='e7c5cad0cc927d94e363a3e03d9fa31776c97f1043b1cc3c23d836320f864342'
# Review of original source texts, scoped to native article and link locator.
# Only these eight links are found not to document the proposed element.
# Other 61 document a morphological/historical relationship in the source,
# but their semantic function/meaning and correspondence still need proof.
CONTRAST={
 ('de',8032,'ru',54238,14):('cognate_mention','German auf listed as a cognate of English up; no derivation from German auf.'),
 ('de',8032,'ru',54239,14):('cognate_mention','German auf listed as a cognate of English up; no derivation from German auf.'),
 ('de',8032,'de',238641,13):('gloss_mention','German auf appears in a German gloss; French poigner is discussed via Latin pugnus, pugnare, pungere.'),
 ('de',8032,'ru',2134627,21):('cognate_mention','German auf appears in a list of cognates of the English up component of upholder.'),
 ('de',8032,'ru',197805,18):('cognate_mention','German auf is a cognate listed for the English up component of upgrade.'),
 ('de',8032,'ru',877676,65):('cognate_mention','German auf is a cognate mentioned in the history of the English up component.'),
 ('ru',97455,'de',93919,1):('homonym','Selected Old High German ano means without; the cited ano is the noun ancestor/grandfather.'),
 ('ru',97455,'de',12284,12):('homonym','Selected Old High German ano means without; the cited ano is the noun ancestor/grandfather.'),
}
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def run(db,out):
 if digest(db)!=PIN:raise ValueError('frame pin mismatch')
 con=sqlite3.connect(f'file:{db}?mode=ro',uri=True)
 if con.execute('pragma integrity_check').fetchall()!=[('ok',)] or con.execute('pragma foreign_key_check').fetchall():raise ValueError('database integrity')
 rows=[];counts=collections.Counter();used=set()
 q='''select e.edition,e.line,e.language,e.word,e.role,e.raw_sha256,c.edition,c.line,c.language,c.word,c.pos,c.raw_sha256,c.payload,l.channel,l.source_slot from link l join element e on (e.edition,e.line)=(l.seed_edition,l.seed_line) join candidate_article c on (c.edition,c.line)=(l.edition,l.line) order by e.edition,e.line,c.edition,c.line,l.channel,l.source_slot'''
 for se,sl,lang,form,role,sh,ed,line,cl,w,pos,h,raw,ch,slot in con.execute(q):
  x=json.loads(raw);assert hashlib.sha256(raw).hexdigest()==h and x['lang_code']==cl and x['word']==w
  key=(se,sl,ed,line,slot);link=None
  if ch=='same_language_exact_spelling':
   status='self_article' if (se,sl)==(ed,line) else 'same_spelling_unaligned'
   reason='No new derivation or identity established by spelling match.'
   assert slot==-1
  elif ch=='explicit_language_qualified_etymology_link':
   link=x['etymology_links'][slot]
   if key in CONTRAST:status,reason=CONTRAST[key];used.add(key)
   else:status='source_morphological_or_historical_claim';reason='Documented source claim of a morphological or historical relationship; specific reading/function and normative admissibility not established by this audit.'
  else:raise ValueError('unknown channel')
  counts[status]+=1
  rows.append({'scope':[se,sl,ed,line,ch,slot],'seed':{'language':lang,'form':form,'role':role,'raw_sha256':sh},'candidate':{'language':cl,'word':w,'pos':pos,'raw_sha256':h},'source_link':link,'source_etymology_texts':x.get('etymology_texts',[]),'source_glosses':[s.get('glosses',[]) for s in x.get('senses',[])],'status':status,'reason':reason,'normative_element_id':None,'canonical_sense_id':None,'membership':'not_assessed','model_id':None})
 assert used==set(CONTRAST)
 assert counts=={'self_article':45,'same_spelling_unaligned':39,'source_morphological_or_historical_claim':61,'cognate_mention':5,'gloss_mention':1,'homonym':2}
 assert len(rows)==len({tuple(r['scope']) for r in rows})==153
 con.close();payload={'schema':'stage61-typed-frame-documentary-link-audit/1','frame_sha256':PIN,'scope':'manual review of retrieved source links, not independent gold; all 153 original links retained','counts':dict(counts),'normative_memberships_confirmed':0,'scientific_acceptance':False,'rows':rows}
 out.write_text(canon(payload)+'\n');print(canon({'counts':dict(counts),'rows':len(rows),'sha256':digest(out),'bytes':out.stat().st_size}))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
