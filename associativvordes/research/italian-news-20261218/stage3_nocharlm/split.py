import sys,zipfile,os
with zipfile.ZipFile(sys.argv[1]) as z:
 for k in (1,2):
  name='Interal_IT_'+sys.argv[2]+'_'+str(k)+'.zip'
  with zipfile.ZipFile(name,'w') as f:
   if k==1: f.write('audit.py','stage3_nocharlm/audit.py')
   for item in z.infolist():
    p=item.filename
    if (2 if '/parts/' in p and int(p.split('/')[-1][:5])>=2400 else 1)==k:
     f.writestr(p,z.read(item),compress_type=item.compress_type)
  with zipfile.ZipFile(name) as f:assert f.testzip() is None
  print(name,os.stat(name).st_size)
