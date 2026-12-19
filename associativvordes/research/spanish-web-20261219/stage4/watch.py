from check import *
import subprocess,fcntl
def locked():
 with open('runner.lock','a') as f:
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);return False
  except BlockingIOError:return True
if __name__=='__main__':
 guard=open('watch.lock','w');fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
 stop=0
 while True:
  d=audit()
  if d['verified']==d['parts']:break
  if not locked():
   if stop>=2:raise RuntimeError('processing stopped, see logs')
   stop+=1
   with open('resume.log','ab') as log:subprocess.Popen(['bash','run.sh','6'],stdout=log,stderr=log)
  time.sleep(120)
