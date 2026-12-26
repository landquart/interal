"""One pass per pinned dump. Cache only scope-addressed pronunciations locally; not one arbitrary IPA per lemma."""
import sqlite3,json,hashlib,pathlib,gzip,time,sys,collections,os
def run(db,root,ordinary,hybrid,new):
 src=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);wanted=collections.defaultdict(set)
 for fn in (ordinary,hybrid):
  for _,_,_,_,_,_,eq,dx in json.load(open(fn)):
   for l,ws in eq.items():wanted[l].update(ws)
   for l,ws in dx.items():wanted[l].update(x[0] for x in ws)
 for l,w in src.execute('select language,word from catalogue'):wanted[l].add(w)
 for l,w in src.execute('select lang,lemma from candidate'):wanted[l].add(w)
 dest=pathlib.Path(new)
 with dest.open('xb'):pass
 d=sqlite3.connect(dest);d.execute('create table ipa_article(lang text,word text,line integer,pos text,etno text,idx integer,ipa text,tags text,primary key(lang,line,idx)) without rowid');d.execute('create table ipa_scan(lang text primary key,sha text,wanted integer,articles integer,pronounced_words integer,ipa_rows integer,seconds real)')
 for l in ('fr','it','es','ru','de','en'):
  t=time.perf_counter();p=pathlib.Path(root)/(l+'.gz');sha=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert src.execute('select v from rg_meta where k=?',('kaikki_'+l,)).fetchone()==(sha,)
  locs={}
  for w in sorted(wanted[l]):
   for ln,pos in src.execute('select line,pos from rg_article_'+l+' where w=?',(w,)):locs[ln]=(w,pos)
  ws=set();n=0
  with gzip.open(p,'rb') as z:
   for i,line in enumerate(z,1):
    if i not in locs:continue
    o=json.loads(line);assert (o['word'],o['pos'])==locs[i] and o['lang_code']==l
    for idx,r in enumerate(o.get('sounds',[])):
     if not r.get('ipa') or r.get('form',o['word'])!=o['word']:continue
     d.execute('insert into ipa_article values(?,?,?,?,?,?,?,?)',(l,o['word'],i,o['pos'],str(o.get('etymology_number','')),idx,r['ipa'],json.dumps(r.get('tags',[]))));n+=1;ws.add(o['word'])
  details=(l,sha,len(wanted[l]),len(locs),len(ws),n,round(time.perf_counter()-t,2));d.execute('insert into ipa_scan values(?,?,?,?,?,?,?)',details);d.commit();print(l,details[2:],flush=True)
if __name__=='__main__':run(*sys.argv[1:])
