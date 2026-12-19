from check import *
import zipfile
def pack(name,files):
 p=Path('../'+name+'.zip');tmp=p.with_suffix('.tmp')
 with zipfile.ZipFile(tmp,'w') as archive:
  for f in files:
   archive.write(f,'es4/'+str(f),compress_type=zipfile.ZIP_STORED if str(f).endswith('.zst') else zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(tmp) as archive:assert archive.testzip() is None
 tmp.replace(p)
 print(str(p),sha(p),p.stat().st_size,flush=True)
if __name__=='__main__':
 files='README.md check.py watch.py package.py split.py process.py run.sh restore.py requirements.txt selected.json sources.tsv corpus.sha256 manifest.json progress.json verified.json'.split()
 rows=j.loads(Path('verified.json').read_bytes())
 if '--snapshot' in sys.argv:
  pack('Interal_ES_Stage4_checkpoint_'+str(len(rows)),files+[f for r in rows for f in paths(r[0])])
 else:
  assert len(rows)==len(plan()) and not any(r[7] for r in rows)
  for n in range(0,len(rows),1500):
   pack('Interal_ES_Stage4_'+str(1+n//1500),[f for r in rows[n:n+1500] for f in paths(r[0])])
  pack('Interal_ES_Stage4',files)
