"""Audit six pinned UDer 1.1 resources at the extra pilot seeds, not as automatic etymology. Output is a private review file."""
import csv,gzip,hashlib,json,pathlib,sys
D,casefile,lockfile,rawdir,out=map(pathlib.Path,sys.argv[1:]);G=json.loads(casefile.read_text());lock=json.loads(lockfile.read_text())
extra={'ru':'вотировать вотирование вотум мученик мартиролог арт','de':'votum votieren kunst artothek märtyrer märtyrertod','fr':'voter martyr art','es':'votar mártir arte','it':'votare martire arte'}
used={'de-DErivBase','ru-DerivBaseRU','ru-DeriNetRU','fr-Demonette','es-DeriNetES','it-DerIvaTario'};lnames={'de':'deu','ru':'rus','fr':'fra','es':'spa','it':'ita'}
seeds={l:set(s.split()) for l,s in extra.items()};mnet={}
for l in seeds:
 mnet[l]=set()
 with open(rawdir/(lnames[l]+'.derivational.v1.tsv')) as ff:
  for row in csv.reader(ff,delimiter='\t'):
   if len(row)>1:
    a,b=row[0].lower(),row[1].lower()
    if a in seeds[l] or b in seeds[l]:mnet[l].add(tuple(sorted((a,b))))
glemm={(r['lang'],*sorted((r['seed'],r['related']))) for r in G['prospects']}
report={}
for m in lock['artifacts']:
 name=m['resource'];l=m['language']
 if name not in used:continue
 fn=D/(name+'.tsv.gz');assert hashlib.file_digest(fn.open('rb'),'sha256').hexdigest()==m['sha256']
 node={}
 with gzip.open(fn,'rt') as f:
  for ln in f:
   if not ln.strip():continue
   v=ln.rstrip('\n').split('\t');node[v[0]]=v[2]
 edges=[];n=0
 with gzip.open(fn,'rb') as f:
  for line,b in enumerate(f,1):
   if not b.strip():continue
   v=b.decode().rstrip('\n').split('\t');par=v[6]
   if not par or par not in node:continue
   n+=1;a=node[par].lower();w=v[2].lower()
   if a not in seeds[l] and w not in seeds[l]:continue
   pair=tuple(sorted((a,w)));edges.append({'parent':node[par],'child':v[2],'parent_id':par,'child_id':v[0],'target_pos':v[3],'kind':v[7],'raw_row_sha256':hashlib.sha256(b.rstrip(b'\r\n')).hexdigest(),'row':line,'beyond_morphynet_and_glemm':pair not in mnet[l] and (l,*pair) not in glemm})
 report[name]={'lang':l,'sha':m['sha256'],'license':m['license'],'nodes':len(node),'parent_links':n,'hits':edges}
 print(name,len(node),n,len(edges),sum(r['beyond_morphynet_and_glemm'] for r in edges),flush=True)
out.write_text(json.dumps(report,ensure_ascii=False))
