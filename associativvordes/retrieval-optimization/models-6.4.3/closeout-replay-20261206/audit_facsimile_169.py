from urllib.request import urlopen,Request
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json
Q={
'lemma':'[lemma="facsimile"]',
'lemma_adjective_tag':'[lemma="facsimile" & tag="ADJ"]',
'lemma_noun_tag':'[lemma="facsimile" & tag="NOUN"]',
'plural_adjective_tag':'[word="facsimili" & tag="ADJ"]',
'copula':'[lemma="essere|sembrare|diventare|risultare|apparire"][word="facsimile|facsimili"]',
'nominal_head':'[lemma="edizione|versione|copia|riproduzione|foglio|modello|documento"][word="facsimile|facsimili"]',
'degree_or_quantity':'[lemma="molto|troppo|assai|alquanto|abbastanza|decisamente|lievemente|più|meno|tanto|pochissimo|poco"][word="facsimile|facsimili"]',
'possible_adjective_apposition':'[word="monete"][word="facsimili"][word="di"]',
}
EXPECTED=[1527,600,927,12,2,20,1,1]
def run(pair):
 k,q=pair
 u='https://bellatrix.sslmit.unibo.it/bonito/public/run.cgi/view?'+urlencode({'corpname':'itwac_full','format':'json','q':'q'+q,'asyn':'0','pagesize':20,'kwicleftctx':'-12','kwicrightctx':'12','attrs':'word,lemma,tag'})
 for _ in range(2):
  try:
   with urlopen(Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=15) as f:d=f.read()
   x=json.loads(d)
   if x['finished']!=1 or x['request']['q']!='q'+q: raise ValueError('incomplete or changed CQL')
   rows=[[''.join(a.get('str','') for a in ln.get(f,[])) for f in ('Left','Kwic','Right')] for ln in x['Lines']]
   return {'key':k,'q':q,'url':u,'finished':x['finished'],'count':x['concsize'],'response_sha256':hashlib.sha256(d).hexdigest(),'kwic_count':len(rows),'text_capture_sha256':hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()}
  except Exception as e:last=e
 raise last
with ThreadPoolExecutor(5) as pool:r=list(pool.map(run,Q.items()))
print('counts',[i['count'] for i in r],flush=True)
assert [i['count'] for i in r]==EXPECTED
d={'checkpoint':'replay-169','corpus':'itwac_full','queries':r,'review':{'false_positive_adjective_examples':['il facsimile allegato','riprodurre in facsimile','secondo un facsimile'],'plural_tag_review':'Most plural ADJ-tags are actual nouns; bare copular predicates remain nominal-compatible. The apparent degree hit is the plural determiner molti, not a degree adverb. The noun+facsimile matches readily admit nominal apposition and most plural head nouns are followed by uninflected facsimile. The one reading monete facsimili di quelle is genuinely adjective-like, but compatible with nominal apposition and tagged as a different verbal lemma. No independently edited target adjective etymology; the corpus is not proof of the first formative. Do not assign a point or lower bound from automatic POS tags.','F':[0,7.76532579145749],'bounded_fac_it_existing_models':5,'open_fac_it_existing_models':14},'scope':['et11:membership:1357','et11:membership:10756'],'adjective_IPM_mutations':0}
f=Path(__file__).with_name('facsimile-169-original-pos-audit.json');f.write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(f,hashlib.file_digest(f.open('rb'),'sha256').hexdigest())
