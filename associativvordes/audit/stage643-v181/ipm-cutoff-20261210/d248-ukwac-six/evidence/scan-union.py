"""One publisher archive pass: raw-key controls and conservative spelling unions."""
import hashlib,json,sys,re,collections,unicodedata
from pathlib import Path
from read_public_7z import member_bytes
src,clean=map(Path,sys.argv[1:]); raw=clean.read_bytes()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(src)=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
assert hashlib.sha256(raw).hexdigest()=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
DN=1774340186
converted={k:round(v*DN/1000000) for z in json.loads(raw).values() for k,v in z.items()}
keys={'ascribable':'ascribab','veritably':'veritab','laboriousness':'laborious','gratuitousness':'gratuitous',
 'habitability':'habitabilit','malevolently':'malevolen','resembler':'resembl','nonvocational':'nonvocation',
 'pseudodementia':'pseudodement','nondemented':'nondement','bronchoprovocation':'bronchoprovoca',
 'admirate':'admirat','acclaimer':'acclaim','remembrancer':'remembranc','prevalency':'prevalenc',
 'nonprosecution':'nonprosecut','reprosecution':'reprosecut','indignatio':'indignatio',
 'indignify':'indignif','indign':'indign','dissolutionism':'dissolution','undissolve':'undissolv'}
patterns=re.compile('|'.join(sorted(set(keys.values()))))
def n(s): return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if 'a'<=ch<='z')
rawhits=collections.defaultdict(list); cnt=collections.Counter(); mass=N=0; hh=hashlib.sha256();tail=b''
for chunk in member_bytes(src):
 hh.update(chunk); ls=(tail+chunk).split(b'\n');tail=ls.pop()
 for line in ls:
  a,w=line.removesuffix(b'\r').split(b'\t',1);N+=1;c=int(a);mass+=c
  enc=w.decode('latin1')
  try: dec=w.decode('utf8')
  except UnicodeDecodeError:
   try: dec=w.decode('cp1252')
   except UnicodeDecodeError: dec=enc
  s=enc.casefold()
  if s in converted:cnt[s]+=c
  spellings={n(s),n(dec),n(enc.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94')))}
  if any(patterns.search(w) for w in spellings):
   for k,v in keys.items():
    if any(v in w for w in spellings):rawhits[k].append([N,w.decode('latin1'),c,hashlib.sha256(line+b'\n').hexdigest()])
assert not tail and (N,mass,hh.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
o={}
for k,v in keys.items():
 crows=[[w,c] for w,c in converted.items() if v in n(w)]
 o[k]={'filter':v,'raw_count':sum(x[2] for x in rawhits[k]),'raw_exact':rawhits[k],
       'approved_count':sum(c for w,c in crows),'approved_exact':crows}
ok=[k for k,v in converted.items() if cnt[k]==v]
diff=[(k,v,cnt[k]) for k,v in converted.items() if cnt[k]!=v]
print(json.dumps({'matched_approved_orthographic_counts':len(ok),'inferred_denominator':DN,'controls':[(k,converted[k],cnt[k]) for k in list(converted)[:30]],
 'approved_rows':len(converted),'nonmatch_top_30':diff[:30], 'approved_counts_above_original_count':sum(v>nr for _,v,nr in diff),
 'raw_total':mass,'raw_rows':N,'same_edition_requires_review':True,'targets':o},sort_keys=True,ensure_ascii=False,indent=2))
