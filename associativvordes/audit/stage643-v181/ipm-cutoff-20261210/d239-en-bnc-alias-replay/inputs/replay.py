"""Reopen authenticated native BNC, approved list, and frozen complete EN lexicon; no application."""
import gzip, hashlib, json, lzma, math, re, sqlite3, sys, unicodedata
from collections import Counter, defaultdict
from decimal import Decimal as Dec, ROUND_CEILING
from pathlib import Path
from targets import T
ROOT,DB=map(Path,sys.argv[1:]); FREQ="en/bnc-clean2.lemmatized_spacy_ipm6.json"
rawdir=ROOT/'interal643-recovery-input/bnc-agent'
inputs={
'native':(rawdir/'bnc-doc.num.xz','c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'),
'approved':(ROOT/'interal641/repo/associativvordes/frequency lists'/FREQ,'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'),
'lookup':(rawdir/'en_lookup.gz','8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'),
'dictionary':(ROOT/'interal641/kaikki/en.gz','4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'),
'base':(DB,'bd89dc4bf231fb7fa9d9add06c4bbd55ab3a60c88bc2d9997018255c92ae5af4')}
def fileh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert all(fileh(p)==h for p,h in inputs.values())
def norm(s):return unicodedata.normalize('NFC',s).casefold().replace('‐','-').replace('‑','-')
def normstem(s):return re.sub(r'[\s-]','',norm(s))
c=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def query(t,w):return c.execute('SELECT lexeme_id,ipm_lower,ipm_upper FROM '+t+' WHERE word=? AND source_id=? ORDER BY lexeme_id',(w,FREQ)).fetchall()
targets={}
for w,p in T.items():
 eligible=[x for x in query('ipm_lexeme_source',w) if x[2] is None]
 assert eligible,w
 targets[w]=(re.compile(p),eligible)
patterns={w:p for w,(p,l) in targets.items()}
heads=defaultdict(list)
aliases=defaultdict(set)
forms=defaultdict(set)
# Exact word / positively documented variant link. Lower priority unrelated pages aren't parsed.
rawpatt=re.compile(rb'"word":\s*"([^"]+)"')
wanted=set(T)
# Explicit orthographic variants must themselves be included for own forms.
for fn in ['aliases-reviewed.json']:
 wanted.update(x for a in json.loads(Path(__file__).with_name(fn).read_text()).values() for x in a)
with gzip.open(inputs['dictionary'][0],'rb') as f:
 n=0
 for n,l in enumerate(f,1):
  m=rawpatt.search(l)
  if not m:continue
  if m[1].decode().casefold() not in wanted:continue
  d=json.loads(l)
  if d.get('lang_code')!='en':continue
  word=norm(d['word'])
  if word not in wanted:continue
  ff={q['form'] for q in d.get('forms',[]) if q.get('form') and not set(q.get('tags',[]))&{'canonical','romanization'}}
  aa={v['word'] for s in d.get('senses',[]) for k in ('alt_of','form_of') for v in s.get(k,[]) if v.get('word')}
  for w,p in patterns.items():
   if word!=w and word not in json.loads(Path(__file__).with_name('aliases-reviewed.json').read_text()).get(w,[]):continue
   heads[w].append({'line':n,'sha256':hashlib.sha256(l.rstrip(b'\n')).hexdigest(),'word':word,'pos':d['pos'],'forms':sorted(ff),'aliases_or_base':sorted(aa)})
   forms[w].update(ff);forms[w].add(word);aliases[w].update(aa)
assert n==1499161,n
with gzip.open(inputs['lookup'][0],'rt') as f: lookup=json.load(f)
matcher=re.compile('|'.join(sorted({p.pattern for p in patterns.values()})))
# Include every original wordform containing the broad stem and every lookup-linked contributor.
# Unrelated matches enlarge the upper bound. Unknown homographs are NOT assigned as frequency.
hit=Counter(); last='';keep=False; docrows=0
with lzma.open(inputs['native'][0],'rt') as f:
 for l in f:
  docrows+=1
  tok,num,_=l.split()
  if tok!=last:
   keep=bool(matcher.search(normstem(tok)) or matcher.search(normstem(lookup.get(tok,tok))))
   last=tok
  if keep:hit[tok]+=int(num)
with inputs['approved'][0].open() as f:
 ap={w:(int(i),ipm) for i,obj in json.load(f,parse_float=Dec).items() for w,ipm in obj.items()}
def sf(a):return 100.0 if a is None else min(100.0,100*math.log1p(a)/math.log(301))
out=[];holds=[]
for w,(p,ids) in targets.items():
 pattern=lambda s:bool(p.search(normstem(s)))
 checked=[z for z in heads[w] if z['word']==w]
 # Missing own head, an uncovered orthographic form, or no positive native evidence stays unchanged.
 issues=[]
 if not checked:issues.append('frozen_head_missing')
 uncovered=sorted({v for v in forms[w]|aliases[w] if not pattern(v)})
 if uncovered:issues.append('documented_form_outside_envelope')
 source_matches={s:n for s,n in sorted(hit.items()) if pattern(s) or pattern(lookup.get(s,s))}
 exact_count=sum(n for s,n in source_matches.items() if norm(s) in {w}|set(json.loads(Path(__file__).with_name('aliases-reviewed.json').read_text()).get(w,[])))
 if not exact_count:issues.append('no_positive_exact_native_count')
 if issues:
  holds.append({'word':w,'issues':issues,'uncovered':uncovered,'positive_exact_count':exact_count,'dictionary_rows':heads[w]})
  continue
 # Deliberately SUM both envelopes, not max: approved entries can amplify this cap, never undercut it.
 # Including all base aliases even if broader (for pluralia tantum etc.) only loosens approved enclosure.
 approved={s:[i,str(ipm)] for s,(i,ipm) in ap.items() if pattern(s) or s in forms[w] or s in aliases[w]}
 native_n=sum(source_matches.values())
 cap=(Dec(native_n)*1_000_000/95796123+sum(Dec(v[1]) for v in approved.values())).quantize(Dec('.000001'),rounding=ROUND_CEILING)
 for lid,lo,_ in ids:
  assert all(not c.execute('select 1 from '+tab+' where lexeme_id=? and source_id=?',(lid,FREQ)).fetchone() for tab in ('stage643_en_bnc_envelopes_d226','stage643_bnc_canonical_envelopes_d233'))
  prior=json.loads(c.execute('SELECT payload FROM ipm_lexeme WHERE id=?',(lid,)).fetchone()[0])
  sources=prior['IPM']
  assert sources[FREQ]==[lo,None]
  cat=prior['categories']
  assert set(cat)=={'normative','subtitles','web'} and cat['normative']['mean_IPM']==[lo,None]
  Fpre=sum(v['weight']*v['F'][1] for v in cat.values())
  assert math.isclose(Fpre,prior['source_F'][1],abs_tol=1e-10)
  U=cat['normative']['weight']*sf(float(cap))+sum(v['weight']*v['F'][1] for k,v in cat.items() if k!='normative')
  if U>=prior['F'][1]:continue
  new=math.ceil(U*1e9)/1e9
  out.append(dict(lexeme_id=lid,word=w,pattern=p.pattern,source=FREQ,IPM=[lo,str(cap)],lexical_point_IPM=None,sense_IPM_certified=False,positive_exact_count=exact_count,native_envelope_count=native_n,native_wordforms=source_matches,approved_conservative_envelope=approved,old_F=prior['F'],proposed_F=[prior['F'][0],new],dictionary_rows=heads[w],other_categories_unchanged=True,source_before=sources))
print(json.dumps(dict(schema='stage643-en-native-disjoint-lexical-envelopes/1',pins={k:v[1] for k,v in inputs.items()},normalizer=95796123,native_document_rows=docrows,dictionary_rows=n,whole_word_positive=True,rank_claimed=False,DB_writes=0,rows=out,holds=holds),sort_keys=True,ensure_ascii=False,indent=2))
