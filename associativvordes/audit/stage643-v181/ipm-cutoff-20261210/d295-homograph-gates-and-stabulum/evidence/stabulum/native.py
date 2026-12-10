import gzip,sys,json,hashlib
ls={44482,307646,297276,625252,574818,578411,129947}
targets={'stable','stablehand','stableman','stablemaster','stableyard','stablemate','outstable','unstable'}
a={}
with gzip.open(sys.argv[1],'rb') as f:
 for n,l in enumerate(f,1):
  if n not in ls and b'"stable"' not in l[:300]:continue
  d=json.loads(l)
  w=d.get('word');p=d.get('pos')
  if d.get('lang')!='English' or w not in targets:continue
  a[str(n)]=[hashlib.sha256(l.rstrip(b'\r\n')).hexdigest(),w,p,d.get('etymology_text'),d.get('etymology_templates'),[(x.get('id'),x.get('glosses',[])) for x in d['senses']]] 
print(json.dumps(a,ensure_ascii=False,sort_keys=True,indent=2))
