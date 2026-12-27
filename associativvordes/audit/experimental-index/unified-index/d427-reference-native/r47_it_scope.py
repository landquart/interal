"""Private source-side deterministic all-token scope frames for selected Italian candidates; does not release corpus text."""
from pathlib import Path
import collections,hashlib,heapq,re,zipfile,json,sys
H=Path(__file__).parent
forms={'polmone': 'polmon[ei]', 'pulmone': 'pulmon[ei]', 'posta': 'post[ae]', 'fegato': 'fegat[oi]', 'cuore': 'cuor[ei]', 'orecchio': 'orecchi[aeoi]|orecchie', 're': 're', 'regina': 'regin[ae]', 'dito': 'dit[ao]|diti', 'gatto': 'gatt[oi]', 'cane': 'can[ei]', 'bocca': 'bocc(?:a|he)', 'lingua': 'lingu[ae]', 'latte': 'latt[ei]', 'pelle': 'pell[ei]', 'acqua': 'acqu[ae]', 'albero': 'alber[oi]', 'uovo': 'uov[oa]', 'uccello': 'uccell[oi]', 'pesce': 'pesc[ei]', 'fuoco': 'fuoc(?:o|hi)', 'stella': 'stell[ae]', 'sete': 'sete', 'sudore': 'sudor[ei]', 'carne': 'carn[ei]', 'fame': 'fame', 'bosco': 'bosc(?:o|hi)', 'monte': 'mont[ei]', 'notte': 'nott[ei]', 'giorno': 'giorn[oi]', 'uso': 'us[oi]', 'arte': 'art[ei]', 'libro': 'libr[oi]', 'libra': 'libr[ae]', 'professore': 'professor[ei]'}
pats={k:re.compile(v+'$',re.I) for k,v in forms.items()};big=re.compile(r'(?<![\w-])(?:'+'|'.join(forms.values())+r')(?![\w-])',re.I)
def main():
 h=hashlib.sha256();cnt=collections.Counter();qs=collections.defaultdict(list);z=zipfile.ZipFile(H/'Interal_Italian_News_Stage1.zip');dedup=set()
 for line in z.open('corpus.jsonl'):
  h.update(line);r=json.loads(line);doc=r['id'];assert doc not in dedup;dedup.add(doc);t=r['text']
  for m in big.finditer(t):
   w=m.group()
   for k,pat in pats.items():
    if not pat.fullmatch(w):continue
    ix=m.start();addr=[doc,ix];rank=int.from_bytes(hashlib.sha256(json.dumps(['R47-IT-full-token-v1',k,*addr],ensure_ascii=False,separators=(',',':')).encode()).digest(),'big')
    cnt[k]+=1;q=qs[k]
    if len(q)==96 and q[0][0]>=-rank:continue
    v=(-rank,addr,t[max(0,ix-96):ix]+'<'+w+'>'+t[m.end():m.end()+96])
    if len(q)<96:heapq.heappush(q,v)
    else:heapq.heapreplace(q,v)
 assert h.hexdigest()=='7ac0d7839d0a9018f616cf8bc20bde16c0124d327f47a7b2c709152a9d08e06b'
 out={'source':h.hexdigest(),'N':54662045,'scope':'token frame in raw source (not a lemma frequency), exclude homographs manually','hits':{k:{'M':cnt[k],'sample':[[j,*v[1],v[2]] for j,v in enumerate(sorted(q,reverse=True))]} for k,q in qs.items()}}
 (H/'r47-it.PRIVATE.json').write_text(json.dumps(out,ensure_ascii=False));print(cnt,flush=True)
if __name__=='__main__':main()
