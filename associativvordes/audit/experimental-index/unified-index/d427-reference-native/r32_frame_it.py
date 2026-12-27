"""Private Italian News exact cleaned corpus, pinned by independent Stage8, one nominal surface candidate per document for each lemma. Raw news text never published."""
import zipfile,pathlib,hashlib,collections,json,re
H=pathlib.Path(__file__).parent
W={'scuola':'scuol[ae]','arte':'art[ei]','martire':'martir[ei]','artista':'artist[aei]','flauto':'flaut[oi]','capitano':'capitan[oi]','sillaba':'sillab[ae]','martirio':'martir(?:io|i)','voto':'vot[oi]'}
R=re.compile(r'(?<![\w-])(?:'+'|'.join(f'(?P<{k}>{v})' for k,v in W.items())+r')(?![\w-])',re.I)
def go():
 z=zipfile.ZipFile(H/'Interal_Italian_News_Stage1.zip');v=zipfile.ZipFile(H/'Interal_IT_Stage8_Italian_News_Experimental.zip');expected='7ac0d7839d0a9018f616cf8bc20bde16c0124d327f47a7b2c709152a9d08e06b';assert expected+'  corpus.jsonl' in v.read('metadata/stage01_derivatives.sha256').decode();den=v.read('italian_news.denominators.tsv');assert b'total\t54638899\t23146\t54662045' in den
 hits=collections.defaultdict(list);hh=hashlib.sha256();n=0;frags=[s.encode() for s in ('scuol','art','martir','flaut','capitan','sillab','vot')]
 with z.open('corpus.jsonl') as f:
  for ln in f:
   hh.update(ln);n+=1
   if not any(w in ln.lower() for w in frags):continue
   row=json.loads(ln);id=row['id'];t=row['text'];seen=set()
   for g in R.finditer(t):
    k=g.lastgroup
    if k in seen:continue
    seen.add(k);pos=g.start();addr=[id,pos];h=hashlib.sha256(json.dumps(['R32:INC:fixed64',k,*addr],ensure_ascii=False,separators=(',',':')).encode()).hexdigest();hits[k].append([h,addr,re.sub(r'\s+',' ',t[max(0,pos-60):pos]+'<'+g.group()+'>'+t[g.end():g.end()+80])])
 assert hh.hexdigest()==expected
 for k,vs in hits.items():vs.sort()
 (H/'r32-it-frame.PRIVATE.json').write_text(json.dumps({'N':54662045,'documents':n,'sha256':expected,'original_current_receipt':hashlib.sha256(den).hexdigest(),'hits':hits},ensure_ascii=False));print('INC',n,{k:len(v) for k,v in hits.items()})
if __name__=='__main__':go()
