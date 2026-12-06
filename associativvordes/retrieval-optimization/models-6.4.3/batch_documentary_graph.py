#!/usr/bin/env python3
"""Mass exact source-locus graph; only reuse proven models, never guess from spelling.
Frozen admitted membership identities remain unchanged. Two evidence channels:
explicitly cited native suffix + exact parent ID; exact historical pivot via
pinned native article and unambiguous classical ancestry.
"""
import argparse,base64,collections,gzip,hashlib,json,re,sqlite3,sys,zipfile
from pathlib import Path
from propagate_confirmed_suffix_models import check,dbread,gzrows,write,canon,digest,BASE_SHA,LOCKS,exact_suffix
from build_graph import native_suffix
INDEX='b9e94d47f444c48204da2bb7da03f613e482d1f76d888f59d4c2cb639c02f29b'
QUEUE='f3c99bc0d36b07829d4167618ab4653969844ffd1ff402a3ba0dfb16ae6ee5ab'
ARCHIVE='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
CACHE='903025ad6c4126663c007487b19ebbb0ee242d9d063d3c33c1a634f9f9982a5b'
SUPPLEMENT_SHA='2cde76cea79613b2560f0a121c1b5ea042fe211a534861bb318df06e8e2c6e63'
EVIDENCE_LOCKS={**LOCKS,'stage642-intake-additional-evidence.jsonl.gz':'34e677053ca115383111e27ea874149a482a6dbeac2f545be64352477c06a11e'}
PINS={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'}
LAT={'la','la-lat','la-med','la-eme','la-vul','la-new','la-cla'};T={'bor','bor+','der','der+','inh','inh+','lbor','lbor+','uder','ubor','slbor'}
PAT={'es':r'^(?:Cultismo\. )?Del latín(?: (?:tardío|medieval|vulgar|clásico))? ([\w]+)', 'fr':r'^Du (?:bas )?latin(?: (?:tardif|médiéval|vulgaire|classique))? ([\w]+)', 'it':r'^dal latino(?: (?:tardo|medievale|volgare|classico))? ([\w]+)'}
HOLD=re.compile(r'\b(possibly|probably|perhaps|forse|potrebbe|posiblemente|quizás|peut-être|probablement|возможно|предположительно|vermutlich|möglicherweise|or from|ou de|o del|oppure|equivalent to|surface analysis|compare|cf\.)\b',re.I)

def article(r):
 raw=base64.b64decode(r['raw_base64'],validate=True)
 if hashlib.sha256(raw).hexdigest()!=r['raw_sha256'] or PINS[r['edition']]!=r['source_sha256']:raise ValueError('bad source record')
 a=json.loads(raw);assert (a['lang_code'],a['word'])==(r['language'],r['word'])
 return {**{k:r[k] for k in ('edition','source_sha256','line','raw_sha256','language','word')},'pos':a.get('pos'),'text':a.get('etymology_texts',[]) or ([a['etymology_text']] if a.get('etymology_text') else []),'links':a.get('etymology_links',[]),'templates':[{k:t[k] for k in ('name','args') if k in t} for t in a.get('etymology_templates',[])],'slots':[{'slot':i,'glosses':s.get('glosses',[]),'form_of':bool(s.get('form_of') or s.get('alt_of'))} for i,s in enumerate(a.get('senses',[]))]}
def locus(a):return a['edition'],a['source_sha256'],a['line'],a['raw_sha256']
def donor(a,latin):
 l=a['language'];t=' '.join(a['text']);ds=[]
 if not t or HOLD.search(t):return None
 for z in a['templates']:
  aa=z['args'];lang=aa.get('2');v=aa.get('3','')
  if z['name'] in T and aa.get('1')==l:
   if lang not in LAT and lang!=l:return None
   if lang in LAT and v.isalpha():ds.append(latin(v))
  if z['name'] in {'ety','etymon'} and aa.get('1')==l:
   if lang in (':bor',':inh',':lbor',':ubor',':der'):
    m=re.match(r'^(la(?:-[a-z]+)?):([^<>:]+)',v)
    if m and m[2].isalpha():ds.append(latin(m[2]))
    elif ':' in v and not v.startswith(l+':'):return None
   elif lang==':af' and not ds:return None
 if l in PAT:
  m=re.match(PAT[l],t,re.I)
  if m and any(x[0]==m[1] for x in a['links']):ds.append(latin(m[1]))
 return tuple(dict.fromkeys(ds)) or None

def run(a):
 for p,h in [(a.index,INDEX),(a.queue,QUEUE),(a.base,BASE_SHA),(a.archive,ARCHIVE),(a.cache,CACHE)]:check(p,h)
 for n,h in LOCKS.items():check(a.source/n,h)
 if a.supplement:check(a.supplement,SUPPLEMENT_SHA)
 for p in a.evidence or []:check(p,EVIDENCE_LOCKS[p.name])
 sys.path.insert(0,str(a.work));from bind_direct_archive_formations import derive,normal;from reopen_classical_model_chains import read_classical,latin,traverse
 c=dbread(a.index);b=dbread(a.base);q={r['id']:r for r in gzrows(a.queue)};stats=collections.Counter();held={};protected={i for i, in c.execute('select id from residual')};eligible={i:r for i,r in q.items() if not r.get('protected',False) and r['authority']!='owner_model_pending' and i not in protected};
 bound={i:dict(id=i,lexeme=lex,sense=s,family=f,language=l,word=w,documented_model=mid,documented_first_component=json.loads(p)['documented_first_component'],payload=json.loads(p)) for i,lex,s,f,l,w,mid,p in c.execute('select m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on m.id=b.membership_id')};
 ids={i:json.loads(p) for i,p in c.execute('select id,payload from intake_identity')}; models={i:(f,l) for i,f,l in c.execute('select id,family,language from model')};components=collections.defaultdict(set)
 for r in bound.values():components[r['documented_model']].add(r['documented_first_component'])
 with zipfile.ZipFile(a.archive) as z:raw={r['membership_id']:r for r in map(json.loads,z.open('projections/development/source_rows.jsonl'))}
 arts={locus(x):x for x in gzrows(a.cache)};extra={}
 if a.supplement:
  with zipfile.ZipFile(a.supplement) as z:
   receipt=json.loads(z.read('receipt.json'));data=z.read('records.jsonl.gz');assert hashlib.sha256(data).hexdigest()==receipt['records_sha256'] and receipt['pin']==PINS['es'];n=0
   for r in map(json.loads,gzip.decompress(data).splitlines()):
    x=article(r);k=locus(x);assert k not in extra;extra[k]=x;n+=1
   assert n==receipt['verified_lines'];arts.update(extra)
 stats['extra_source_records']=len(extra);byword=collections.defaultdict(list)
 # Supplement response hashes identify a container, not the article. The exact
 # article bytes (excluding only the JSONL line separator) and slot are stable.
 raw_index=collections.defaultdict(list)
 if a.supplement:
  with zipfile.ZipFile(a.supplement) as z:
   for rec in map(json.loads,gzip.decompress(z.read('records.jsonl.gz')).splitlines()):
    body=base64.b64decode(rec['raw_base64'],validate=True)
    k=(rec['edition'],rec['source_sha256'],rec['line'],rec['raw_sha256'])
    for h in {rec['raw_sha256'],hashlib.sha256(body.rstrip(b'\r\n')).hexdigest()}:raw_index[h].append(arts[k])
 # Recover earlier reviewed exact base links directly from fixed 6.4.2 evidence.
 prior=collections.defaultdict(list)
 for file in a.evidence or []:
  for ev in gzrows(file):
   x=ev.get('record',{});loc=x.get('source_locus');anchor=x.get('prior_confirmed_specific_correspondence')
   if isinstance(loc,list) and len(loc)==5 and isinstance(anchor,dict) and anchor.get('id'):
    prior[ev['family'],ev['language'],ev['word'],tuple(loc)].append((anchor,ev))
 for x in arts.values():byword[x['language'],x['word']].append(x)
 bases={}
 for i,lex,s,f,l,w,p in b.execute("select id,lexeme_id,sense_id,family,language,word,payload from archival_diagnostic where status='base_classification_only' and role='base' and split='development'"):
  if i not in protected and json.loads(p).get('source_status')=='confirmed':bases[i]=dict(id=i,lexeme=lex,sense=s,family=f,language=l,word=w,base_payload=json.loads(p))
 allid={**bases,**eligible,**bound};match={};refs={};ways=collections.Counter()
 # Establish source reading by either exact pinned locus of admitted intake, or
 # the source's exact archived gloss / explicit primary #sense-N citation.
 for i,r in sorted(allid.items()):
  v=[]
  if i in ids:
   x=ids[i]
   if (x.get('word'),x.get('language'),x.get('family'),x.get('lexeme_id'))!=(r['word'],r['language'],r['family'],r['lexeme']):continue
   for loc in x.get('source_loci',[]):
    if not isinstance(loc,list) or len(loc)!=5 or not isinstance(loc[2],int):continue
    ds=[arts[tuple(loc[:4])]] if tuple(loc[:4]) in arts else raw_index.get(loc[3],[])
    for d in ds:
     n=loc[4]
     if (d['language'],d['word'],d['pos'])!=(r['language'],r['word'],x.get('pos')) or not isinstance(n,int) or not 0<=n<len(d['slots']) or d['slots'][n]['form_of']:continue
     # Raw-byte identity (apart from JSONL line delimiter) establishes same slot.
     if tuple(loc[:4]) not in arts and x.get('gloss') and '; '.join(d['slots'][n]['glosses'])!=x['gloss']:continue
     v.append((d,n,'admitted_exact_source_locus' if tuple(loc[:4]) in arts else 'admitted_exact_article_bytes_and_slot'))
  if i in raw:
   x=raw[i]['raw'];f,l,w=(r[k] for k in ('family','language','word'))
   if x['family']!=f.split(':')[-1] or (x['word'],x['language'])!=(w,l) or not x['formal_chain'] or not x['semantic_chain']:continue
   g=normal(x['sense']);docs=[d for d in byword[l,w] if d['pos']==x['pos']]
   for d in docs:
    for s in d['slots']:
     if not s['form_of'] and g and g in {normal(t) for t in s['glosses']}:v.append((d,s['slot'],'exact_archived_gloss'))
   # Explicit historical source locator, not generic same-POS reference. Only
   # use the primary citation segment (before later ancestor/base references).
   p=x['sources'].split(';')[0]
   for ed,pin,line,n in re.findall(r'([a-z]+)wiktionary(?:@([0-9a-f]{64}))?:(\d+)#sense-(\d+)',p):
    if pin!=PINS.get(ed):continue
    for d in docs:
     if (d['edition'],d['source_sha256'],d['line'])==(ed,pin,int(line)) and 0<int(n)<=len(d['slots']) and not d['slots'][int(n)-1]['form_of']:
      # explicit slot must agree with exact text when archived text is in source language.
      if x.get('audit_exact_gloss')=='exact_and_cited' and g not in {normal(t) for t in d['slots'][int(n)-1]['glosses']}:continue
      v.append((d,int(n)-1,'pinned_primary_archived_sense_citation'))
   refs[i]=x
  unique={ (locus(d),n):(d,n,how) for d,n,how in v }
  if unique:
   match[i]=list(unique.values());ways.update({how for d,n,how in unique.values()})
 stats['matched_eligible_scopes']=len(set(match)&set(eligible));stats['matched_bound_scopes']=len(set(match)&set(bound));
 # A parent sense may be selected by a frozen explicit parent ID (archive or
 # 6.4.2 evidence), or exact unique admitted identity and native article.
 wordids=collections.defaultdict(list)
 for i,r in allid.items():wordids[r['family'],r['language'],r['word']].append(i)
 def no_other_branch(i):
  r=allid[i];docs=byword[r['language'],r['word']];pos={d['pos'] for d,_,_ in match.get(i,[])}
  if not pos:return False
  d=collections.defaultdict(set)
  for x in docs:
   if x['pos'] in pos and x['text'] and any(not s['form_of'] for s in x['slots']):d[x['edition']].add(tuple(x['text']))
  return bool(d) and all(len(v)==1 for v in d.values())
 edges=collections.defaultdict(list)
 for i,r in sorted(eligible.items()):
  if i not in match or b.execute('select kind from query_metadata where id=?',(r['family'].replace(':family:',':element:'),)).fetchone()!=('root',):continue
  # Accept native suffix from every readable matched etymology; all must agree.
  opts=[];bad=False
  for d,n,h in match[i]:
   if not d['text']:continue
   x=native_suffix(d,derive)
   if not x:bad=True;break
   opts.append((x,d,n,h))
  if bad or not opts or len({x[0] for x in opts})!=1:continue
  (pw,sf)=opts[0][0];par=[]
  if i in refs:
   # First explicit base in the archived chain only; a later cited ancestor
   # cannot be mistaken for the immediate parent.
   mm=re.search(r'производящая основа ([^;]+?) \(ID (\d+)\)',refs[i]['formal_chain'])
   if mm and mm[1]==pw:par=['et11:membership:'+mm[2]]
   else:continue
  else:
   # Prefer the exact parent identifier already bound by the membership review.
   evs=[(anchor,ev) for loc in ids[i].get('source_loci',[]) if isinstance(loc,list) for anchor,ev in prior.get((r['family'],r['language'],r['word'],tuple(loc)),[]) if anchor.get('word')==pw]
   par=sorted({anchor['id'] for anchor,ev in evs}) if evs else wordids[r['family'],r['language'],pw]
  par=[p for p in par if p in allid and p not in protected and p!=i and p in match and no_other_branch(p) and (allid[p]['family'],allid[p]['language'],allid[p]['word'])==(r['family'],r['language'],pw)]
  if len(par)!=1:continue
  p=par[0];edges[i].append(dict(parent=p,suffix=sf,source=[dict(article=d,slot=n,binding=h) for _,d,n,h in opts],parent_source=[dict(article=d,slot=n,binding=h) for d,n,h in match[p]],archived_source_row=raw.get(i),parent_archive_row=raw.get(p)))
 stats['source_cited_suffix_edges']=len(edges)
 stats['direct_base_edges']=sum(e[0]['parent'] in bases for e in edges.values())
 direct_base_leads=[dict(id=i,scope=eligible[i],base=bases[es[0]['parent']],edges=es) for i,es in sorted(edges.items()) if es[0]['parent'] in bases]
 # Same exact source article + already admitted sense, no inferred spelling links.
 # We preserve a distinct membership and sense. An article-level history can
 # be reused only when every matched historical article has the same model
 # witness and no source-specific competing branch.
 article_models=collections.defaultdict(list)
 for i,r in bound.items():
  for d,n,h in match.get(i,[]):
   if d['text'] and not HOLD.search(' '.join(d['text'])):article_models[r['family'],r['language'],locus(d)].append((i,d,n,h))
 same_article_leads=[]
 for i,r in sorted(eligible.items()):
  if not match.get(i):continue
  rows=[];bad=False
  for d,n,h in match[i]:
   if not d['text']:continue
   peers=article_models[r['family'],r['language'],locus(d)]
   if not peers or HOLD.search(' '.join(d['text'])):bad=True;break
   rows.extend(dict(peer=p,article=doc,peer_slot=ps,scope_slot=n,scope_binding=h,peer_binding=ph,model=bound[p]['documented_model'],component=bound[p]['documented_first_component']) for p,doc,ps,ph in peers)
  if bad or not rows or len({(x['model'],x['component']) for x in rows})!=1:continue
  same_article_leads.append(dict(id=i,model=rows[0]['model'],component=rows[0]['component'],rows=rows))
 stats['same_exact_article_leads']=len(same_article_leads)
 # Preserve existing published model keys. A Latin model anchor must be an
 # attested, unique classical head; do not identify a model by the same root.
 heads=read_classical(a.latin); seeds=collections.defaultdict(list)
 for i,r in sorted(bound.items()):
  mid=r['documented_model'];f=r['family'];l=r['language'];m=re.fullmatch(r'stage643:model:[^:]+:[^:]+:latin-pivot:([a-z]+)',mid)
  if not m or len(components[mid])!=1 or len(heads.get(latin(m[1]),[]))!=1:continue
  seeds[f,latin(m[1])].append((i,mid,r['documented_first_component']))
 new={}
 def admit(i,mid,comp,authority,**proof):
  r=eligible[i];assert i not in bound and i not in protected
  if i in ids:x=ids[i];lex,s,f,l,w=(x[k] for k in ('lexeme_id','sense_id','family','language','word'))
  else:lex,s,f,l,w=b.execute('select lexeme_id,sense_id,family,language,word from archival_diagnostic where id=?',(i,)).fetchone()
  assert (lex,f,l,w)==(r['lexeme'],r['family'],r['language'],r['word']);assert models.get(mid,(f,l))==(f,l)
  if mid in models:
   assert components[mid]=={comp}
  else:
   assert authority in {'reviewed_shared_historical_parent','reviewed_direct_base_lexical_suffix'}
   assert not any(models[k]==(f,l) and comp in v for k,v in components.items())
   models[mid]=(f,l);components[mid].add(comp)
  prof=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone();assert prof[:2]==(l,w)
  row=dict(r,scope=i,lexeme=lex,sense=s,authority=authority,documented_model=mid,documented_first_component=comp,first_component_proven=True,development_only=True,frequency_transferred=False,membership_changed=False,frequency_F=list(prof[2:]),**proof)
  new[i]=row;bound[i]=row;stats[authority]+=1
 # Reuse an existing model only when every matched historical route points to
 # the exact same pivot; non-Latin or conflicting formation alternatives hold.
 leads=[]
 for i,r in sorted(eligible.items()):
  if i not in match or b.execute('select kind from query_metadata where id=?',(r['family'].replace(':family:',':element:'),)).fetchone()!=('root',):continue
  opts=[];bad=False
  for d,n,h in match[i]:
   if not d['text']:continue
   ds=donor(d,latin)
   if not ds:bad=True;break
   path,stop=traverse(heads,ds[0]);keys={latin(x['word']) for x in path}
   # Require every successive donor to occur in an actual traversed article.
   if not path or any(k not in keys for k in ds[1:]):bad=True;break
   found=[(k,v) for k in sorted(keys) for v in seeds.get((r['family'],k),[])];pivots={x[0] for x in found}
   if len(pivots)!=1:bad=True;break
   pivot=next(iter(pivots));mid=f"stage643:model:{r['family'].split(':')[-1]}:{r['language']}:latin-pivot:{pivot}"
   if mid not in models or len(components[mid])!=1 or not any(v[1]==mid for _,v in found):bad=True;break
   comp=next(iter(components[mid]));opts.append(dict(model=mid,component=comp,donors=ds,path=path,source=d,slot=n,binding=h,witness_scopes=[v[0] for _,v in found if v[1]==mid]))
  if bad or not opts or len({(x['model'],x['component']) for x in opts})!=1:continue
  mid,comp=opts[0]['model'],opts[0]['component']
  # This is a conservative proposed reuse. Review the exact list before commit.
  leads.append(dict(id=i,model=mid,component=comp,options=opts,archived_source_row=raw.get(i),intake_identity=ids.get(i)))
 stats['exact_latin_reuse_leads']=len(leads)
 # Expand the exact Latin-head reuse beyond the previous pivot-only lane.
 # A bound native reading has a documented first formative. An independently
 # cited Latin loan of the very same unique donor, or a later explicitly
 # directed Latin descendant, can reuse it. Never traverse the reverse edge.
 donor_seeds=collections.defaultdict(list)
 for i,r in sorted(bound.items()):
  mid=r['documented_model'];comp=r['documented_first_component']
  if len(components[mid])!=1 or not mid.startswith('stage643:model:'):continue
  # Only actual historical model keys, not independent local reanalyses.
  if ':native-' in mid or ':greek-pivot:' in mid or ':loan-' in mid:continue
  vv=[];fail=False
  for d,n,h in match.get(i,[]):
   if not d['text']:continue
   ds=donor(d,latin)
   if not ds or len(heads.get(ds[0],[]))!=1:fail=True;break
   path,stop=traverse(heads,ds[0]);keys={latin(x['word']) for x in path}
   if any(k not in keys for k in ds[1:]):fail=True;break
   vv.append((ds[0],d,n,h,path))
  if fail or not vv or len({x[0] for x in vv})!=1:continue
  k=vv[0][0];donor_seeds[r['family'],k].append(dict(peer=i,model=mid,component=comp,source_readings=vv))
 donor_leads=[]
 for i,r in sorted(eligible.items()):
  if not match.get(i) or b.execute('select kind from query_metadata where id=?',(r['family'].replace(':family:',':element:'),)).fetchone()!=('root',):continue
  vv=[];fail=False
  for d,n,h in match[i]:
   if not d['text']:continue
   ds=donor(d,latin)
   if not ds or len(heads.get(ds[0],[]))!=1:fail=True;break
   path,stop=traverse(heads,ds[0]);keys={latin(x['word']) for x in path}
   if any(k not in keys for k in ds[1:]):fail=True;break
   witnesses=[]
   for k in sorted(keys):
    for w in donor_seeds[r['family'],k]:
     m=w['model'].split(':');m[3]=r['language'];mid=':'.join(m)
     # Only an already established target-language model, with the exact same
     # first component. Never infer a new national correspondence.
     if models.get(mid)!=(r['family'],r['language']) or components[mid]!={w['component']}:continue
     witnesses.append(dict(donor=k,target_model=mid,**w))
   if not witnesses or len({(w['target_model'],w['component']) for w in witnesses})!=1:fail=True;break
   vv.append(dict(article=d,slot=n,binding=h,path=path,donors=ds,witnesses=witnesses))
  if fail or not vv:continue
  pairs={(w['target_model'],w['component']) for v in vv for w in v['witnesses']}
  if len(pairs)!=1:continue
  mid,comp=next(iter(pairs));donor_leads.append(dict(id=i,model=mid,component=comp,source_routes=vv))
 stats['historical_donor_seeds']=len(donor_seeds);stats['expanded_historical_donor_leads']=len(donor_leads)

 if a.review:
  review=json.loads(a.review.read_text());allowed=review['approved'];assert len(allowed)==len(set(allowed)) and set(allowed)<={r['id'] for r in leads}
  for r in leads:
   if r['id'] in allowed:admit(r['id'],r['model'],r['component'],'reviewed_exact_source_locus_pivot',historical_routes=r['options'],archived_source_row=r['archived_source_row'],intake_identity=r['intake_identity'],review_sha256=digest(a.review))
 # The confirmed member's model is supported by the very same article-level
 # historical analysis, independently scoped at both reading slots.
 for r in same_article_leads:
  if r['id'] not in bound and components[r['model']]=={r['component']}:
   admit(r['id'],r['model'],r['component'],'same_exact_historical_article',exact_source_witnesses=r['rows'],intake_identity=ids.get(r['id']),archived_source_row=raw.get(r['id']))
 # Apply reviewed, reading-specific parent decisions before the graph closure.
 if a.review_parents:
  from reviewed_parent_rules import PARENT_RULES,DONOR_APPROVED,PIVOT_APPROVED,DIRECT_RULES
  held_review=[]
  for n,(f,l,w,tail,quote,note) in sorted(PARENT_RULES.items()):
   i='et11:membership:'+str(n)
   if i not in eligible or i in new:continue
   r=eligible[i];assert (r['family'],r['language'],r['word'])==('et11:family:'+f,l,w)
   docs=match.get(i,[])
   if not any(quote in ' '.join(d['text']) for d,_,_ in docs):held_review.append(dict(id=i,reason='specific_cited_source_not_matched'));continue
   prefix=f'stage643:model:{f}:';mid=prefix+l+':'+tail
   witness=[(k,sorted(v)) for k,v in components.items() if k.startswith(prefix) and ':'.join(k.split(':')[4:])==tail and len(v)==1]
   cs={comp for k,values in witness for comp in values}
   # Different existing component descriptions mean no automatic choice.
   if mid in models and len(components[mid])==1:cs=set(components[mid])
   if len(cs)!=1:held_review.append(dict(id=i,reason='no_unique_existing_component_witness',witness=witness));continue
   comp=next(iter(cs))
   if mid not in models and any(models[k]==(r['family'],l) and comp in v for k,v in components.items()):held_review.append(dict(id=i,reason='different_model_same_component'));continue
   admit(i,mid,comp,'reviewed_shared_historical_parent',source_readings=[dict(article=d,slot=s,binding=h) for d,s,h in docs],archived_source_row=raw.get(i),historical_model_witnesses=witness,editorial_review=dict(citation=quote,explanation=note))
  for lead in donor_leads:
   i=lead['id'];n=int(i.split(':')[-1]) if i.startswith('et11:membership:') else -1
   if n in DONOR_APPROVED and i not in bound:admit(i,lead['model'],lead['component'],'reviewed_exact_historical_donor',source_routes=lead['source_routes'],archived_source_row=raw.get(i))
  for lead in leads:
   i=lead['id'];n=int(i.split(':')[-1]) if i.startswith('et11:membership:') else -1
   if n in PIVOT_APPROVED and i not in bound:admit(i,lead['model'],lead['component'],'reviewed_exact_source_locus_pivot',historical_routes=lead['options'],archived_source_row=lead['archived_source_row'])
  for lead in direct_base_leads:
   i=lead['id'];r=eligible[i];base=lead['base'];sf=lead['edges'][0]['suffix'];f=r['family'].split(':')[-1]
   if i in bound or r['language']!='es':continue
   rule=DIRECT_RULES.get((f,base['word'],r['word'],sf))
   if not rule:continue
   kind,comp=rule;mid=f'stage643:model:{f}:es:native-suffix:{kind}:{comp}'
   if mid not in models and any(models[k]==(r['family'],'es') and comp in v for k,v in components.items()):held_review.append(dict(id=i,reason='different_model_same_component'));continue
   admit(i,mid,comp,'reviewed_direct_base_lexical_suffix',documented_base=base,documented_suffix=sf,proof_edges=lead['edges'])
  # Exact source packet already fixes the base ID and individual reading. Do
  # not require a separate current edition article for this already reviewed
  # native derivation. The original source packet is digest locked above.
  evidence={ev['id']:ev for fn in (a.evidence or []) for ev in gzrows(fn)}
  for i,r in sorted(eligible.items()):
   if i in bound or i not in ids or r['language']!='es':continue
   x=ids[i]
   if len(x.get('evidence_ids',[]))!=1:continue
   ev=evidence.get(x['evidence_ids'][0])
   if not ev or (ev['family'],ev['language'],ev['word'])!=(r['family'],r['language'],r['word']):continue
   p=ev['record'];base=p.get('prior_confirmed_specific_correspondence') or {}
   if base.get('id') not in bases or p.get('source_locus') not in x['source_loci']:continue
   sf=exact_suffix(p,base['word'],r['word'])
   # Multi-POS responses preserve the same exact article hash and reading
   # rather than relying on an artificial requirement for response line 1.
   if not sf:
    route=p.get('candidate_route') or {};txt=p.get('etymology_texts',[]);loc=p.get('source_locus')
    if len(txt)!=1 or not isinstance(txt[0],str):continue
    m=re.fullmatch(r'De '+re.escape(base['word'])+r' y el sufijo (-[a-záéíóúüñ]+)\.?',txt[0])
    if not m or route.get('construction')!='De '+base['word'] or route.get('key')!=['es',base['word']] or route.get('method')!='affix' or route.get('pin')!=PINS['es'] or route.get('word')!=r['word'] or route.get('link')!=[base['word'],base['word']+'#Español']:continue
    if not isinstance(loc,list) or len(loc)!=5 or loc[0]!='es' or loc[1]!=route.get('raw_sha256') or not isinstance(loc[2],int) or loc[2]<1 or len(loc[3])!=64:continue
    if p.get('review_rule')!='retained_national_base_explicit_native_formation' or p.get('edition_role')!='pinned_supplement_not_replacement':continue
    sf=m[1]
   f=r['family'].split(':')[-1];rule=DIRECT_RULES.get((f,base['word'],r['word'],sf))
   if not rule:continue
   old=bases[base['id']];assert (old['family'],old['language'],old['word'],old['lexeme'],old['sense'])==(base['family'],base['language'],base['word'],base['lexeme_id'],base['sense_id'])
   assert old['family']==r['family'] and old['language']==r['language'] and x['pos']==p['candidate_route']['pos']
   kind,comp=rule;mid=f'stage643:model:{f}:es:native-suffix:{kind}:{comp}'
   if mid not in models and any(models[k]==(r['family'],'es') and comp in v for k,v in components.items()):held_review.append(dict(id=i,reason='different_model_same_component'));continue
   admit(i,mid,comp,'reviewed_direct_base_lexical_suffix',documented_base=old,documented_suffix=sf,source_packet_evidence=ev,original_confirmed_identity=x)
  stats['reviewed_parent_holds']=len(held_review)
 else:held_review=[]
 # Native suffix closure: only a previously documented first model may pass.
 # No inference from just a matching ending.
 rounds=[]
 while True:
  todo=[]
  for i,es in sorted(edges.items()):
   if i in bound or len({(e['parent'],e['suffix']) for e in es})!=1:continue
   p=es[0]['parent'];pr=bound.get(p)
   if pr and components[pr['documented_model']]=={pr['documented_first_component']}:todo.append((i,es,p,pr))
  if not todo:break
  for i,es,p,pr in todo:admit(i,pr['documented_model'],pr['documented_first_component'],'exact_same_family_serial_graph',parent_membership_id=p,parent_lexeme_id=pr['lexeme'],parent_sense_id=pr['sense'],later_suffix=es[0]['suffix'],proof_edges=es)
  rounds.append(len(todo))
 a.out.mkdir(parents=True,exist_ok=False);write(a.out/'batch-delta.jsonl.gz',[new[i] for i in sorted(new)]);write(a.out/'reviewed-parent-holds.jsonl.gz',held_review);write(a.out/'direct-base-leads.jsonl.gz',direct_base_leads);write(a.out/'donor-leads.jsonl.gz',donor_leads);write(a.out/'same-article-leads.jsonl.gz',same_article_leads);write(a.out/'pivot-leads.jsonl.gz',leads);write(a.out/'unresolved-edges.jsonl.gz',[dict(id=i,edges=edges[i]) for i in sorted(set(edges)-set(new))]);
 # Comprehensive residual work queue with actual frequency ceilings and reasons.
 profile={i:(lo,hi) for i,lo,hi in c.execute('select id,F_lower,F_upper from ipm_lexeme')};ranks={i:json.loads(p).get('frequency_replay_rank') or {} for i,p in c.execute('select id,payload from model')};queue=[]
 for i,r in sorted(eligible.items()):
  if i in new:continue
  lo,hi=profile[r['lexeme']];hi=min(hi,r.get('F_upper',100));known_models=r.get('competitive_models',[]);open_models=[m for m in known_models if hi>=ranks.get(m,{}).get('F_floor',0)]
  queue.append(dict(r,F=[lo,hi],candidate_model_comparisons=len(known_models),open_model_comparisons=len(open_models),matched_source_loci=[dict(locus=locus(d),slot=n,binding=h) for d,n,h in match.get(i,[])],unresolved_reason='missing_first_component_of_parent' if i in edges else 'historical_review_needed' if i in match else 'exact_native_source_reading_unlocated',scope_retained=True,no_global_stop_claim=True))
 write(a.out/'remaining-audit.jsonl.gz',queue)
 receipt=dict(schema='stage643-mass-exact-source-graph/1',input_index_sha256=INDEX,input_queue_sha256=QUEUE,archive_sha256=ARCHIVE,cache_sha256=CACHE,supplement_sha256=digest(a.supplement) if a.supplement else None,stats=dict(stats),match_methods=dict(ways),rounds=rounds,new_bindings=len(new),remaining_ordinary_admitted=len(queue),special_residuals=len(set(q)&protected),owner_model_pending=sum(r['authority']=='owner_model_pending' for r in q.values()),evidence_sha256={str(p.name):digest(p) for p in (a.evidence or [])},remaining_reasons=dict(collections.Counter(r['unresolved_reason'] for r in queue)),languages=dict(collections.Counter(r['language'] for r in new.values())),membership_changes=0,frequency_transfers=0,protected_changes=0,output_hashes={p.name:digest(p) for p in sorted(a.out.iterdir())});(a.out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('index','queue','base','archive','cache','source','work','latin','out'):p.add_argument('--'+k,type=Path,required=True)
 for k in ('supplement','review'):p.add_argument('--'+k,type=Path)
 p.add_argument('--evidence',type=Path,nargs='*');p.add_argument('--review-parents',action='store_true');run(p.parse_args())
