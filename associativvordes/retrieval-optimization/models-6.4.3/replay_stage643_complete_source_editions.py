"""Replay each complete publisher raw Wiktextract edition once.
This is source recovery, never a membership/model decision.
Raw compressed edition pins and line byte hashes remain independent of old source pins.
"""
import base64,gzip,hashlib,json,sys,tempfile,time,urllib.request,urllib.parse,unicodedata as U
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter,defaultdict
import orjson
HERE=Path(__file__).parent
TARGET_PIN='1531f8c4eb38666249242577f1ade082cdcc559e9eda27c96c50980bede21fdc'
ORIGINAL={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'}
def sha(b):return hashlib.sha256(b).hexdigest()
def nfc(s):return U.normalize('NFC',s)
def latin(s):return ''.join(c for c in U.normalize('NFD',s.casefold()) if U.category(c)!='Mn').replace('v','u').replace('j','i')
class Links(HTMLParser):
 def __init__(self):super().__init__();self.urls=[]
 def handle_starttag(self,t,attrs):
  if t=='a':
   h=dict(attrs).get('href','')
   if h.endswith('/raw-wiktextract-data.jsonl.gz') or h=='raw-wiktextract-data.jsonl.gz':self.urls.append(h)
def request(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Interal lexicographic research; edition replay'}),timeout=120)
def run(edition,out):
 out.mkdir(parents=True,exist_ok=True)
 raw=gzip.decompress(base64.b64decode((HERE/'stage643-complete-source-target-heads.json.gz.b64.txt').read_text()));assert sha(raw)==TARGET_PIN
 targets=json.loads(raw);heads=defaultdict(set);lat=set();languages=set()
 for l,h in targets['heads']:
  if l.startswith('la'):lat.add(latin(h));languages.add('la')
  else:heads[l].add(nfc(h));languages.add(l)
 terms={nfc(s) for s in targets['chain_terms']};terms_latin={latin(s) for s in terms}
 counts=Counter();head_hits=set();receipt={'edition':edition,'target_pin':TARGET_PIN,'expected_original_sha256':ORIGINAL[edition],'source_role':'supplemental_source_until_exact_pin_and_sense_verified','license':'CC-BY-SA / GFDL; Wiktionary extraction by Wiktextract','production_changed':False,'model_assignments':0}
 start=time.monotonic();page='https://kaikki.org/'+('dictionary' if edition=='en' else edition+'wiktionary')+'/rawdata.html'
 try:
  with request(page) as f:html=f.read();receipt['publisher_metadata_url']=f.geturl()
  (out/'publisher-metadata.html').write_bytes(html);receipt['publisher_metadata_sha256']=sha(html);parser=Links();parser.feed(html.decode('utf-8'));links=list(dict.fromkeys(parser.urls));assert len(links)==1,links
  url=urllib.parse.urljoin(page,links[0]);receipt['source_url']=url
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'source.gz';h=hashlib.sha256();n=0
   with request(url) as f,path.open('wb') as o:
    receipt.update(resolved_url=f.geturl(),etag=f.headers.get('ETag'),last_modified=f.headers.get('Last-Modified'),content_length=f.headers.get('Content-Length'))
    while b:=f.read(1024*1024):h.update(b);n+=len(b);o.write(b)
   if receipt['content_length']:assert int(receipt['content_length'])==n
   pin=h.hexdigest();receipt.update(source_sha256=pin,source_bytes=n,original_pin_match=pin==ORIGINAL[edition])
   result_hash=hashlib.sha256();linehash=hashlib.sha256()
   with gzip.open(path,'rb') as f,(out/'records.jsonl.gz').open('wb') as g:
    with gzip.GzipFile(fileobj=g,mode='wb',mtime=0,filename='') as o:
     for line,b in enumerate(f,1):
      linehash.update(b);a=orjson.loads(b);counts['lines']+=1;l=a.get('lang_code');word=a.get('word')
      if l not in languages or not isinstance(word,str):continue
      w=nfc(word);exact=w in heads.get(l,());historical=l=='la' and latin(w) in lat
      chain=w in terms or (l=='la' and latin(w) in terms_latin)
      if not(exact or historical or chain):continue
      counts['records']+=1;counts['exact_target']+=exact;counts['normalized_historical']+=historical;counts['chain_candidate']+=chain
      head_hits.add((l,w))
      r={'edition':edition,'source_sha256':pin,'line':line,'raw_sha256':sha(b),'language':l,'word':word,'exact_target_head':exact,'historical_latin_normalization_retrieval_only':historical,'archive_chain_token_retrieval_only':chain,'raw_base64':base64.b64encode(b).decode()}
      rb=orjson.dumps(r,option=orjson.OPT_SORT_KEYS)+b'\n';result_hash.update(rb);o.write(rb)
   receipt.update(status='complete_edition_scan',counts=dict(counts),unique_language_heads=len(head_hits),uncompressed_source_sha256=linehash.hexdigest(),record_output_sha256=result_hash.hexdigest())
 except Exception as e:receipt.update(status='unavailable_or_incomplete',error=str(e),counts=dict(counts))
 receipt['seconds']=round(time.monotonic()-start,3);(out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n');print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]))
