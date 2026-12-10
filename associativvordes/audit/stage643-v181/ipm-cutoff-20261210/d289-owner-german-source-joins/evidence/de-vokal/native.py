import gzip,sys,json,hashlib
ls={423693,430877,684466,88916,74032,74033}; a={}
with gzip.open(sys.argv[1],'rb') as f:
 for n,l in enumerate(f,1):
  if n in ls:
   d=json.loads(l);a[str(n)]=[hashlib.sha256(l.rstrip(b'\r\n')).hexdigest(),d.get('word'),d.get('pos'),d.get('etymology_texts'),d.get('etymology_text'),[x.get('glosses',[]) for x in d['senses']]] 
   if len(a)==len(ls):break
print(json.dumps(a,ensure_ascii=False,sort_keys=True,indent=2))
