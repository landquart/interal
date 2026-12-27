"""Rebuild R14 using immutable public project inputs and hash-checked MorphyNet.
Run in a new directory: python replay_r14.py /path/to/empty-dir
"""
from pathlib import Path
import concurrent.futures, json, shutil, subprocess, sys, time, urllib.error, urllib.request, zipfile
ROOT='https://raw.githubusercontent.com/landquart/interal/'
P='associativvordes/audit/experimental-index/unified-index/'
R13='a85390bee2481dcb628e7bc18fd961f76e34fd44'
CODE='7b2dcce24ea6cc93dcf4a7b1253afb4c6dd621e6'
BASE='9b23542e2db49608bfc11ff228ce6d188b0a6986'
D423='e7960ed6a1920d6f65e989936a65c6e519854b9e'
R28='2e7469d71cad76473720db8e0d928bd7dcc1f29d'
FILES=['family_primary.py','step1_examples.py','discovery.py','complete_screen.py','expand_nonids.py','extend_from_native.py','italian_primary.py','strict_extensions.py','family-members-r2.json','step1-records.json','discovery-records.json','r6-records.json','r7-records.json','r8-records.json','d427-r13.sqlite']
def fetch(url,dest):
 dest.parent.mkdir(parents=True,exist_ok=True)
 tmp=dest.with_name(dest.name+'.download')
 for attempt in range(4):
  try:
   with urllib.request.urlopen(url,timeout=120) as a,tmp.open('wb') as b:shutil.copyfileobj(a,b)
   tmp.rename(dest);return
  except (OSError,urllib.error.URLError):
   if tmp.exists():tmp.unlink()
   if attempt==3:raise
   time.sleep(2**attempt)
def raw(commit,path):return ROOT+commit+'/'+P+path
def extract(src,name,dest):
 with zipfile.ZipFile(src) as z,z.open(name) as a,dest.open('xb') as b:shutil.copyfileobj(a,b)
def main(out):
 out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
 if any(out.iterdir()):raise ValueError('destination must be empty')
 jobs=[(raw(R13,'d427-reference-native/'+x),out/x) for x in FILES]
 jobs += [(raw(CODE,'d427-reference-native/restore_native_public.py'),out/'restore_native_public.py'),(raw(D423,'d423/interal.zip'),out/'d423.zip'),(raw(R28,'d424/d424-research-r28.zip'),out/'r28.zip'),('https://raw.githubusercontent.com/kbatsuren/MorphyNet/main/eng/eng.derivational.v1.tsv',out/'eng.derivational.v1.tsv')]
 backup=out/'public-backup';bp='d426-index-data/public-backup/'
 fetch(raw(BASE,bp+'manifest.json'),backup/'manifest.json')
 m=json.loads((backup/'manifest.json').read_bytes())
 for n in ['restore_public.py']+[r['file'] for r in m['parts']]:
  if Path(n).name!=n:raise ValueError('unsafe filename')
  jobs.append((raw(BASE,bp+n),backup/n))
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: list(ex.map(lambda t:fetch(*t),jobs))
 extract(out/'d423.zip','interal.sqlite',out/'d423-reference.sqlite')
 extract(out/'r28.zip','d424-index.sqlite',out/'r28.sqlite')
 subprocess.run([sys.executable,str(backup/'restore_public.py'),str(backup),str(out/'restored')],check=True)
 subprocess.run([sys.executable,str(out/'restore_native_public.py'),str(out/'D427-R14-public.sqlite')],check=True)
if __name__=='__main__':main(sys.argv[1])
