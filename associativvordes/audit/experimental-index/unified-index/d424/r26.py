import sqlite3,collections,json,glob,csv,gzip,tarfile,bz2,hashlib,zipfile,re,unicodedata,os
from pathlib import Path
A=Path('/workspace/library-files/primary_restore');db=lambda p:sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
o=db('/tmp/d424-final-r25.sqlite');f=db(A/'auxiliary/r19-final-licensed-private.sqlite');d=db(A/'d423.sqlite')
sources={'en':'eng','fr':'fra','es':'esp','it':'ita','ru':'rus','de':'deu'}
S=[];refs={}
def anchor(key,l,w,pos,fam,ret,base,scope,ad):
 path=d.execute('select word from record_path where id=?',(base,)).fetchone();assert path
 S.append(dict(key=key,l=l,w=w,pos=pos,fam=fam,ret=ret,base=base,scope=scope,ad=ad,visited=[path[0],w]))
for l,fam,w,read,par,pk,typ,src,loc,ret,exist in o.execute('select * from derivative_reading_r22'):
 pos='N' if l=='en' else {'N':'N','V':'V','A':'A'}[read.split('-')[1]]
 ad=list(o.execute('select shard,child_ordinal from derivative_search_locator_r22 where lang=? and root=? and child_reading=?',(l,fam,read)));anchor('r22:'+l+':'+fam+':'+read,l,w,pos,fam,ret,par,read,ad)
for T,L,C in [('derivative_definition_reading_r23','derivative_definition_locator_r23','id,lang,child,child_pos,root,retained_native_form,d423_parent_id,definition_sha256'),('derivative_reading_r24','derivative_lookup_r24','id,language,child,child_POS,family,retained_form,parent_D423,definition_sha256'),('derivative_context_reading_r25','derivative_context_addr_r25','id,language,child,child_pos,family,retained_form,parent_D423,scoped_interpretation')]:
 for k,l,w,pos,fam,ret,par,sc in o.execute('select '+C+' from '+T):
  ad=list(o.execute('select shard,child_ordinal from '+L+' where id=?',(k,)));anchor(T[-3:]+':'+k,l,w,pos,fam,ret,par,sc,ad)
assert len(S)==428
P=collections.defaultdict(list);seen0={(s['l'],s['fam'],s['w']) for s in S}
PH={'J':'A','NOUN':'N','VERB':'V','ADJ':'A','ADV':'R'}
for l,lg in sources.items():
 if l=="es":lg="spa"
 t={i:r for i,r in enumerate(csv.reader((A/f'auxiliary/research13/morphynet/{lg}/{lg}.derivational.v1.tsv').open(),delimiter='\t'),1)}
 for path,c,p,row in f.execute("select shard,child_ordinal,parent_ordinal,source_row from licensed_morphynet_route_local where shard like ?",(f'members/{l}/%',)):
  pa,ch,pp,cp=t[row][:4];P[path,p].append((c,ch,PH.get(cp,cp),pa,PH.get(pp,pp)))
z=tarfile.open(A/'auxiliary/research13/UDer-1.1.tgz');ND={}
for b in gzip.GzipFile(fileobj=z.extractfile('UDer-1.1/ru-DerivBaseRU/UDer-1.1-ru-DerivBaseRU.tsv.gz')):
 if b.strip():v=b.decode().split('\t');ND[v[0]]=v[2]
for path,c,p,ci,pi,cp,pp in f.execute('select shard,child_ordinal,parent_ordinal,external_child_id,external_parent_id,child_POS_in_source,parent_POS_in_source from exact_ru_derivation_r17'):P[path,p].append((c,ND[ci],PH.get(cp,cp),ND[pi],PH.get(pp,pp)))
# Compile dictionary rows only for reachable directed pairs, but retain child definition identities for later fixed-point expansion.
want={(path.split('/')[1],w.lower(),p.lower(),cp,pp) for (path,po),rr in P.items() for co,w,cp,p,pp in rr}
Z=zipfile.ZipFile(glob.glob('/workspace/scratch/*/interal641/data/Interal/GLeMM*')[0]);defs=collections.defaultdict(list);gloss={}
for l,lg in sources.items():
 for i,b in enumerate(bz2.decompress(Z.read(f'GLeMM/{lg}/defs.tsv.bz2')).decode().splitlines()[1:],2):
  v=b.split('\t')
  if len(v)!=9:continue
  p,pp,w,cp,_,_,_,g,le=v;key=(l,w,p,cp,pp);rid=f'GLeMM2:{l}:{i}'
  if key in want and re.search(r'(?<!\w)'+re.escape(p)+r'(?!\w)',le.lower()+' '+g.lower()):defs[key].append((rid,g));gloss[rid]=g
for s in S:
 k=s['key'].split(':',1)[1]
 if k in gloss and s['key'].startswith(('r23:','r24:')):s['scope']=gloss[k]
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
def advance(seeds,seen):
 out={};ct=collections.Counter()
 for s in seeds:
  for path,p in s['ad']:
   for c,ch,cp,pa,pp in P[path,p]:
    if s['w']!=pa or s['pos']!=pp:continue
    ct['formal_witnesses']+=1
    if ch in s['visited'] or (s['l'],s['fam'],ch) in seen:continue
    if d.execute('select 1 from record_path where language=? and word=? and family=?',(s['l'],ch,s['fam'])).fetchone():continue
    if not s['ret'] or norm(s['ret']) not in norm(ch):continue
    for rid,g in defs.get((s['l'],ch.lower(),pa.lower(),cp,pp),[]):
     k=(s['key'],rid);r=out.setdefault(k,dict(seed=s['key'],parent=pa,scope=s['scope'],fam=s['fam'],l=s['l'],child=ch,pos=cp,gloss=g,ret=s['ret'],base=s['base'],rid=rid,visited=s['visited']+[ch],ad=[]));addr=(path,c,p)
     if addr not in r['ad']:r['ad'].append(addr)
 return list(out.values()),ct
stage,ct=advance(S,seen0);print(len(S),len(stage),ct)
for j,y in enumerate(stage):print(j,y['l'],y['child'],'<',y['parent'],y['scope'][:75],'|',y['gloss'][:100],y['rid'],y['seed'])
