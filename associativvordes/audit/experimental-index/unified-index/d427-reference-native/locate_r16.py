from locate_r15 import *
WORDS=[('de','investition','investition'),('de','investment','investment'),('de','investiv','investiv'),('de','definition','definition'),('ru','инвестиция','investicija')]
for l,w,roman in WORDS:
 try:
  keys=[f'{i}:{roman[i:i+3]}' for i in [0,len(roman)//2,len(roman)-3]+list(range(len(roman)-2))];seen=set();ids=None
  for k in keys:
   if k in seen:continue
   seen.add(k);v=posting(l,k);ids=v if ids is None else ids&v
   if len(ids)<=8:break
  print(l,w,len(ids),flush=True);res=[];groups={}
  for i in sorted(ids):
   p,n,h,first=DB.execute('select path,n,git_blob,first_id from search_block where language=? and first_id<=? order by first_id desc limit 1',(l,i)).fetchone();groups.setdefault((p,h,first),[]).append(i)
  for (p,h,first),nums in groups.items():
   j,got=read(p,h)
   for i in nums:
    v=j['entries'][i-first]
    if v[0]==w:res.append((l,w,i,p,got));break
   if res:break
  print('FOUND',res,flush=True);p=Path('r16-search-addresses-fast.json');a=json.loads(p.read_bytes()) if p.exists() else [];a.extend(res);p.write_text(json.dumps(a,ensure_ascii=False,indent=2))
 except Exception as e:print('FAILED',l,w,repr(e),flush=True)
