import argparse,base64,collections as C,gzip,hashlib,io,json,math,sqlite3,tarfile,unicodedata,zipfile
from pathlib import Path
from urllib.parse import urlparse,unquote
from decimal import Decimal
SID="es/es_wordlist.lemmatized_stanza_ipm6.json"
BASE="dce7d85e5d8182c8a2c5dbb0df4dcfb178f2629dd9a8e088db8aed559ab0490f"
APP="dadd74f3d1f788a594ba92d304445f1ee0ddec1b04f0cdd882f4cdda7afa95e2"
RAW="505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d"
DEN=972972054
POS={"noun","verb","adj","adv","name","pron","num","prep","conj","intj","det","particle"}
PINS={"es":"206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1","en":"5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291"}
ARTIFACTS={16007615658:"608e1bed0008cebb45e2f34d8eaac6adae6071740b13e64c875034b3c89bab0e",16007895540:"5fefc39d99363f41211535d6e40d6fa8e8e58881475080737e99a7ba1c982efe",15887999011:"34a2a4a4ca3e3d1a252a531c4ec6d74f75513af2e142d6f093d2cc49867ed20b",15888429424:"f0a387358d673d32223a02997357e770a69aa2b1a43915b63f3a72d92835bceb"}
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def alpha(w):return isinstance(w,str) and w.isalpha()
def bkey(w):return "".join(x for x in unicodedata.normalize("NFD",w.casefold()) if unicodedata.category(x)!="Mn")
def key(w):return unicodedata.normalize('NFC',w.strip().lower())
def norm(w):return unicodedata.normalize('NFC',w.strip())
def is_alt(s):return bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'})
def lexical(d):return bool(d.get('senses')) and all(not is_alt(s) and (s.get('glosses') or s.get('raw_glosses')) for s in d['senses']) and not set(d.get('tags',[]))&{'form-of','alt-of'}
def plain_form(s):return isinstance(s,str) and s.isalpha()
def forms(d):return {norm(z['form']) for z in d.get('forms',[]) if plain_form(z.get('form')) and not set(z.get('tags',[]))&{'romanization','table-tags','class','canonical','auxiliary','abbreviation','inflection-template','alternative','alternative-form','archaic','obsolete'}}
def authority(l,w,m):
 """Existing exact authoritative head locator; no new membership inference."""
 if m.get('authority')!='exact_confirmed_archive_scope' or m.get('word')!=w or not m.get('gloss'):return False
 hosts={'en':{'www.merriam-webster.com':'/dictionary/','www.oxfordlearnersdictionaries.com':'/definition/english/','www.etymonline.com':'/word/','www.dictionary.com':'/browse/'},'de':{'www.duden.de':'/rechtschreibung/'},'fr':{'www.cnrtl.fr':('/definition/','/etymologie/'),'usito.usherbrooke.ca':'/définitions/'},'es':{'dle.rae.es':'/'},'it':{'www.treccani.it':'/vocabolario/'}}[l]
 urls=[q.get('source') for q in m.get('evidence_locators',[]) if isinstance(q,dict)];s=m.get('source');
 if isinstance(s,dict):urls += [s.get('publisher')]+s.get('publishers',[])
 for x in urls:
  if not isinstance(x,str):continue
  u=urlparse(x);pre=hosts.get(u.netloc);p=unquote(u.path);pre=(pre,) if isinstance(pre,str) else pre
  if u.scheme=='https' and pre and any(p.startswith(a) for a in pre) and p.rstrip('/').rsplit('/',1)[-1]==w:return True
 return False

def head_for(l,w,ms,h):
 editions={l,'en'};by=h.get((l,key(w)),{});choices={}
 for ed in editions:
  rs=[r for r in by.get(ed,{}).values() if r['d']['word']==w and r['d']['pos'] in POS and lexical(r['d'])]
  # At most one record per lexical POS in each edition; other POS may be
  # disambiguated by an exact archived sense or POS match, never by inference.
  choices[ed]=C.defaultdict(list)
  for r in rs:choices[ed][r['d']['pos']].append(r)
 ps=set.intersection(*(set(choices[ed]) for ed in editions)) if editions else set()
 if not ms:return None
 for m in ms:
  p=m.get('pos');g=norm(str(m.get('gloss','')));j=canon(m);matches=set()
  for ed in editions:
   for pos,rs in choices[ed].items():
    for r in rs:
     d=r['d'];gl={norm(t) for s in d['senses'] for t in s.get('glosses',[])+s.get('raw_glosses',[])}
     if r['sha'] in j or g in gl:matches.add(pos)
  if p in POS:matches=matches&{p} if matches else ({p} if authority(l,w,m) else set())
  if not matches and authority(l,w,m) and all(sum(len(v) for v in choices[e].values())==1 for e in editions):matches=ps
  ps &= matches
 if len(ps)!=1:return None
 pos=next(iter(ps));rs={ed:choices[ed][pos] for ed in editions}
 if any(len(v)!=1 for v in rs.values()):return None
 rs={ed:v[0] for ed,v in rs.items()}
 if not any(r['d'].get('etymology_text') or r['d'].get('etymology_texts') for r in rs.values()):return None
 # Same POS but alternative same-spelling lexical head blocks the identity.
 for ed in editions:
  if any(r['d']['word']==w and r['d']['pos']==pos and lexical(r['d']) and r['sha']!=rs[ed]['sha'] for r in by.get(ed,{}).values()):return None
 return pos,rs

def inflections(d):
 if not lexical(d) or d['pos'] not in {'noun','adj','adv'} or not alpha(d['word']):return None
 # Only modern alphabetical inflections, with explicit grammatical tags.
 # Any other listed form (including alternative spellings, irregular or
 # unclear forms) prevents this bounded-inventory inference.
 inf=set();tags=set();allowed={'plural','feminine','masculine','singular','neuter','common-gender'}
 for x in d.get('forms',[]):
  t=set(x.get('tags',[]));w=x.get('form')
  if t=={'canonical'} and w==d['word']:continue
  if not isinstance(w,str) or not alpha(w) or not t or not t<=allowed:return None
  inf.add(w);tags.update(t)
 if d['pos']=='adv':
  if inf:return None
 else:
  if 'plural' not in tags:return None
  if d['pos']=='adj' and d['word'].endswith('o') and 'feminine' not in tags:return None
 return inf|{d['word']}


def candidates(con,root):
 lex={i:(w,lo,hi,pt) for i,w,lo,hi,pt in con.execute("select lexeme_id,word,ipm_lower,ipm_upper,lexical_point_ipm from ipm_lexeme_source where source_id=?",(SID,))}
 groups=C.defaultdict(set);ms=C.defaultdict(list)
 for i,(w,*_) in lex.items():groups[key(w)].add(i)
 for i,mp in con.execute("select distinct m.lexeme_id,m.payload from membership m join binding b on m.id=b.membership_id"):
  if i in lex:ms[i].append(json.loads(mp))
 wanted={key(w) for i,(w,lo,hi,pt) in lex.items() if hi is None and alpha(w) and len(groups[key(w)])==1 and ms[i]}
 h=C.defaultdict(lambda:C.defaultdict(dict));direct=set()
 for aid,pin in ARTIFACTS.items():
  with zipfile.ZipFile(root/f"github-actions-artifact-{aid}.zip") as z:
   r=json.loads(z.read("receipt.json"));ed=r["edition"];data=gzip.decompress(z.read("records.jsonl.gz"))
   assert hashlib.sha256(data).hexdigest()==r["record_output_sha256"]==pin
   assert r["source_sha256"]==PINS[ed] and r.get("prior_pin_match",r.get("original_pin_match"))
   for row in data.splitlines():
    x=json.loads(row)
    if x["language"]!="es" or key(x["word"]) not in wanted:continue
    b=base64.b64decode(x["raw_base64"],validate=True);dig=hashlib.sha256(b).hexdigest();assert dig==x["raw_sha256"];d=json.loads(b);assert d["word"]==x["word"] and d["lang_code"]=="es"
    if x.get("normalized_direct") or x.get("exact_target_head"):direct.add((ed,x["word"]))
    h["es",key(d["word"])][ed][dig]=dict(d=d,edition=ed,sha=dig,line=x["line"],source_sha256=r["source_sha256"],forms=forms(d),direct=True,artifact=aid)
 stats=C.Counter();jobs={}
 for i,(w,lo,hi,pt) in lex.items():
  if hi is not None:continue
  if key(w) not in wanted or len(groups[key(w)])!=1:stats["ineligible"]+=1;continue
  hd=head_for("es",w,ms[i],h)
  if hd is None:stats["unresolved_head"]+=1;continue
  pos,hs=hd;par=[inflections(x["d"]) for x in hs.values()]
  if any(x is None for x in par) or any(x!=par[0] for x in par):stats["nonconcordant_paradigm"]+=1;continue
  if not all((e,w) in direct for e in ("en","es")):stats["incomplete_direct_target"]+=1;continue
  jobs[i]=dict(lexeme=i,word=w,prior_IPM=[lo,hi],pos=pos,forms=sorted(par[0]),head={ed:{"raw_sha256":x["sha"],"line":x["line"],"source_sha256":x["source_sha256"],"word":w,"pos":pos,"forms":x["d"].get("forms",[]),"artifact":x["artifact"]} for ed,x in hs.items()})
 return jobs,dict(stats)
def calculate(con,root,approved_rows,jobs,manifest):
 spec=manifest[SID];assert spec["sha256"]==RAW and spec["adapted_sha256"]==APP
 rr=C.defaultdict(list);want={bkey(f) for j in jobs.values() for f in j["forms"]}
 with zipfile.ZipFile(root/f"github-actions-artifact-{spec['artifact']}.zip") as z:raw=z.read(spec["member"])
 assert hashlib.sha256(raw).hexdigest()==RAW
 with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:data=json.load(t.extractfile("es_wordlist.json"))
 assert (len(data),sum(data.values()))==(2976458,1030901626)
 for w,n in data.items():
  k=bkey(w)
  if k in want:rr[k].append([w,n])
 ab=C.defaultdict(list)
 for rank,w,v in approved_rows:ab[bkey(w)].append([rank,w,v])
 patch=[]
 for i,q in sorted(jobs.items()):
  keys=sorted({bkey(f) for f in q["forms"]});rawrows=sorted(x for k in keys for x in rr[k]);aprows=sorted(x for k in keys for x in ab[k])
  cap=(sum((n*10**12+DEN-1)//DEN for w,n in rawrows)+sum(math.ceil(v*1e6) for rank,w,v in aprows)+len(q["forms"])*((100*10**12+DEN-1)//DEN))/1e6
  lo,hi=q["prior_IPM"]
  if cap<lo:continue
  oldst=con.execute("select state from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,SID)).fetchone()[0]
  patch.append(dict(lexeme=i,source=SID,language="es",word=q["word"],prior=[lo,None,None,oldst],new=[lo,cap,None],state="native_slr_concordant_paradigm_upper",approved_sha256=APP,original_sha256=RAW,revision="slr-paradigm-envelope-v1",proof={**q,"keys":keys,"raw_rows":rawrows,"approved_rows":aprows,"denominator":DEN,"sense_IPM_certified":False,"scope":"conditional concordant modern inflectional inventory and complete original SLR21 wordform mass; raw+approved+cutoff envelope; no contextual POS/sense"}))
 return patch
def read_approved(p,jobs):
 assert sha(p)==APP
 data=json.loads(p.read_bytes());assert len(data)==64322
 want={bkey(w) for x in jobs.values() for w in x["forms"]}
 return [[rank,w,v] for rank,row in data.items() for w,v in row.items() if bkey(w) in want]
def run(base,root,approved,manifest,out):
 assert sha(base)==BASE
 con=sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
 jobs,stats=candidates(con,root)
 patch=calculate(con,root,read_approved(approved,jobs),jobs,json.loads(manifest.read_text()))
 with (out/"bounds.jsonl.gz").open("wb") as f,gzip.GzipFile(fileobj=f,mode="wb",mtime=0,filename="") as g:
  for row in patch:g.write((canon(row)+"\n").encode())
 print(dict(stats,corrected=len(patch)),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("base","root","approved","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
 a=p.parse_args();run(a.base,a.root,a.approved,a.manifest,a.out)
