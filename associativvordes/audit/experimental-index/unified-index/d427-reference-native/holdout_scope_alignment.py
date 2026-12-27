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
 approved=dict(civ='09923673-n',clam='00977336-v',cogn='00610374-v',decid='00697589-v',doc='00829107-v',flex='01280014-v',frag='00334996-v',grad='04314914-n',hered='02315525-v',homo='02062670-a',leg='00625119-v',lig='01331818-v',lud='01072949-v',lumin='11473954-n',med='00078760-v',memor='00611256-v',mer='00647094-v',merc='01090446-n',mon='00870942-v',pat='01794969-v',pend='01481819-v',plic='01277974-v',prem='01447257-v',prob='00669970-v',quis='00784342-v',radi='11428379-n',sec='01248950-v',sed='01543123-v',solu='01304197-v',spec='02165304-v',spir='00001740-v',st='01546111-v',struct='01661243-v',sum='01214265-v',tag='01206218-v',terr='14844693-n',vac='01086545-a',ver='02460502-a',vid='02129289-v',volu='02045043-v')
 for r in ('grad','lig','pend','prob','sec','spec'):approved.pop(r)  # Narrow subtype or wrong argument direction in English definition.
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
