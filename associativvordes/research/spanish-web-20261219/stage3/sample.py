import orjson as j,zstandard as z,io,re,random,collections
rng=random.Random(310)
target='bajo vino cuenta como para trabajo sobre estado hecho solo poder cerca juego cambio paso prueba llama forma capital frente medio entre tarde parte casa era falta claro visto tiempo salir volver mejor ayuda seguro este uso tipo gente mayor lugar dato artículo página entrada precio enlace día red agua web libro leer pedir llegar ir tener venir haber saber hacer ver dar ser estar'.split()
q={};speed=[]
for i in [1,2]:
 with z.open(f'../Interal_ES_Clean_{i}.jsonl.zst','rb') as f:
  for line in io.BufferedReader(f):
   r=j.loads(line)
   if not r['pilot']:continue
   for x in r['text'].splitlines():
    if not 95<len(x)<250:continue
    if len(speed)<i*120 and rng.random()<.12:speed.append((r['id'],x));break
    for m in re.finditer(r'\b[a-záéíóúñ]+\b',x):
     w=m.group()
     if w in target and w not in q and m.start()>10 and m.end()<len(x)-10:
      q[w]=[r['id'],x,m.start(),w];break
    else:continue
    break
   if len(speed)>=i*120 and len(q)==len(target):break
for name,data in [('domain',list(q.values())),('timing',speed)]:
 with open(name+'.jsonl','wb') as f:
  for row in data:f.write(j.dumps(row)+b'\n')
