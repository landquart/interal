"""Evaluation-only extension. Hand-picked exact senses from owner meanings and bilingual definitions, never a discovery input. Dictionary must actually link each source lemma to its PWN definition."""
import sqlite3,json,re,zipfile,hashlib,sys,pathlib,collections
from r22_bound_dictionary import PINS
def align(db):
 u=sqlite3.connect('ruwordnet.db');c=sqlite3.connect(db);zp=zipfile.ZipFile('wordnet.zip');definitions={}
 for n in ('noun','verb','adj','adv'):
  for line in zp.read('wordnet/data.'+n).decode().splitlines():
   if line and line[0].isdigit():
    a,b=line.split('|',1);v=a.split();definitions[v[0]+'-'+v[2].replace('s','a')]=b.strip()
 # Kept one directly corresponding, narrow literal title per family; not inferred from candidates or outcomes.
 approved=dict(archa='01639973-a',clud='01345109-v',dign='02586747-a',duc='01999798-v',fund='13790712-n',grad='00285889-n',grat='01146493-a',hetero='01199663-a',jur='01401105-a',micr='01391351-a',mir='01827858-v',nomin='01028748-v',pend='02704617-v',pugn='01091427-v',pur='00417413-a',reg='02586619-v',san='01170243-a',sol='02251212-a',trah='01448100-v',vert='01907258-v')
 rows=[]
 for f,r,meaning in c.execute('select native_family,root,meaning from reference140_family order by root'):
  if r not in approved:continue
  t=approved[r];proof=[]
  for word in re.split('[,;/]',meaning.lower()):
   for src,title,id in u.execute('select distinct synset.id,synset.title,i.wn_id from sense join synset on sense.synset_id=synset.id join interlingual_index_relation i on i.ruwn_id=synset.id where sense.lemma=?',(word.strip().upper(),)):
    if id[:-1]+id[-1].replace('s','a')==t:proof.append([word.strip(),src])
  assert proof and t in definitions,r
  rows.append([f,r,meaning,t,proof,hashlib.sha256(definitions[t].encode()).hexdigest()])
 return rows,definitions
if __name__=='__main__':
 rows,defs=align(sys.argv[1])
 for f,r,m,t,_,_ in rows:print(r,m,t,defs[t].split(';')[0][:130])
 pathlib.Path(sys.argv[2]).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
