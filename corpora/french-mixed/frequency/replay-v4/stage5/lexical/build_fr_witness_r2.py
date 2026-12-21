"""Experimental, additive only: Lexique383 + Grammalecte 7.7 exact open class agreement."""
import collections,csv,io,json,re,subprocess,sys,unicodedata as ud,zipfile
from pathlib import Path
root=Path(sys.argv[1]); prev=root.parent
def norm(x):return ud.normalize('NFC',x)
def valid(x):return len(x)>=3 and x==x.lower() and all(c.isalpha() or ud.category(c).startswith('M') for c in x)
def ins(m,s,p):
 if s not in m:m[s]=p
 elif m[s]!=p:m[s]=None
def lineplus(source, marker):
 for l in source:
  if l.startswith(marker):return l
 raise ValueError(marker)
W={};G={};T=collections.Counter()
with (root/'lexique383.tsv').open(encoding='utf-8-sig',newline='') as f:
 for a in csv.DictReader(f,delimiter='\t'):
  s=norm(a['ortho']); lemma=norm(a['lemme'])
  if not valid(s):continue
  p={'NOM':'NOUN','ADV':'ADV','ADJ':'ADJ','VER':'VERB'}.get(a['cgram'])
  ambiguous=('par:' in a['infover'] or 'ppas' in a['infover'] or 'part' in a['infover'])
  ins(W,s,(lemma,p) if p and not ambiguous and valid(lemma) else None)
with zipfile.ZipFile(root/'grammalecte-lexique-v7.7.zip') as ar:
 n=next(n for n in ar.namelist() if n.startswith('lexique-'))
 with ar.open(n) as z:
  q=io.TextIOWrapper(z,encoding='utf-8-sig',newline='')
  lineplus(q,'id\tfid\tFlexion')
  for l in q:
   fs=l.rstrip('\r\n').split('\t')
   if len(fs)!=20:continue
   s=norm(fs[2]); lemma=norm(fs[3]); tags=set(fs[4].split())
   if not s:continue
   high=s.lower()
   if not valid(high):continue
   o=tags & {'nom','adv','adj'}
   vv=any(re.match(r'v[0-9]',k) for k in tags)
   p= {'nom':'NOUN','adv':'ADV','adj':'ADJ'}.get(next(iter(o))) if len(o)==1 and not vv else 'VERB' if vv and not o else None
   unsure=s!=high or bool(tags & {'mg','titr','ppas','ppre','proper','patr','prn','npr','loc','hybr'})
   ins(G,high,(lemma,p) if p and not unsure and valid(lemma) else None)
adds={a:W[a] for a in W.keys() & G.keys() if W[a] and W[a]==G[a]}; T['new_source_agreement']=len(adds)
for a,*_ in map(json.loads,subprocess.check_output(['zstd','-dc',str(prev/'fr_lexical_exact_witness_r1.jsonl.zst')],text=True).splitlines()):
 adds.pop(a,None)
T['not_in_r1']=len(adds)
def conflict(s,lemma,p):
 if s in adds and adds[s]!=(lemma,p):T['competing_form_rows']+=1; adds.pop(s)
with (prev/'lefff-3.5.json').open() as f:
 buf=[]
 for line in f:
  x=line.strip()
  if x=='{':buf=[line]
  elif buf:
   buf.append(line)
   if x not in ('},','}'):continue
   j=json.loads(''.join(buf).strip().rstrip(','));buf=[]
   a=norm(j['form']).lower()
   if a not in adds:continue
   b=norm(j['lemma'] or '')
   p={'adj':'ADJ','adv':'ADV','nc':'NOUN','v':'VERB'}.get(j['category'])
   v=(j.get('unimorph') or '')+' '+(j.get('msfeatures') or '')
   if 'PTCP' in v or (j.get('msfeatures') or '').startswith('K'):p=None
   conflict(a,b,p)
with zipfile.ZipFile(prev/'morphalou-3.1.zip') as ar:
 n=next(n for n in ar.namelist() if n.endswith('Morphalou3.1_CSV.csv'))
 with ar.open(n) as z:
  q=io.TextIOWrapper(z,encoding='utf-8-sig',newline='');lineplus(q,'GRAPHIE;ID;');last=('',None)
  for fs in csv.reader(q,delimiter=';',quoting=csv.QUOTE_NONE):
   if len(fs)!=18:continue
   if fs[0]:last=(norm(fs[0]),{'Adjectif qualificatif':'ADJ','Adverbe':'ADV','Nom commun':'NOUN','Verbe':'VERB'}.get(fs[2]))
   s=norm(fs[9]).lower(); b,p=last
   if 'partic' in fs[12].lower():p=None
   conflict(s,b,p)
with (prev/'unimorph-fra.tsv').open() as f:
 for l in f:
  x=l.strip().split('\t')
  if len(x)!=3:continue
  b,a,m=x;conflict(norm(a).lower(),norm(b),'VERB' if m.startswith('V;') and 'PTCP' not in m and 'GER' not in m else None)
out=root/'fr_lexical_additive_witness_candidate_r2.jsonl'
with out.open('w') as f:
 for s,(lemma,p) in sorted(adds.items()):
  f.write(json.dumps([s,lemma,p],ensure_ascii=False)+'\n');T[p]+=1
subprocess.run(['zstd','-q','-9','-f','--rm',str(out)],check=True)
print(json.dumps(T,sort_keys=True))
