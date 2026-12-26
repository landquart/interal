import sqlite3,json,pathlib,collections,re,hashlib,zipfile,glob
A=pathlib.Path('/workspace/library-files/primary_restore')
r=sqlite3.connect('file:/tmp/d424-r23.sqlite?mode=ro',uri=True);d=sqlite3.connect((A/'d423.sqlite').as_uri()+'?mode=ro',uri=True)
D=json.load(open('/tmp/r23-glemm-local.json'));R={};pm={'verb':'V','noun':'N','adj':'A','adjective':'A','adv':'R','adverb':'R'}
for l,ls in D.items():
 for i,(n,w,p,cp,pp,g,le,ps,ad) in enumerate(ls):
  if len(ps)!=1:continue
  id,fam,pg,form=ps[0]
  if pm.get(d.execute('select original_pos from record_path where id=?',(id,)).fetchone()[0])!=pp:continue
  if d.execute('select 1 from record_path where family=? and language=? and word=?',(fam,l,w)).fetchone() or r.execute('select 1 from derivative_reading_r22 where root=? and lang=? and child=?',(fam,l,w)).fetchone() or r.execute('select 1 from derivative_definition_reading_r23 where id=?',(f'GLeMM2:{l}:{n}',)).fetchone():continue
  R[l,i]=ls[i]
assert len(R)==1193
def show(l,i1=0,i2=99999,pattern=None):
 for (L,i),(n,w,p,cp,pp,g,le,ps,ad) in R.items():
  if l==L and i1<=i<=i2 and (not pattern or re.search(pattern,g,re.I)):print(i,w,'<',p,'|',g[:66],'|',ps[0][2][:44])
if __name__=='__main__':
 import sys;show(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else None)
