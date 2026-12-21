"""Conservative morphology agreement table. No context-free correction."""
import collections,csv,io,json,re,subprocess,sys,unicodedata,zipfile
from pathlib import Path
root=Path(sys.argv[1])
clean=lambda s:unicodedata.normalize('NFC',s)
valid=lambda s:len(s)>=3 and s==s.lower() and all(c.isalpha() or unicodedata.category(c).startswith('M') for c in s)
categories={'adj':'ADJ','adv':'ADV','nc':'NOUN','v':'VERB','np':'PROPN','auxAvoir':'AUX','auxEtre':'AUX'}
mcat={'Adjectif qualificatif':'ADJ','Adverbe':'ADV','Nom commun':'NOUN','Nom propre':'PROPN','Verbe':'VERB'}
def unique_add(d,key,v):
 if key not in d:d[key]=v
 elif d[key]!=v:d[key]=False
L={}; stats=collections.Counter()
with (root/'lefff-3.5.json').open() as f:
 buf=[]
 for line in f:
  x=line.strip()
  if x=='{':buf=[line]
  elif buf:
   buf.append(line)
   if x not in ('},','}'):continue
   j=json.loads(''.join(buf).strip().rstrip(','));buf=[]
   a,b=map(clean,(j['form'],j['lemma'] or ''))
   if valid(a):
    p=categories.get(j['category'])
    ft=j.get('unimorph') or ''
    unique_add(L,a,(b,p) if valid(b) and p and 'PTCP' not in ft and not (j.get('msfeatures') or '').startswith('K') else False)
    stats['lefff_rows_valid_surface']+=1
M={}; categories_m=collections.Counter()
with zipfile.ZipFile(root/'morphalou-3.1.zip') as ar:
 n=next(n for n in ar.namelist() if n.endswith('Morphalou3.1_CSV.csv'))
 with ar.open(n) as fi:
  f=io.TextIOWrapper(fi,encoding='utf-8-sig',errors='strict',newline='')
  for l in f:
   if l.startswith('GRAPHIE;ID;'):break
  last=('',None)
  for z in csv.reader(f,delimiter=';',quoting=csv.QUOTE_NONE):
   if len(z)!=18:stats['morphalou_unparsed_rows']+=1;continue
   if z[0]:
    last=(clean(z[0]),mcat.get(z[2]));categories_m[z[2]]+=1
   b,p=last;a=clean(z[9]);mode=z[12].lower()
   if valid(a):
    unique_add(M,a,(b,p) if valid(b) and p and 'partic' not in mode and 'gerund' not in mode else False)
    stats['morphalou_rows_valid_surface']+=1
U={}
with (root/'unimorph-fra.tsv').open() as f:
 for l in f:
  row=l.rstrip('\n').split('\t')
  if len(row)!=3:continue
  b,a=map(clean,row[:2]); mode=row[2].split(';')
  if valid(a):unique_add(U,a,b if valid(b) and mode[0]=='V' and not any('PTCP' in x or 'GER' in x for x in mode) else False)
deny={'que','les','des','par','sur','son','ont','est','sont','peut','tout','tous','aux','été','entre','dont','plus','vers','même'}
out=root/'fr_lexical_exact_witness_r1.jsonl'
with out.open('w') as w:
 for a in sorted(L.keys() & M.keys()):
  v=L[a]
  if not v or v!=M[a] or a in deny:continue
  b,p=v
  if p not in ('ADJ','ADV','NOUN','VERB'):continue
  if p=='VERB' and U.get(a)!=b:continue
  if p!='VERB' and a in U:continue
  w.write(json.dumps([a,b,p],ensure_ascii=False)+'\n');stats['emit_'+p]+=1
subprocess.run(['zstd','-q','-9','-f','--rm',str(out)],check=True)
stats.update(lefff_surface=len(L),morphalou_surface=len(M),unimorph_surface=len(U));print(json.dumps(dict(stats=stats,morphalou_categories=categories_m),ensure_ascii=False,sort_keys=True))
