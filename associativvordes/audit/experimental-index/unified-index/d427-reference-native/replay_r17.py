"""One-command reconstruction of the complete public native checkpoint R17.
Use replay_r14.py in an empty directory first or point to its verified R14 file.
Downloads only public project deltas from a pinned Git object. No private source data.
"""
import argparse,hashlib,pathlib,subprocess,sys,urllib.request
REF='30be9e08086878ef631ae9af62dc7858451e9f2b'
URL=f'https://raw.githubusercontent.com/landquart/interal/{REF}/associativvordes/audit/experimental-index/unified-index/d427-reference-native/'
FINAL='358f3dbe4be1ec3f19e1c9c15bfb914a41303d5e32b6115f5e8bcd24ebc8d36f'
FILES=[('r15_derivative_review.py','r15-evidence.json'),('r16_expand_members.py','r16-evidence.json'),('r17_recover_readings.py','r17-evidence.json')]
def fetch(name,d):
 p=d/name
 if p.exists():return
 with urllib.request.urlopen(URL+name,timeout=60) as a,p.open('xb') as f:f.write(a.read())
def main(root):
 d=pathlib.Path(root).resolve();src=d/'D427-R14-public.sqlite';assert src.exists()
 for n,(script,receipt) in enumerate(FILES,15):
  for file in (script,receipt):fetch(file,d)
  out=d/f'D427-R{n}-public.sqlite';subprocess.run([sys.executable,str(d/script),str(src),str(out)],check=True);src=out
 with src.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
 assert actual==FINAL,(actual,FINAL);print('verified final R17',actual)
if __name__=='__main__':main(sys.argv[1])
