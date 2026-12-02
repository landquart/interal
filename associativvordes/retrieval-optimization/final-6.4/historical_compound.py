#!/usr/bin/env python3
"""Source-bound historical headword, root-token and compound paradigm candidates.
No reference words or labels. One explicit dictionary-link hop is a separate candidate
mechanism, not a proof of genealogy. Prefixes are removed only from documented historical
compound forms, never from normative query elements. All raw locators are preserved.
"""
import collections as C,gzip,bz2,zipfile,sqlite3,hashlib,json,pathlib as P,sys,time,unicodedata as U,re
from functools import lru_cache
R=P.Path(sys.argv[1]);O=R/'64_resume';D=O/'result';A=O/'unresolved-final';OUT=O/'compound';OUT.mkdir(exist_ok=True);T=time.monotonic()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def nfc(w):return U.normalize('NFC',w)
@lru_cache(maxsize=250000)
def norm(w):return nfc(''.join(c for c in U.normalize('NFD',w.casefold().strip()) if not U.combining(c)))
def latin(w):return norm(w).replace('j','i').replace('v','u')
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']));CROSS={'a':['а'],'b':['б'],'c':['к','ц'],'d':['д'],'e':['е','э'],'f':['ф'],'g':['г'],'i':['и'],'j':['й'],'k':['к'],'l':['л'],'m':['м'],'n':['н'],'o':['о'],'p':['п'],'r':['р'],'s':['с','з'],'t':['т'],'u':['у'],'v':['в'],'x':['кс'],'z':['з']}
def cross(w):
 p=['']
 for c in w:
  if c not in CROSS:return []
  p=[a+b for a in p for b in CROSS[c]]
 return p
def modern(l,w):return norm(''.join(RU.get(c,c) for c in w.lower())) if l=='ru' else norm(w)
LANG={'en','de','fr','es','it','ru'};HIST={'la','grc'};HL={'латинский':'la','латинский язык':'la','latein':'la','древнегреческий':'grc','древнегреческий язык':'grc','altgriechisch':'grc'}
def hkey(l,w):return latin(w) if l=='la' else norm(w)
# Etymological root tokens explicitly written in the source, not generated from substrings.
ROOT=re.compile(r'(?<!\w)\*([^\s«»„“"()\[\],;:/]+)');ORIGIN=re.compile(r'происходит от|\bиз\b|\bот\b|восходит|образован|производн|entlehnt|ableitung|abgeleitet|gebildet|zusammensetz|erbwort|zurückführ|stammt|\bvon\b',re.I)
END={'verb':('eo','io','o','or','are','ere','ire','ari','eri','iri','i'),'noun':('us','um','is','es','a','o','u','e'),'adj':('us','um','is','es','a','e')}
def stemforms(a):
 # Morphological alternatives only from source POS/head and explicitly tagged source forms.
 w=a['word'];pos=a.get('pos');s=norm(w);out=[]
 if a['lang_code']=='la' and s.isalpha():
  for end in END.get(pos,()):
   if s.endswith(end) and len(s)>len(end):out.append((s[:-len(end)],'head_POS_ending',None,None))
 for i,f in enumerate(a.get('forms',[])):
  if not isinstance(f,dict) or not isinstance(f.get('form'),str):continue
  tags=set(f.get('tags',[]));w=norm(f['form'].split(',',1)[0].strip())
  if not w.isalpha():continue
  if 'supine-i' in tags and w.endswith('um'):out.append((w[:-2],'supine-i',i,f))
  elif 'supine-ii' in tags and w.endswith('u'):out.append((w[:-1],'supine-ii',i,f))
  elif {'participle','perfect','passive'}<=tags and w.endswith('us'):out.append((w[:-2],'perfect-passive-participle',i,f))
  elif {'infinitive','present','active'}<=tags:
   for e in ('are','ere','ire'):
    if w.endswith(e) and len(w)>len(e):out.append((w[:-len(e)],'present-active-infinitive',i,f))
  elif 'romanization' in tags or 'transliteration' in tags:out.append((w,'source-romanization',i,f))
 return out
def texts(a):
 x=a.get('etymology_texts',[]);x=[x] if isinstance(x,str) else x or []
 if isinstance(a.get('etymology_text'),str) and a['etymology_text'] not in x:x=[*x,a['etymology_text']]
 return [v for v in x if isinstance(v,str) and ORIGIN.search(v) and not re.fullmatch(r'\s*(?:Происходит от|От|Из)?\s*\?+[.\s]*',v,re.I)]
base=D/'family-routes64-v2.sqlite';need(sha(base)=='dad466e34c233168d143558782bd8702c07c3aa34c5fddc70104dac2c26aaf91','seed pin');d=sqlite3.connect(ro(base),uri=True);qs=[r[0] for r in d.execute('select id from query order by id')];Q={q:1<<i for i,q in enumerate(qs)};query=C.defaultdict(int);qualified=C.defaultdict(int);lit=C.defaultdict(int)
for q,l,w,ch in d.execute('select query,language,form,channel from seed'):
 if not w:continue
 if not l and w.isalpha() and ch=='literal_query':query[latin(w)]|=Q[q];lit[norm(w)]|=Q[q]
 if l in HIST:qualified[l,hkey(l,w)]|=Q[q]
 if not l and ch in ('registered_origin','prior_alignment','reviewed_ancestor') and w.isalpha():query[latin(w)]|=Q[q]
d.close();need(len(Q)==189,'queries')
H=A/'historical-articles.jsonl.gz';ar=json.loads((A/'receipt.json').read_text());need(sha(H)==ar['historical_inventory_sha256'],'historical inventory lock');records=[];keys=C.defaultdict(list);initial={};forms_by={};anchor_reasons={};links_by={}
# All historic source articles; no archive word used as a seed.
for row in map(json.loads,gzip.open(H,'rt',encoding='utf8')):
 a=row['article'];l=a['lang_code'];w=a.get('word');p=a.get('pos');
 if not isinstance(w,str) or not w:continue
 i=len(records);records.append(row);keys[l,hkey(l,w)].append(i);sf=stemforms(a);forms_by[i]=sf;tx=texts(a);m=qualified.get((l,hkey(l,w)),0);reasons=[]
 if l=='la':
  v=query.get(latin(w),0)
  if v:m|=v;reasons.append(['exact_historical_lemma',w,hex(v)])
  for s,rule,slot,form in sf:
   v=query.get(latin(s),0)
   if v:m|=v;reasons.append([rule,s,slot,hex(v)])
 else:
  for s,rule,slot,form in sf:
   if rule=='source-romanization':
    v=query.get(latin(s),0)
    if v:m|=v;reasons.append([rule,s,slot,hex(v)])
 for j,t in enumerate(tx):
  for token in ROOT.findall(t):
   k=latin(token.strip('-.!?'));v=query.get(k,0)
   if v:m|=v;reasons.append(['explicit_root_token',j,token,hex(v)])
 if m:initial[i]=m;anchor_reasons[i]=reasons
 links_by[i]=a.get('etymology_links',[]) if tx else []
# Full exact source forms as keys, not guessed donor forms. A lexical page key may have multiple articles; preserve ambiguity.
for i,r in enumerate(records):
 a=r['article'];l=a['lang_code']
 for f in a.get('forms',[]):
  if isinstance(f,dict) and isinstance(f.get('form'),str) and ({'infinitive','present','active'}<=set(f.get('tags',[])) or 'supine-i' in f.get('tags',[])):
   keys[l,hkey(l,f['form'].split(',',1)[0])].append(i)
# Derivational source link evidence, only exact historical lexical targets. For untyped links require exact unique historical spelling and no cross-script guess.
related=C.defaultdict(int);ev=[];prefix_records=C.defaultdict(list)
for i,row in enumerate(records):
 a=row['article'];l=a['lang_code'];w=a['word'];tx=texts(a)
 if not tx:continue
 pref=[];matched=[]
 for slot,v in enumerate(links_by[i]):
  if not isinstance(v,list) or len(v)!=2 or not all(isinstance(s,str) for s in v):continue
  surface,target=v;page,_,frag=target.partition('#');mm=re.search(r'\(([^()]*)\)\s*$',frag);dl=HL.get(norm(mm.group(1) if mm else frag));
  if surface.endswith('-') and norm(surface[:-1]).isalpha():pref.append((slot,norm(surface[:-1]),v))
  if dl:
   ids=set(keys.get((dl,hkey(dl,page)),()))|set(keys.get((dl,hkey(dl,surface)),()))
  else:
   # Non-language-tagged links may refer to a lexical page or a translation; only
   # same-script, exact historical keys, and an unambiguous lexical target.
   ids=set(keys.get((l,hkey(l,page)),()))|set(keys.get((l,hkey(l,surface)),()))
   if len({hkey(l,records[j]['article']['word']) for j in ids})!=1:ids=set()
  ids.discard(i)
  if ids:matched.append((slot,v,dl,ids))
 for slot,v,dl,ids in matched:
  donor=0
  for j in ids:donor|=initial.get(j,0)
  if donor:
   related[i]|=donor;ev.append(dict(source=i,locator=[row['edition'],row['line'],row['raw_sha256']],link_slot=slot,link=v,link_language=dl,targets=sorted(ids),mask=hex(donor),orientation='historical_link_to_anchor_candidate'))
   # Prefixes must be explicitly present in an origin/compound description and in the actual source form.
   if pref and any('+' in t or re.search('präfix|пристав|zusammensetz|состоит',t,re.I) for t in tx):
    for pp in pref:prefix_records[i].append((pp,donor,slot,v))
# Build source-qualified historical form anchors and candidate stems, raw lexical locators intact.
heads=C.defaultdict(int);stems=C.defaultdict(int);counts=C.Counter();seen={}
with (OUT/'historical-anchor-evidence.jsonl').open('w',encoding='utf8') as f:
 for i,m in sorted((i,initial.get(i,0)|related.get(i,0)) for i in set(initial)|set(related)):
  row=records[i];a=row['article'];l,w=a['lang_code'],a['word'];heads[l,hkey(l,w)]|=m;counts['historical_articles']+=1
  f.write(js(dict(node=i,edition=row['edition'],line=row['line'],raw_sha256=row['raw_sha256'],language=l,word=w,mask=hex(m),initial=hex(initial.get(i,0)),linked=hex(related.get(i,0)),initial_reasons=anchor_reasons.get(i,[])))+'\n')
  for s,rule,slot,form in forms_by[i]:
   # Tagged paradigms are the basis for new formal variants; POS reduction alone is only allowed on a documented compound.
   if rule!='head_POS_ending':
    stems[s]|=m;f.write(js(dict(node=i,rule=rule,slot=slot,source_form=form,stem=s,mask=hex(m)))+'\n');counts['tagged_forms']+=1
   for (ps,prefix,praw),pm,ds,draw in prefix_records[i]:
    if s.startswith(prefix) and len(s)>len(prefix):
     stem=s[len(prefix):];stems[stem]|=pm;counts['compound_stems']+=1
     f.write(js(dict(node=i,rule='documented_prefix_plus_source_form',prefix_slot=ps,prefix=praw,donor_slot=ds,donor=draw,form_rule=rule,form_slot=slot,source_form=form,source_stem=s,stem=stem,mask=hex(pm)))+'\n')
  for f1 in a.get('forms',[]):
   if isinstance(f1,dict) and isinstance(f1.get('form'),str) and ({'infinitive','present','active'}<=set(f1.get('tags',[])) or 'supine-i' in f1.get('tags',[])):heads[l,hkey(l,f1['form'].split(',',1)[0])]|=m
 for e in ev:f.write(js(dict(relation=e))+'\n')
print('HISTORICAL',len(records),len(initial),len(related),len(heads),len(stems),js(counts),flush=True)
# No minimum length or top-k applied. Match only source-tagged or explicit compound alternatives.
trie={};rt={}
def add(t,w,m):
 if not w:return
 for c in w:t=t.setdefault(c,{})
 t['']=t.get('',0)|m
def find(t,w):
 m=0
 for i in range(len(w)):
  v=t
  for c in w[i:]:
   v=v.get(c)
   if v is None:break
   m|=v.get('',0)
 return m
for w,m in stems.items():
 for v in {w,w.replace('i','j'),w.replace('j','i')}:
  add(trie,v,m)
  for x in cross(v):add(rt,x,m)
@lru_cache(maxsize=250000)
def formal(l,w):return find(trie,modern(l,w))|(find(rt,w.lower()) if l=='ru' else 0)
# Typed historical donor link or exact historical form candidate; keep typed and untyped provenance explicit.
# Direct root token in actual source text is separately retained, never treated as etymological proof of the modern lemma.
props=C.defaultdict(lambda:[0]*4);DLOCK={'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153),'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018)};dcounts={}
with gzip.open(OUT/'dictionary-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 for ed,(pin,n) in DLOCK.items():
  path=O/'paradigm'/(ed+'.gz');need(sha(path)==pin,'dictionary lock');ct=C.Counter()
  for line,b in enumerate(gzip.open(path,'rb'),1):
   a=json.loads(b);l=a.get('lang_code');word=a.get('word')
   if l not in LANG or not isinstance(word,str) or not word:continue
   w=nfc(word);m=formal(l,w);h=0;roots=0;matches=[];root_matches=[]
   for slot,v in enumerate(a.get('etymology_links',[])):
    if not isinstance(v,list) or len(v)!=2 or not all(isinstance(s,str) for s in v):continue
    surface,target=v;page,_,frag=target.partition('#');mm=re.search(r'\(([^()]*)\)\s*$',frag);dl=HL.get(norm(mm.group(1) if mm else frag));x=0
    for hl in ([dl] if dl else HIST):x|=heads.get((hl,hkey(hl,page)),0)|heads.get((hl,hkey(hl,surface)),0)
    if x:h|=x;matches.append([slot,v,dl,hex(x)])
   for slot,t in enumerate(texts(a)):
    for token in ROOT.findall(t):
     x=query.get(latin(token.strip('-.!?')),0)
     if x:roots|=x;root_matches.append([slot,token,hex(x)])
   if m or h or roots:
    p=props[l,w];p[0]|=m;p[1]|=h;p[2]|=roots;ct['routed_articles']+=1;log.write(js(dict(edition=ed,line=line,raw_sha256=hashlib.sha256(b).hexdigest(),language=l,word=w,pos=a.get('pos'),stem=hex(m),historical_link=hex(h),root_token=hex(roots),link_slots=matches,root_tokens=root_matches))+'\n')
  need(line==n,'dictionary census');dcounts[ed]=dict(ct);print('DICTIONARY',ed,js(ct),flush=True)
# Apply exact newly documented historical stems to full native/GLeMM spelling inventories, still proposal-only.
arc=R/'Interal_locked_etymdb_vasmer.zip';need(sha(arc)=='fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','native lock')
with zipfile.ZipFile(arc) as z,gzip.open(OUT/'native-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as f:
 for line,b in enumerate(z.open('etymdb_values.csv'),1):
  x=b.rstrip(b'\r\n').decode().split('\t');i,l,w=int(x[0]),x[1],nfc(x[3]);
  if l in LANG and (m:=formal(l,w)):props[l,w][0]|=m;f.write(js(dict(node=i,line=line,language=l,word=w,stem=hex(m)))+'\n')
 need(line==1885106,'native census')
arc=R/'GLeMM-2.0-39502017(4).zip';need(sha(arc)=='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40','glemm lock');L={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'};n=0
with zipfile.ZipFile(arc) as z,gzip.open(OUT/'glemm-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as f:
 for a in sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']):
  l=L[a['language']];b=z.read(a['path']);need(hashlib.sha256(b).hexdigest()==a['sha256'],'source pin');del b
  with z.open(a['path']) as raw,bz2.BZ2File(raw) as stream:
   h=stream.readline().rstrip(b'\r\n').split(b'\t');need(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'schema')
   for line,b in enumerate(stream,2):
    n+=1;x=b.rstrip(b'\r\n').decode().split('\t');need(len(x)==len(h),'row width');w,v,s=nfc(x[0]),nfc(x[2]),nfc(x[4]);m=formal(l,w)|formal(l,v)|formal(l,s)
    if m:
     for word in (w,v):
      if word:props[l,word][3]|=m
     f.write(js(dict(source=a['id'],line=line,raw_sha256=hashlib.sha256(b).hexdigest(),language=l,fields=x,mask=hex(m)))+'\n')
need(n==2802615,'GLeMM census');out=OUT/'proposals.jsonl.gz';ch=['historical_paradigm_extended','historical_explicit_link','explicit_source_root_token','glemm_historical_compound'];pc=C.Counter()
with gzip.open(out,'wt',encoding='utf8',compresslevel=1) as f:
 for (l,w),ms in sorted(props.items()):
  for k,m in zip(ch,ms):pc[k]+=m.bit_count()
  f.write(js(dict(language=l,word=w,masks=[hex(m) for m in ms]))+'\n')
r=dict(schema='stage64-historical-compound/1',source_inventory_sha256=sha(H),seed_sha256=sha(base),query_ids=qs,source_labels_opened=False,historical_articles=len(records),initial_anchors=len(initial),linked_anchors=len(related),stem_count=len(stems),headword_count=len(heads),historical_link_records=len(ev),source_counts=dcounts,grammatical_evidence_counts=dict(counts),channels=ch,channel_pairs=dict(pc),candidate_pairs=sum((x[0]|x[1]|x[2]|x[3]).bit_count() for x in props.values()),proposals_sha256=sha(out),source_lexemes_certified=0,production_changed=False,seconds=time.monotonic()-T)
(OUT/'receipt.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FINISHED',js(r),flush=True)
