"""Small exact-name English headword checks, versioned and non-merging."""
import argparse,csv,datetime,email.utils,hashlib,json,re,time,unicodedata,urllib.error,urllib.parse,urllib.request
from pathlib import Path
API='https://en.wiktionary.org/w/api.php'
UA='InteralEnglishLexicon/1.0 (bounded lexical review; https://github.com/landquart/interal)'
LANG=re.compile(r'^==\s*([^=]+?)\s*==[ \t]*$',re.M)
SUB=re.compile(r'^(={3,6})\s*([^=]+?)\s*\1[ \t]*$',re.M)
HEAD={'Noun':'NOUN','Verb':'VERB','Adjective':'ADJ','Adverb':'ADV','Proper noun':'PROPN','Preposition':'ADP','Determiner':'DET','Pronoun':'PRON','Particle':'PART','Interjection':'INTJ','Conjunction':'unresolved_conjunction','Numeral':'unresolved_number'}
EN_HEAD={'en-noun':'NOUN','en-proper noun':'PROPN','en-verb':'VERB','en-adj':'ADJ','en-adv':'ADV','en-prep':'ADP','en-det':'DET','en-pron':'PRON','en-intj':'INTJ','en-particle':'PART'}
HEAD_PARAM={'noun':'NOUN','verb':'VERB','adjective':'ADJ','adverb':'ADV','proper noun':'PROPN','preposition':'ADP','determiner':'DET','pronoun':'PRON','particle':'PART','interjection':'INTJ'}
ALIASES={'alt form','alt sp','altform','altsp','alternative spelling','alternative form','infl of','inflection of','en-simple past of','misspelling','eye dialect','misconstruction of','standard spelling of','pronunciation spelling of'}
NONHEAD=re.compile(r'\b(?:form of|spelling of|misspelling|typo of|eye dialect of)\b|^(?:plural|singular|past|present|comparative|superlative|third-person singular|first-person singular|second-person singular|en-past|en-ing form|en-third-person singular|infl|alternative form|alternative spelling|alt form|alt sp|altform|altsp|standard spelling|nonstandard spelling|obsolete spelling|archaic spelling|dated spelling|contraction|clipping|ellipsis)\s+of\b',re.I)
MARK=re.compile(r'^#(?![:*#])\s*(.+)$',re.M)
TEMPL=re.compile(r'{{\s*([^{}|\n]+?)(?:\|([^{}\n]*))?}}')
VERSION='interal-wiktionary-evidence-v1'
def nfc(s):return unicodedata.normalize('NFC',s)
def sh(b):return hashlib.sha256(b).hexdigest()
def chunks(items,n):
 batch=[];size=0
 for item in items:
  need=len(urllib.parse.quote_plus(item))+3
  if batch and (len(batch)>=n or size+need>5500):
   yield batch
   batch=[];size=0
  batch.append(item);size+=need
 if batch:yield batch
def retry_after(h,default):
 v=h.get('Retry-After','') if h else ''
 if v.isdigit():return max(default,int(v))
 try:return max(default,(email.utils.parsedate_to_datetime(v)-datetime.datetime.now(datetime.timezone.utc)).total_seconds())
 except (TypeError,ValueError,OverflowError):return default
def query(param):
 p=dict(action='query',prop='revisions',rvprop='ids|timestamp|content',rvslots='main',format='json',formatversion=2,maxlag=5,**param)
 uri=API+'?'+urllib.parse.urlencode(p)
 for i in range(4):
  try:
   with urllib.request.urlopen(urllib.request.Request(uri,headers={'User-Agent':UA,'Accept':'application/json'}),timeout=45) as f:
    b=f.read();delay=retry_after(f.headers,2**i)
   j=json.loads(b)
   if 'error' not in j:return j.get('query',{}),sh(b)
   if j['error'].get('code') in ('maxlag','ratelimited'):time.sleep(delay);continue
   raise RuntimeError(j['error'].get('code','Wikimedia API error'))
  except urllib.error.HTTPError as e:
   if e.code not in (429,500,502,503,504) or i==3:raise
   time.sleep(retry_after(e.headers,2**i))
  except urllib.error.URLError:
   if i==3:raise
   time.sleep(2**i)
 raise RuntimeError('Wikimedia maxlag retry limit')
def scan(body):
 sections=list(LANG.finditer(body));o=[]
 for i,lg in enumerate(sections):
  if lg.group(1).strip()!='English':continue
  content=body[lg.end():sections[i+1].start() if i+1<len(sections) else len(body)]
  matches=list(SUB.finditer(content))
  for j,m in enumerate(matches):
   label=m.group(2).strip()
   if label not in HEAD:continue
   part=content[m.end():matches[j+1].start() if j+1<len(matches) else len(content)]
   headpart=part.split('\n#',1)[0]; head=[]; form_head=False
   for match in TEMPL.finditer(headpart):
    name=match.group(1).strip().lower().replace('_',' '); a=(match.group(2) or '').split('|')
    if name in EN_HEAD:head.append(EN_HEAD[name])
    elif name.startswith('en-') and re.search(r'(?:form|plural|participle|inflection)\b',name):form_head=True
    elif name=='head' and len(a)>1 and a[0].strip()=='en':
     k=a[1].strip().lower()
     if k in HEAD_PARAM:head.append(HEAD_PARAM[k])
     if re.search(r'(?:form|plural|participle|inflection)',k):form_head=True
   senses=MARK.findall(part);lex=0; blocked=0; spell=0
   for p in senses:
    names=[x.group(1).strip().lower().replace('_',' ') for x in TEMPL.finditer(p)]
    # Only flag typed forms/aliases, not "slang"/"rare" labels or words mentioned in definitions.
    if any(n in ALIASES or NONHEAD.search(n) for n in names):
     blocked+=1
     if any('spelling' in n or 'misspelling' in n for n in names):spell+=1
    else:lex+=bool(p.strip())
   state='lexical' if (not form_head and HEAD[label] in head and lex) else 'form_or_variant_only' if (form_head or (blocked and not lex)) else 'insufficient_headword_metadata'
   o.append(dict(label=label,upos=HEAD[label],state=state,lexical_sense_lines=lex,nonlemma_sense_lines=blocked,spelling_sense_lines=spell))
 return o
def compact(p):
 r=(p.get('revisions') or [{}])[0]
 body=r.get('slots',{}).get('main',{}).get('content','')
 return dict(title=nfc(p.get('title','')),pageid=p.get('pageid'),revid=r.get('revid'),timestamp=r.get('timestamp'),missing=bool(p.get('missing',False)),redirect=bool(re.match(r'\s*#redirect\b',body,re.I)),sections=scan(body))
def tsv_input(path):
 z=set()
 for i,l in enumerate(path.read_text().splitlines(),1):
  if not l or l.startswith('#'):continue
  a=l.split('\t')
  if len(a)!=2:raise ValueError(f'line {i} expects lemma TAB UPOS')
  lemma=nfc(a[0].strip());pos=a[1].strip()
  if not lemma or len(lemma)>100 or re.search(r'[|:#\x00-\x1f]',lemma):raise ValueError(f'unsupported title line {i}')
  if pos not in set(HEAD.values())|{'AUX','CCONJ','SCONJ','NUM'}:raise ValueError(f'unsupported target UPOS line {i}')
  z.add((lemma,pos))
 return sorted(z)
def refresh(titles,max_titles,previous=None,progress=None,commit=None):
 out={}; batches=[]
 if progress and not previous:
  out.update(progress.get('titles',{}))
  batches.extend(progress.get('batches',[]))
 if previous:
  source=previous['by_title']; ids=sorted({str(source[t]['revid']) for t in titles if t in source and source[t].get('revid')})
  op='revids'
 else:
  already=set(progress.get('queried',[])) if progress else set()
  ids=[t for t in titles if t not in already]; op='titles'
 for b in chunks(ids,max_titles):
  raw,digest=query({op:'|'.join(b)})
  rows=[compact(p) for p in raw.get('pages',[])]
  for o in rows:
   if not o['title']:continue
   if previous and (o['title'] not in source or o['revid']!=source[o['title']]['revid']):raise ValueError('pinned exact title/revision pair not reproducible')
   out[o['title']]=o
  batches.append(dict(query=op,query_count=len(b),response_sha256=digest,normalizations=raw.get('normalized',[])))
  if progress is not None and not previous:
   progress['titles']=out
   progress['batches']=batches
   progress['queried']=sorted(set(progress.get('queried',[]))|set(b))
   if commit:commit(progress)
  time.sleep(0.5)
 if previous:
  for t in titles:
   if t in source and t not in out:
    if source[t].get('revid'):raise ValueError(f'pinned revision not retrieved:{t}')
    out[t]=source[t]
 return out,batches
def main():
 a=argparse.ArgumentParser()
 a.add_argument('input',type=Path);a.add_argument('--prefix',type=Path,required=True)
 a.add_argument('--batch',type=int,default=30);a.add_argument('--max-titles',type=int,default=400)
 a.add_argument('--replay',type=Path);a.add_argument('--case-review',action='store_true',help='Probe lowercase/initial-cap peers only for missing exact forms; never substitute these into accepted TSV.')
 r=a.parse_args(); pairs=tsv_input(r.input)
 if not 1<=r.batch<=50:raise SystemExit('batch supported 1–50')
 titles=sorted({l for l,_ in pairs})
 if r.max_titles>1000 or len(titles)>r.max_titles:raise SystemExit('bounded lookup: reduce input or set an explicit max <= 1000')
 prev=json.loads(r.replay.read_bytes()) if r.replay else None
 if prev and (prev.get('schema')!=VERSION or prev.get('input_sha256')!=sh(r.input.read_bytes())):raise SystemExit('replay expects exactly the original TSV')
 scanfold=prev.get('case_probed_titles',[]) if prev else []
 inputhash=sh(r.input.read_bytes())
 r.prefix.parent.mkdir(exist_ok=True,parents=True)
 partial=r.prefix.with_suffix('.partial.json')
 progress=json.loads(partial.read_bytes()) if partial.is_file() and not prev else {}
 if progress and (progress.get('input_sha256')!=inputhash or progress.get('schema')!=VERSION):raise SystemExit('partial checkpoint belongs to a different source input')
 progress.update(dict(input_sha256=inputhash,schema=VERSION))
 def commit(state):
  target=partial.with_suffix('.tmp')
  target.write_text(json.dumps(state,ensure_ascii=False,sort_keys=True)+'\n')
  target.replace(partial)
 if prev:
  result,batches=refresh(titles+scanfold,r.batch,prev)
 else:
  result,batches=refresh(titles,r.batch,progress=progress,commit=commit)
  if r.case_review:
   missing=[t for t in titles if t not in result or result[t].get('missing')]
   scanfold=sorted({v for t in missing for v in (t.lower(),t[:1].upper()+t[1:]) if v!=t and v.casefold()==t.casefold() and v not in titles and len(v)<=100})[:50]
   if scanfold:
    result,batches=refresh(scanfold,r.batch,progress=progress,commit=commit)
 accepted=[]; notes=[]
 for title,pos in pairs:
  k=result.get(title) or {}
  peers=[t for t,x in sorted(result.items()) if t!=title and title.casefold()==t.casefold() and x.get('revid') and not x.get('missing')]
  viable=[x for x in k.get('sections',[]) if x['state']=='lexical' and x['upos']==pos]
  if k.get('revid') and not k.get('redirect') and viable:
   accepted.append((title,pos,f'https://en.wiktionary.org/w/index.php?oldid={k["revid"]}#English',k['revid']))
  else:
   notes.append(dict(lemma=title,upos=pos,case_peers_review_only=peers,evidence=k,why='no_exact_lexical_POS_evidence'))
 r.prefix.parent.mkdir(exist_ok=True,parents=True)
 with r.prefix.with_suffix('.tsv').open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(('lemma','upos','url','revid'));w.writerows(accepted)
 r.prefix.with_suffix('.disagreements.json').write_text(json.dumps(notes,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 ck=dict(schema=VERSION,input_sha256=sh(r.input.read_bytes()),accepted=len(accepted),disagreements=len(notes),case_probed_titles=scanfold,license='CC BY-SA 4.0',by_title=result,batches=batches)
 r.prefix.with_suffix('.checkpoint.json').write_text(json.dumps(ck,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(len(pairs),'pairs',len(accepted),'accepted',len(notes),'held')
if __name__=='__main__':main()
