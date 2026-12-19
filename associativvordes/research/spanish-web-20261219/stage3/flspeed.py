from flbase import *
p=subprocess.Popen(fl,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
lines=texts('timing')
def send():
 for i in range(4):p.stdin.write('\n'.join(lines)+'\n.\n'+marker+' .\n')
 p.stdin.close()
threading.Thread(target=send).start()
n=0;t=time.perf_counter()
for line in p.stdout:
 if line.startswith(marker+' '):
  print(n,round(time.perf_counter()-t,5),flush=True);t=time.perf_counter();n=0
 elif line.strip():n+=1
assert p.wait()==0
