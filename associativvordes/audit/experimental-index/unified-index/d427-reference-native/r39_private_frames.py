"""Private noun+verb audit frames. Only addresses and aggregate adjudications may be published. Same family scopes can reuse this scan."""
import io,json,hashlib,heapq,re,sys,collections,zipfile,zstandard
from pathlib import Path
from r22_final_emc_floor import clean_func,GENRES
H=Path(__file__).parent
KEYS={'en':{'vote':'vot(?:e|es|ed|ing)','sell':'sell(?:s|ing)?|sold','sale':'sales?','vend':'vend(?:s|ed|ing)?','hunt':'hunt(?:s|ed|ing)?','threaten':'threaten(?:s|ed|ing)?','use':'us(?:e|es|ed|ing)','history':'histor(?:y|ies)','flute':'flutes?','pore':'pores?','martyr':'martyrs?'},
'es':{'votar':'vot(?:ar|amos|a|an|as|o|ó|aba|aban|aron|arán|ará|ando|ado|en)','voto':'votos?','vender':'vend(?:er|o|e|es|en|emos|ía|ían|í|ió|ieron|erá|erán|iendo|ido)','venta':'ventas?','cazar':'caz(?:ar|o|a|as|an|aba|ó|aron|ando)','amenazar':'amenaz(?:ar|o|a|an|aba|ó|aron|ando)','mártir':'mártir(?:es)?','poro':'poros?','historia':'historias?','flauta':'flautas?','pelo':'pelos?','arte':'artes?','escuela':'escuelas?'},
'it':{'votare':'vot(?:are|o|i|a|ano|iamo|ava|avano|ò|arono|erà|eranno|ando|ato)','voto':'vot[oi]','vendere':'vend(?:ere|o|i|e|ono|iamo|eva|evano|ette|ettero|erà|eranno|endo|uto)','vendita':'vendit[ae]','cacciare':'cacci(?:are|o|a|ano|ava|ò|arono|ando)','minacciare':'minacci(?:are|o|a|ano|ava|ò|arono|ando)','martire':'martir[ei]','poro':'por[oi]','storia':'stori[ae]','flauto':'flaut[oi]','pelo':'pel[oi]','arte':'art[ei]','scuola':'scuol[ae]'}}
def hashj(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def frame(l,path=None):
 groups={k:re.compile(r"(?<![\w’'-])(?:"+exp+r")(?![\w’'-])",re.I) for k,exp in KEYS[l].items()};heaps=collections.defaultdict(list);counts=collections.defaultdict(collections.Counter)
 # A single combined regular expression may assign voto to a V or N pattern by ordering. Instead find it once and nominate it to both independent windows, with manual POS classification below.
 allhits=re.compile(r"(?<![\w’'-])(?:"+'|'.join(KEYS[l].values())+r")(?![\w’'-])",re.I)
 def take(k,scope,addr,txt):
  counts[k][scope]+=1;h=int(hashj(['R39-fixed64',l,k,*addr]),16);v=(-h,addr,txt);q=heaps[k]
  if len(q)<64:heapq.heappush(q,v)
  elif q[0][0]<-h:heapq.heapreplace(q,v)
 checksum='';N=0;losses={}
 if l=='it':
  fn=H/'Interal_Italian_News_Stage1.zip';z=zipfile.ZipFile(fn);fd=z.open('corpus.jsonl');hh=hashlib.sha256();N=54662045
 elif l=='en':
  fn=H/'Interal_EN_Mixed_1.0.jsonl.zst';checksum=hashlib.file_digest(fn.open('rb'),'sha256').hexdigest();assert checksum=='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a';fd=io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(fn.open('rb')));N=50335501;clean=clean_func();z=zipfile.ZipFile(H/'Interal_EN_Mixed_English_Frequencies.zip');bm=z.read('qa/stage2-clean-manifest.json');assert hashlib.sha256(bm).hexdigest()=='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4';losses=json.loads(bm)['primary_not_reselected_documents_by_genre']
 else:
  base=sys.stdin.buffer if path in (None,'-') else open(path,'rb');hh=hashlib.sha256()
  class Hasher(io.RawIOBase):
   def readable(self):return True
   def readinto(self,b):
    v=base.read(len(b));hh.update(v);b[:len(v)]=v;return len(v)
  fd=io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(io.BufferedReader(Hasher())));N=265920911
 for ln in fd:
  if l=='it':hh.update(ln)
  row=json.loads(ln);t=row['text'];scope=row['genre'] if l=='en' else 'source';sing={}
  if l=='en' and scope not in GENRES:continue
  for hit in allhits.finditer(t):
   surface=hit.group()
   for k,pattern in groups.items():
    if k not in sing and pattern.fullmatch(surface):sing[k]=hit
  if not sing:continue
  if l=='en':
   plain,patch,err=clean(row)
   if patch or err or plain!=t:continue
  for k,hit in sing.items():
   pos=hit.start();addr=[scope,str(row['id']),pos];txt=re.sub(r'\s+',' ',t[max(0,pos-85):pos]+'<'+hit.group()+'>'+t[hit.end():hit.end()+85]);take(k,scope,addr,txt)
 if l in ('es','it'):checksum=hh.hexdigest();assert checksum=={'es':'f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728','it':'7ac0d7839d0a9018f616cf8bc20bde16c0124d327f47a7b2c709152a9d08e06b'}[l]
 out={k:{'M':sum(s.values()),'loss':sum(min(n,losses.get(g,0)) for g,n in s.items()),'sample':[[ix,*addr,txt] for ix,(_,addr,txt) in enumerate(sorted(heaps[k],reverse=True))]} for k,s in counts.items()};(H/('r39-'+l+'.PRIVATE.json')).write_text(json.dumps({'N':N,'source':checksum,'hits':out},ensure_ascii=False));print(l,{k:v['M'] for k,v in out.items()},flush=True)
if __name__=='__main__':frame(*sys.argv[1:])
