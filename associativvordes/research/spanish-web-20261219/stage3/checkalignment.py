from score import *
for m in models:
 for db in dbs:
  assert Path('out/'+m+'.'+db+'.json').exists()
  t=texts(db);v=read(m,db);assert len(t)==len(v)
  def simp(x):return ''.join(re.findall(r'\w',norm(x))).replace('_','')
  x=[difflib.SequenceMatcher(None,simp(a),simp(''.join(z[0] for z in b)),autojunk=False).ratio() for a,b in zip(t,v)]
  print(m,db,min(x),sum(x)/len(x),sum(k<.8 for k in x),flush=True)
  assert min(x)>.80
