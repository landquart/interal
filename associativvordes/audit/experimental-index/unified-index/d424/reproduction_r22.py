# Run from the existing primary_restore directory, with writable /tmp staging and the pinned source files.
import sqlite3,pathlib,collections,csv,xml.etree.ElementTree as E,zipfile,tarfile,xlrd,json
A=pathlib.Path('/workspace/library-files/primary_restore')
def db(p):return sqlite3.connect((A/p).as_uri()+'?mode=ro',uri=True)
d=db('d423.sqlite');f=db('auxiliary/r19-final-licensed-private.sqlite')
parents=collections.defaultdict(list)
for id,lang,word,form,gloss,fc,sc,fam in d.execute("select id,language,word,correspondence_form,gloss,formal_chain,semantic_chain,family from record_path where active and disposition='catalogue' and correspondence_form is not null and formal_chain is not null and semantic_chain is not null"): 
 if form and word.startswith(form):parents[lang,word].append((id,form,gloss,fam))
print('OdeNet',collections.Counter((n.tag,n.get('relType')) for n in E.parse(tarfile.open(A/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml')).iter() if n.tag=='SenseRelation'))
z=zipfile.ZipFile(A/'omw-1.4.zip')
for l in ['fra','spa','ita','ita-iwn']:
 for p in z.namelist():
  if p.endswith('/wn-data-'+l+'.tab'):print(p,collections.Counter(x.split(b'\t')[1] for x in z.open(p) if not x.startswith(b'#') and b'\t' in x))
print('RuILI',collections.Counter(n.tag for n in E.parse(A/'ru-ili.xml').iter()))
routes=collections.defaultdict(list)
for p,c,pa,fam,row in f.execute("select shard,child_ordinal,parent_ordinal,family,source_row from licensed_morphynet_route_local where shard like 'members/en/%'"):routes[row].append([p,c,pa,fam])
en=collections.defaultdict(list)
for i,r in enumerate(csv.reader((A/'auxiliary/research13/morphynet/eng/eng.derivational.v1.tsv').open(),delimiter='\t'),1):
 if i in routes:en[r[0],r[1]].extend(routes[i])
s=xlrd.open_workbook('/tmp/interal-r21-morphosemantic.xls').sheet_by_index(0);out=[]
for i in range(1,s.nrows):
 a,ao,rel,b,bo,ag,bg=s.row_values(i)
 for pk,ck,pg,cg in [(a,b,ag,bg),(b,a,bg,ag)]:
  p=pk.split('%')[0];c=ck.split('%')[0]
  if (p,c) not in en:continue
  for id,form,gloss,fam in parents['en',p]:
   if c.startswith(form):out.append([i+1,pk,ck,rel,id,form,gloss,pg,cg,fam,en[p,c]])
print('candidate rows',len(out),'unique pairs',len({(r[1],r[2]) for r in out}))
json.dump(out,open('/tmp/r22-private.json','w'),ensure_ascii=False)
for row in out[:45]:print(str(row[:10])[:500])

import gzip,json,re
from pathlib import Path
R=json.load(open('/tmp/r22-private.json'));W={r[2].split('%')[0] for r in R};rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"');o={}
for i,b in enumerate(gzip.open('/workspace/scratch/61b362d85208/interal641/kaikki/en.gz','rb'),1):
 if not any(w.decode(errors='ignore') in W for w in rx.findall(b)):continue
 x=json.loads(b);w=x['word']
 if w not in W or x.get('lang_code')!='en':continue
 o.setdefault(w,[]).append([i,x.get('pos'),[(t.get('name'),t.get('args')) for t in x.get('etymology_templates',[]) if t.get('name') in ('etymon','af','suffix','affix','suf','prefix','pre')],[(s.get('id'),s.get('glosses')) for s in x.get('senses',[]) ]])
json.dump(o,open('/tmp/r22-kk-private.json','w'))

import xml.etree.ElementTree as E,collections,sqlite3,csv,tarfile,gzip,json
D=sqlite3.connect('file:d423.sqlite?mode=ro',uri=True);A=sqlite3.connect('file:auxiliary/r19-final-licensed-private.sqlite?mode=ro',uri=True);p=collections.defaultdict(list)
for id,fam,w,g,form in D.execute("select id,family,word,gloss,correspondence_form from record_path where active and disposition='catalogue' and language='ru' and formal_chain is not null and semantic_chain is not null and correspondence_form is not null"):p[w].append((id,fam,g,form))
n={};z=tarfile.open('auxiliary/research13/UDer-1.1.tgz');src='UDer-1.1/ru-DerivBaseRU/UDer-1.1-ru-DerivBaseRU.tsv.gz'
for b in gzip.GzipFile(fileobj=z.extractfile(src)):
 if b.strip():s=b.decode().split('\t');n[s[0]]=s[2]
routes=collections.defaultdict(set)
for path,c,pa,ci,pi in A.execute('select shard,child_ordinal,parent_ordinal,external_child_id,external_parent_id from exact_ru_derivation_r17'):routes[n[pi],n[ci]].add((path,c,pa))
m={i:(r[0],r[1]) for i,r in enumerate(csv.reader(open('auxiliary/research13/morphynet/rus/rus.derivational.v1.tsv'),delimiter='\t'),1)}
for path,c,pa,i in A.execute("select shard,child_ordinal,parent_ordinal,source_row from licensed_morphynet_route_local where shard like 'members/ru/%'"):routes[m[i]].add((path,c,pa))
syn={s.get('id'):(s.get('ruthes_name'),s.get('definition')) for s in E.parse('ru-ili.xml').iter('rwn-synset')};out=[];total=0
for e in E.parse('/tmp/r22-ru.xml').getroot():
 w=e.get('name').lower()
 for q in e.findall('derived_from/sense'):
  total+=1;v=q.get('name').lower()
  if w not in p or (w,v) not in routes:continue
  for id,fam,g,form in p[w]:
   out.append([w,v,e.get('id'),q.get('id'),syn.get(e.get('synset_id')),syn.get(q.get('synset_id')),id,fam,g,form,sorted(routes[w,v])])
print(total,len(out));json.dump(out,open('/tmp/r22-ru-private.json','w'),ensure_ascii=False)
for x in out:
 if x[4] and x[5]:print(str(x[:10])[:420])

import json,sqlite3,hashlib,zipfile,shutil,collections,pathlib
A=pathlib.Path('/workspace/library-files/primary_restore');d=sqlite3.connect((A/'d423.sqlite').as_uri()+'?mode=ro',uri=True)
P=pathlib.Path('/tmp/d424-r22.sqlite');assert not P.exists();shutil.copyfile(A/'auxiliary/r20-final.sqlite',P);db=sqlite3.connect(P)
db.executescript('''create table derivative_reading_r22(lang text,root text,child text,child_reading text,parent_membership text,parent_reading text,kind text,source text,source_locator text,retained_form text,existing_child_in_D423 integer, primary key(lang,root,child_reading)); create table derivative_search_locator_r22(lang text,root text,child_reading text,shard text,child_ordinal integer,parent_ordinal integer,primary key(lang,root,child_reading,shard,child_ordinal,parent_ordinal),foreign key(lang,root,child_reading) references derivative_reading_r22(lang,root,child_reading));''')
def add(l,root,c,ck,id,pk,typ,src,co,form,addr):
 old=d.execute("select count(*) from record_path where active and family=? and language=? and word=?",(root,l,c)).fetchone()[0]
 db.execute('insert into derivative_reading_r22 values(?,?,?,?,?,?,?,?,?,?,?)',(l,root,c,ck,id,pk,typ,src,co,form,int(bool(old))))
 db.executemany('insert into derivative_search_locator_r22 values(?,?,?,?,?,?)',[(l,root,ck,*z[:3]) for z in addr])
en={1353:'LZSvSe~P',1490:'fw7hs3WZ',1536:'TjCpFnvB',1978:'LrmHJxEG',2113:'WqULLllO',3052:'NU8fJVvU',3923:'k4jcxovp',4228:'yBUam9Rx',4850:'EiY6yF7S',7497:'ItzEn6sF',8727:'en:editing',9138:'F7n7wA8F'}
K=json.load(open('/tmp/r22-kk-private.json'))
for n,p,c,k,id,form,g,pg,cg,root,addr in json.load(open('/tmp/r22-private.json')):
 if n not in en:continue
 w=c.split('%')[0]; sk='en-'+w+'-en-noun-'+en[n];assert any(j==sk for i,po,tt,ss in K[w] for j,_ in ss)
 add('en',root,w,c,id,p,k,'Princeton WordNet 3.0 morphosemantic links; Wiktextract/Kaikki; D423; local formal-route lookup',str(n)+';'+sk,form,addr)
ru={2:'регул',7:'регул',8:'регул',12:'рект',13:'ект',15:'альтер',20:'такт',21:'сигнал',23:'рект',24:'дикт',25:'структ',31:'альтру',32:'альтру',33:'альтру',34:'вест',37:'моти',40:'гомо',42:'акт',44:'граци',45:'гетер',46:'ордин',47:'ста',48:'крет',50:'пасс',52:'тенд',57:'гресс',58:'нат',59:'регул',74:'сент',75:'структ',90:'рект',93:'рект',95:'мон'}
R=json.load(open('/tmp/r22-ru-private.json'))
for i,form in ru.items():
 p,c,ps,cs,pg,cg,id,root,g,frm,addr=R[i];assert form in p and form in c and pg and cg
 typ=('quality' if c.endswith('ость') else 'related_party_or_body' if i in (90,93) else 'female_agent' if i==33 else 'adjective_of' if i in (31,32) else 'action' if i in (2,7,8,21) else 'prefixed_verb')
 add('ru',root,c,cs,id,ps,typ,'RuWordNet 2021 derived_from + matched Ru-ILI concepts; D423; local directed morphology','derived_from:'+cs+':'+ps,form,addr)
db.commit();print(db.execute('select lang,count(*),sum(existing_child_in_D423) from derivative_reading_r22 group by lang').fetchall(),db.execute('select count(*) from derivative_search_locator_r22').fetchone());assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall();db.close()
with zipfile.ZipFile('/tmp/d424-r22.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(P,'d424-index.sqlite')
print(hashlib.sha256(pathlib.Path('/tmp/d424-r22.zip').read_bytes()).hexdigest(),hashlib.sha256(pathlib.Path('/tmp/r22-ru.xml').read_bytes()).hexdigest())