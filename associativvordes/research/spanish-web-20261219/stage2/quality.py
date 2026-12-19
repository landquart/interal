from stream import *
import csv
counts=C();n=0;w=0
with open('language_review.tsv','w') as f:
 print('id\twords\tfineweb_score\tflag',file=f)
 for src in sources('full'):
  for r in read(src+'.clean.zst'):
   n+=1;w+=r['words']
   if r['cld'][0]=='un':
    flag='uncertain'
    if re.search(r'(?i)\b(?:descargar mp3|descarga gratis|apk gratis|códigos de música|compra ahora|mejores ofertas|envío gratis)\b',r['text']):flag='uncertain_promotional'
    print(r['id'],r['words'],r['language_score'],flag,sep='\t',file=f)
    counts[flag]+=1
print(n,w,counts)
