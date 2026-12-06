from pathlib import Path
import collections,sys,json,unicodedata,re,html,gzip,hashlib
from automatic_frequency import canon,digest,dbread
O=Path(__file__).parent
R=Path(sys.argv[1]);c=dbread(R/'index.sqlite')
POOL=json.loads((O/'shortlist.json').read_text())
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
PIN='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd'
def deaccent(x):return ''.join(ch for ch in unicodedata.normalize('NFD',x.casefold()) if not unicodedata.combining(ch))
def title(s):return re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S).group(1).strip()
sources={}
decisions={}
out=[]
for i,q in POOL.items():
 w=q['word']
 if not any(m['could_admitted'] for m in q['models']):continue
 if w not in sys.argv[2:]:continue
 x,y=(O/(k+'-'+w+'.html') for k in ('tre','dm')); t,d=x.read_text(),y.read_text(); th,dh=title(t),title(d)
 assert deaccent(th)==w and deaccent(dh)==w and '<sup>' not in dh
 gram=re.search(r'id="lemma_qualifica".*?<span[^>]*>(.*?)</span>',d,re.S).group(1).strip()
 assert gram in ('s.m.','s.f.','agg.','v.tr.','v.intr.','v.tr. e intr.','v.intr. e tr.','v.tr., v.intr.','v.intr., v.tr.','v.intr. (essere o avere)')
 # Publisher head lines, not usage examples, preserve audit snippets.
 tr=re.sub(r'<style.*?</style>','',t,flags=re.S)
 cand=[]
 for z in re.findall(r'<p[^>]*>(.*?)</p>',tr,re.S):
  s=html.unescape(re.sub('<[^>]*>','',z)).strip()
  if re.match(r'^(?:\([^()]{2,100}\)\s+)?(?:'+re.escape(th)+r'|[sv]\.|agg\.)\s',s,re.I) and re.search(r'(?:s\. [mf]\.|agg\.|v\. (?:tr|intr)\.)',s[:240]):cand.append(s[:240])
 if not cand:
  raise ValueError('head proof line missing '+w)
 l=[(a,b,f) for a,b,f in c.execute('select m.id,m.sense_id,m.family from binding z join membership m on m.id=z.membership_id where m.lexeme_id=? order by m.id',(i,))]
 assert l
 sources[w]={'treccani':dict(url='https://www.treccani.it/vocabolario/'+w+'/',sha256=digest(x),header=th,lead=cand[0]),'de_mauro':dict(url='https://dizionario.internazionale.it/parola/'+w,sha256=digest(y),header=dh,pos=gram)}
 out.append(dict(lexeme=i,language='it',word=w,source=S,raw_sha256=PIN,source_sha256='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1',IPM=[float(q['IPM'])]*2,raw_lines=q['raw'],morph_loci=q['morph'],scope='verified_lexeme_not_sense',sense_IPM_certified=False,token_POS_certified=False,publisher_lexical_head=sources[w],archived_bindings=[dict(scope=a,sense_locator=b,family=f) for a,b,f in l],evidence_id='stage643-itwac-exclusive-lexical:'+i))
raw=b''.join((canon(r)+'\n').encode() for r in sorted(out,key=lambda a:a['lexeme']))
(O/'stage643-itwac-exact.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
print(len(out),digest(O/'stage643-itwac-exact.jsonl.gz'))
