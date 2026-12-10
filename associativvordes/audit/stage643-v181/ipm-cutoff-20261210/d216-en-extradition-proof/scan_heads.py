import gzip,hashlib,json,sys,unicodedata
N=('dishtray','e-tray','eggtray','spoontray','tasktray','tradent','traditional','traditionary','traditionate','traditionbound','traditionist','tray','traybake','traybaked','traybody','traycase','traycloth','trayline','treason','waste tray','extradition','tradition','trey','tracy')
n=0;out={w:[] for w in N}
with open(sys.argv[1],'rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
with gzip.open(sys.argv[1],'rb') as f:
 for n,b in enumerate(f,1):
  j=json.loads(b); w=unicodedata.normalize('NFC',j.get('word','')).casefold()
  if j.get('lang_code')=='en' and w in out:
   out[w].append(dict(line=n,sha256=hashlib.sha256(b).hexdigest(),
      **{k:j[k] for k in ('pos','etymology_text','etymology_templates','etymology_number') if k in j},
      senses=[{'slot':i,**{k:s[k] for k in ('id','glosses','form_of','alt_of') if k in s}} for i,s in enumerate(j['senses'])]))
assert n==1499161 and all(out.values())
print(json.dumps(dict(line_count=n,heads=out),ensure_ascii=False,sort_keys=True,indent=2))
