from pathlib import Path
import json,csv,gzip,tarfile,re,collections,sqlite3,hashlib
A=Path('/workspace/library-files/primary_restore');K=Path('/workspace/scratch/61b362d85208/interal641/kaikki')
db=lambda p: sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
d=db(A/'d423.sqlite');f=db(A/'auxiliary/r19-final-licensed-private.sqlite');old=db('/tmp/d424-r22.sqlite')
parents=collections.defaultdict(list)
for id,l,w,g,fc,sc,frm,root in d.execute("select id,language,word,gloss,formal_chain,semantic_chain,correspondence_form,family from record_path where active and disposition='catalogue' and correspondence_form is not null"):
 if fc and sc and frm and g:parents[l,w].append((id,root,g,frm))
M=collections.defaultdict(set);pos=collections.defaultdict(set)
for l,lang in [('en','eng'),('de','deu'),('ru','rus'),('fr','fra'),('es','spa'),('it','ita')]:
 t={i:r for i,r in enumerate(csv.reader((A/f'auxiliary/research13/morphynet/{lang}/{lang}.derivational.v1.tsv').open(),delimiter='\t'),1)}
 for path,c,pa,row in f.execute("select shard,child_ordinal,parent_ordinal,source_row from licensed_morphynet_route_local where shard like ?",(f'members/{l}/%',)):
  p,w,pp,cp=t[row][:4]
  if (l,p) in parents:M[l,w,p].add((path,c,pa));pos[l,w,p].add((cp,pp))
n={};z=tarfile.open(A/'auxiliary/research13/UDer-1.1.tgz')
for b in gzip.GzipFile(fileobj=z.extractfile('UDer-1.1/ru-DerivBaseRU/UDer-1.1-ru-DerivBaseRU.tsv.gz')):
 if b.strip():v=b.decode().split('\t');n[v[0]]=v[2]
for path,c,pa,ci,pi,cp,pp in f.execute('select * from (select shard,child_ordinal,parent_ordinal,external_child_id,external_parent_id,child_POS_in_source,parent_POS_in_source from exact_ru_derivation_r17)'):
 p,w=n[pi],n[ci]
 if ('ru',p) in parents:M['ru',w,p].add((path,c,pa));pos['ru',w,p].add((cp,pp))
rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"');tag={'noun':'N','adj':'J','verb':'V','adv':'R'};norm={'NOUN':'N','ADJ':'J','VERB':'V','ADV':'R','A':'J'}
roles=re.compile(r'^(?:(?:an?|the) )?(?:act(?:ion)?|state|quality|property|condition|process|result|practice|art|manner|instance|person|one|someone|somebody|device|instrument|machine|agent|someone|something|female|woman|ability|fact|study|science|profession|specialist|action|acción|atto|azione|persona|personne|handlung|jemand|действие|свойство|тот,? кто)\b',re.I)
out={};stats={}
for l in ['de','fr','es','it','ru','en']:
 demand=collections.defaultdict(set)
 for L,w,p in M:
  if L==l:demand[w].add(p)
 words={x.encode() for x in demand};res=[]
 for no,b in enumerate(gzip.open(K/(l+'.gz')),1):
  if not any(x in words for x in rx.findall(b)):continue
  x=json.loads(b);w=x['word']
  if w not in demand or x.get('lang_code')!=l or x.get('pos') not in tag:continue
  for p in sorted(demand[w]):
   if not any(norm.get(cp,cp)==tag[x['pos']] for cp,pp in pos[l,w,p]):continue
   # Dictionary's own explicit modern segmentation or exact mention of the parent in the relational definition.
   ts=[]
   for t in x.get('etymology_templates',[]):
    a=t.get('args',{});k=t.get('name','');base=(a.get('2','') if k in ('suffix','suf','affix','af') else a.get('3','') if k in ('prefix','pre') or (k=='etymon' and a.get('2')==':af') else '')
    if a.get('1')==l and base.split('<')[0]==p:ts.append([k,a])
   for s in x.get('senses',[]):
    if not s.get('id') or s.get('form_of') or s.get('alt_of') or set(s.get('tags',[]))&{'obsolete','archaic','form-of','alternative','rare','no-gloss'}:continue
    gs=s.get('glosses',[])
    if not gs:continue
    g=gs[-1]
    if not roles.match(g):continue
    exact=bool(re.search(r'(?<!\w)'+re.escape(p)+r'(?!\w)',g,re.I))
    if not(ts or exact):continue
    res.append([no,w,p,x['pos'],s['id'],g,ts,exact,parents[l,p],sorted(M[l,w,p]),sorted(pos[l,w,p])])
 out[l]=res;stats[l]=[len(demand),sum(len(a) for a in demand.values()),len(res)];print(l,stats[l],flush=True)
json.dump(out,open('/tmp/r23-local.json','w'),ensure_ascii=False);json.dump(stats,open('/tmp/r23-stats.json','w'))
