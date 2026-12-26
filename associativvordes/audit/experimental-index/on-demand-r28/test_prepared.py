"""Real-source accelerator checks; same flags as verify_candidate.py, including --prepared."""
import json,tempfile,subprocess,sys,time
from pathlib import Path
def main():
 if '--prepared' not in sys.argv:raise ValueError('--prepared required')
 root=Path(sys.argv[sys.argv.index('--prepared')+1])
 for l in ('ru','en'):
  for s in ('kaikki','glemm','morphynet','v5')+(('ruwordnet',) if l=='ru' else ()):
   assert (root/(s+'-'+l+'.sqlite')).is_file(),(s,l)
 with tempfile.TemporaryDirectory() as tmp:
  for l,f,t,w,sid in [('ru','alter','другой','безальтернативный','RuWordNet:137211-A-200333'),('en','memor','помнить','rememorize','GLeMM2:en:145076'),('en','memor','помнить','memorization',None),('ru','alter','другой','альтернатива',None)]:
   cmd=[sys.executable,str(Path(__file__).with_name('verify_candidate.py')),*sys.argv[1:],'--cache',tmp+'/'+w+'.sqlite','--request',json.dumps(dict(lang=l,kind='verify',family=f,target=t,word=w,limit=50))]
   elapsed=[];qtime=[]
   for repeat in range(2):
    st=time.perf_counter();r=json.loads(subprocess.run(cmd,capture_output=True,text=True,check=True).stdout);elapsed.append(round(1000*(time.perf_counter()-st),1));qtime.append(r['query_ms'])
    assert r['ok'];v=r['result'];assert v['total']>0 and v['next_offset'] is None
    if sid:
     assert sid in v['distinct_confirmed_on_page'][w]
     rows=[a for b in v['rows'] for a in b['readings'] if a['status']=='confirmed' and a.get('claim',{}).get('sense')==sid];assert rows and any(a['semantic_cache_hit']==bool(repeat) for a in rows)
   print(w,'addresses',v['total'],'registry',len(v['registry_readings'][w]),'query_ms',qtime,'process_ms',elapsed,flush=True)
  # Changing only a private copy of an input invalidates only its partition.
  from engine import Engine
  from prepared import Prepared
  import os,shutil
  def opt(k):return sys.argv[sys.argv.index('--'+k)+1]
  src=Path(opt('morphynet'));folder=Path(tmp)/'small-src';e=Engine(opt('r28'),opt('d423'),opt('v5'),resources={'morphynet':str(folder),'ruwordnet':opt('ruwordnet')})
  name=e.q.execute("select source_file from six_language_morphynet_r18 where lang='ru'").fetchone()[0];copy=folder/name;copy.parent.mkdir(parents=True);shutil.copyfile(src/name,copy)
  p=Prepared(e,Path(tmp)/'small-index',True);assert p.build('morphynet','ru')[2]=='built';assert p.build('ruwordnet','ru')[2]=='built';assert p.build('morphynet','ru')[2]=='unchanged';original=p.file('morphynet','ru').stat().st_ino;ref=p.file('ruwordnet','ru').stat().st_ino
  st=copy.stat();os.utime(copy,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
  try:p.db('morphynet','ru')
  except ValueError:pass
  else:raise AssertionError('stale identity accepted')
  assert p.build('morphynet','ru')[2]=='built' and p.file('morphynet','ru').stat().st_ino!=original
  assert p.build('ruwordnet','ru')[2]=='unchanged' and p.file('ruwordnet','ru').stat().st_ino==ref
  with copy.open('ab') as h:h.write(b'changed snapshot')
  try:p.build('morphynet','ru')
  except ValueError:pass
  else:raise AssertionError('unknown release accepted')
  e.close();print('PASS stale input and single-source rebuild; unpinned bytes rejected.',flush=True)
if __name__=='__main__':main()
