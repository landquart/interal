#!/usr/bin/env python3
"""Stage 6/8: French integer counts, explicit admission, Decimal IPM."""
import argparse, csv, gzip, hashlib, importlib.util, json, re, sqlite3, subprocess, sys, unicodedata as U
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
from contextlib import contextmanager
import mwt_receipts
LANG='fr'
LEX=frozenset('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN SCONJ VERB X'.split())
Q=Decimal('0.000001')
CONTEXT_EXCLUSION_REASONS=frozenset('transcription_tag system_nickname irc_announcement wiki_navigation formula list_position timestamp table_number metadata_credit footnote_label entity_id'.split())
def ipm(n,d):return format((Decimal(n)*1000000/Decimal(d)).quantize(Q,rounding=ROUND_HALF_EVEN),'.6f')
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
@contextmanager
def lines(p):
 p=Path(p)
 if str(p).endswith('.zst'):
  q=subprocess.Popen(['zstd','-qdc',str(p)],stdout=subprocess.PIPE,text=True,encoding='utf-8')
  try:yield q.stdout
  finally:
   q.stdout.close()
   if q.wait():raise ValueError(f'bad zstd {p}')
 elif str(p).endswith('.gz'):
  with gzip.open(p,'rt',encoding='utf-8') as f:yield f
 else:
  with p.open(encoding='utf-8') as f:yield f
def normal(l):return U.normalize('NFC',l.casefold()) if l else ''
def alpha(s):return bool(s and any(c.isalpha() for c in s))
def key(doc,si,ti,wi):return (str(doc),int(si),int(ti),int(wi))
def patchkey(p):
 def field(*a):
  for k in a:
   if k in p:return p[k]
  raise KeyError(a)
 return key(field('doc_id','record_id','id'),field('sentence_index','sentence_ordinal','sent_id'),field('token_index','token_ordinal','token_id'),field('child_index','child_ordinal','word_index'))
def admit_base(surface,lemma,pos,policy,*,features=None,span=None,parent_span=None,children=1):
 if not (alpha(surface) and alpha(lemma) and pos in LEX-{'X'}):return False
 if policy['confirmation']=='explicit-only':return False
 if policy['confirmation']=='positive-dictionary':
  if policy.get('strict_fr_exact_witness_r1'):
   if surface!=surface.lower() or surface!=U.normalize('NFC',surface):return False
   if children!=1 or span is None or None in span or span!=parent_span:return False
   if features and any(x in features.split('|') for x in ('VerbForm=Part','VerbForm=Ger')):return False
  return (U.normalize('NFC',surface).casefold(),normal(lemma),pos) in policy['_allowed']
 if policy['confirmation']=='approved-stanza':
  return True
 raise ValueError('unknown confirmation policy')
def included(surface,pos,policy):
 d=policy['denominator']
 if d=='lexical-alpha':return pos in LEX and alpha(surface)
 if d=='all-nonpunct':return pos not in {'PUNCT','SYM'} and bool(surface)
 if d=='final-stage4-words':return bool(surface)
 raise ValueError('unknown denominator policy')
def docs(p):
 with lines(p) as f:
  for ln in f:
   if ln.strip():yield json.loads(ln)
def posmap(words, group, policy):
 buckets=Counter(); den=Counter()
 for s,l,p,ad in words:
  if included(s,p,policy):
   den['all']+=1
   if ad:buckets[l,p]+=1
   else:den['unconfirmed']+=1
  elif ad:raise ValueError('confirmation outside denominator')
 return buckets,den
def verify_span(c,a,b):
 if a is None or b is None:
  if a is not None or b is not None:raise ValueError('half-null span')
 elif not (c[0]<=a<b<=c[1]):raise ValueError('child span outside token')
def reqpatch(w,p,span):
 s,l,u,f,a,b=w
 old=p.get('old',{})
 new=p.get('new',{})
 if not old:old={'lemma':p.get('old_lemma'),'upos':p.get('old_upos')}
 if not new:new={'lemma':p.get('new_lemma'),'upos':p.get('new_upos')}
 if (l,u)!=(old.get('lemma'),old.get('upos',old.get('pos'))):raise ValueError('patch precondition mismatch')
 for field,want in [('char_start',a),('char_end',b),('token_char_start',span[0]),('token_char_end',span[1])]:
  if field in p and p[field]!=want:raise ValueError('patch span mismatch '+field)
 if not p.get('evidence') and not p.get('evidence_refs'):raise ValueError('patch without evidence')
 status=p.get('disposition',p.get('status'))
 if status not in {'confirmed','unresolved','rejected'}:raise ValueError('bad disposition')
 nl,nu=new.get('lemma'),new.get('upos',new.get('pos'))
 if status=='confirmed' and (not alpha(nl) or nu not in LEX-{'X'}):raise ValueError('invalid confirmed analysis')
 return (s,nl or l,nu or u,status=='confirmed')
def verified_manifest(file,allow_partial):
 m=json.loads(file.read_text())
 if m.get('language')!='fr':raise ValueError('not the French project')
 if not m.get('complete') and not allow_partial:raise ValueError('input not certified complete')
 entries=m['blocks']; ids=[x['index'] for x in entries]
 if len(ids)!=len(set(ids)) or ids!=sorted(ids):raise ValueError('invalid manifest block order')
 if m.get('complete') and ids!=list(range(m['expected_blocks'])):raise ValueError('block coverage gap')
 return m
def setup(c):
 c.executescript('''PRAGMA journal_mode=WAL;
 CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS block(idx INTEGER PRIMARY KEY, sha TEXT NOT NULL,docs INTEGER, source_words INTEGER,N INTEGER, counted INTEGER,unknown INTEGER);
 CREATE TABLE IF NOT EXISTS seen(id TEXT PRIMARY KEY, idx INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS counts(src TEXT,genre TEXT,lemma TEXT,pos TEXT,n INTEGER,PRIMARY KEY(src,genre,lemma,pos)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS uncertain(src TEXT,genre TEXT,lemma TEXT,pos TEXT,n INTEGER,PRIMARY KEY(src,genre,lemma,pos)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS technical(src TEXT,genre TEXT,tag TEXT,disposition TEXT,n INTEGER,PRIMARY KEY(src,genre,tag,disposition)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS exclusions(src TEXT,genre TEXT,reason TEXT,n INTEGER,PRIMARY KEY(src,genre,reason)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS evidence(src TEXT,genre TEXT,pos TEXT,rule TEXT,n INTEGER,PRIMARY KEY(src,genre,pos,rule)) WITHOUT ROWID;
 CREATE TABLE IF NOT EXISTS denominator(src TEXT,genre TEXT,N INTEGER,unknown INTEGER,docs INTEGER,source_words INTEGER,PRIMARY KEY(src,genre)) WITHOUT ROWID;''')
def aggregate(mpath,polpath,out,allow_partial=False,patchfile=None,maskfile=None,docmaskfile=None):
 m=verified_manifest(mpath,allow_partial); pol=json.loads(polpath.read_text())
 if pol['confirmation']=='positive-dictionary':
  lp=Path(pol['dictionary'])
  if sha(lp)!=pol['dictionary_sha256']:raise ValueError('dictionary drift')
  pol['_allowed']={(normal(s),normal(l),p) for s,l,p in docs(lp)}
 additions=[]
 if 'dictionary_add' in pol:
  lp=Path(pol['dictionary_add'])
  if sha(lp)!=pol['dictionary_add_sha256']:raise ValueError('additive dictionary drift')
  ac={(normal(s),normal(l),p) for s,l,p in docs(lp)}
  if ac & pol['_allowed']:raise ValueError('additive dictionary overlaps baseline')
  additions.append(('lexical_r2a',{**pol,'_allowed':ac}))
 guards=[]
 for tag in ('closed','guarded_r21','right_context_r3','new_r4'):
  if not pol.get(tag+'_code'):continue
  code=Path(pol[tag+'_code']); lock=Path(pol[tag+'_lock'])
  for part,path in (('code',code),('lock',lock)):
   if sha(path)!=pol[tag+'_'+part+'_sha256']:raise ValueError('rule drift '+tag+' '+part)
  spec=importlib.util.spec_from_file_location('fr_locked_'+tag,code)
  module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
  oldpath=sys.path[:];sys.path.insert(0,str(code.parent))
  try:
   spec.loader.exec_module(module)
   guards.append((tag,module.load(lock)))
  finally:sys.path[:]=oldpath
 tech={}
 if 'technical_mask' in pol:
  for tag in ('technical_mask','technical_metadata','technical_code'):
   if sha(pol[tag])!=pol[tag+'_sha256']:raise ValueError('technical overlay hash drift '+tag)
  tm=json.loads(Path(pol['technical_metadata']).read_text())
  if tm['corpus_sha256']!=m['corpus_sha256']:raise ValueError('technical overlay corpus drift')
  categories=Counter()
  for doc_id,doc_sha,spans in docs(pol['technical_mask']):
   if doc_id in tech or not re.fullmatch('[a-f0-9]{64}',doc_sha):raise ValueError('technical overlay duplicate/invalid document')
   past=-1
   for a,b,tag in spans:
    if not past<=a<b or tag not in tm['coverage']['by_mask_type']:raise ValueError('invalid technical overlay coordinates/category')
    past=b;categories[tag]+=1
   tech[doc_id]=(doc_sha,spans)
  if len(tech)!=tm['coverage']['SMS_records_affected'] or dict(categories)!=tm['coverage']['by_mask_type']:raise ValueError('technical overlay coverage drift')
 patches={}
 if patchfile:
  for p in docs(patchfile):
   k=patchkey(p)
   if k in patches:raise ValueError(f'duplicate patch {k}')
   patches[k]=p
 mask={}
 if maskfile:
  for p in docs(maskfile):
   k=patchkey(p)
   if k in mask:raise ValueError(f'duplicate mask {k}')
   if p.get('reason') not in CONTEXT_EXCLUSION_REASONS:raise ValueError('invalid contextual exclusion reason')
   mask[k]=p
 docmask={}
 if docmaskfile:
  dr=json.loads(docmaskfile.read_text())
  for x in dr:
   k=x['id'];assert k not in docmask;docmask[k]=x
 conn=sqlite3.connect(out);setup(conn)
 identity={k:v for k,v in {'reducer':sha(Path(__file__)),'policy':sha(polpath),'patch':sha(patchfile) if patchfile else None,'mask':sha(maskfile) if maskfile else None,'docmask':sha(docmaskfile) if docmaskfile else None,'corpus':m['corpus_sha256'],'mwt_receipt_catalog_sha256':m.get('mwt_receipt_catalog_sha256')}.items()}
 for k,v in identity.items():
  expected=json.dumps(v)
  conn.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',(k,expected))
  if conn.execute('SELECT v FROM meta WHERE k=?',(k,)).fetchone()[0]!=expected:raise ValueError('reduction checkpoint context changed '+k)
 conn.commit()
 # Full manifests can resume by pre-verified block checksums; consume known sidecar keys by document.
 done={r[0]:r[1] for r in conn.execute('SELECT idx,sha FROM block')}
 if not set(done)<={x['index'] for x in m['blocks']}:raise ValueError('resumed block outside manifest')
 excluded_seen=set()
 for x in conn.execute("SELECT v FROM meta WHERE k LIKE 'masked_doc:%'"):
  excluded_seen.add(json.loads(x[0]))
 if done:
  docdone={d for d,i in conn.execute('SELECT id,idx FROM seen') if i in done}
  patches={k:p for k,p in patches.items() if k[0] not in docdone}
  mask={k:p for k,p in mask.items() if k[0] not in docdone}
 for ent in m['blocks']:
  bi=ent['index']; p=mpath.parent/ent['path']
  if bi in done and done[bi]==ent['sha256'] and conn.execute('SELECT v FROM meta WHERE k=?',('fallback:'+str(bi),)).fetchone()==(json.dumps(ent.get('fallback_sha256')),):continue
  hs=sha(p)
  if hs!=ent['sha256']:raise ValueError('bad block SHA '+str(bi))
  mwt_remaining=mwt_receipts.load(ent,mpath.parent,pol) if 'mwt_path' in ent else {}
  if ('mwt_path' in ent)!=bool(pol.get('mwt_enabled')):raise ValueError('MWT block coverage does not match frozen recipe')
  fallback_hash=ent.get('fallback_sha256')
  rows={}
  if fallback_hash:
   fp=mpath.parent/ent['fallback_path']
   if sha(fp)!=fallback_hash:raise ValueError('raw span fallback SHA mismatch')
   for fx in json.loads(fp.read_text()):
    rows.setdefault(fx['id'],[]).append(fx)
  if bi in done:
   if conn.execute('SELECT v FROM meta WHERE k=?',('fallback:'+str(bi),)).fetchone()!=(json.dumps(fallback_hash),):raise ValueError('resumed span fallback changed')
   if done[bi]!=hs:raise ValueError('resumed hash drift')
   continue
  freq=Counter(); dg=Counter(); nd=Counter(); wc=Counter(); unknown=Counter(); ev=Counter(); ex=Counter(); un=Counter(); tx=Counter(); tech_docs=0
  with conn:
   raw_docs=raw_source_words=raw_analyzer_words=0
   for row in docs(p):
    oi,d,source,genre,text_hash,source_words,stcs=row
    if 'start_row' in ent and oi!=ent['start_row']+raw_docs:raise ValueError('source row index drift')
    raw_docs+=1;raw_source_words+=source_words
    if 'raw_analyzer_words' in ent:raw_analyzer_words+=sum(len(t[2]) for seq in stcs for t in seq)
    if d in docmask:
     x=docmask[d]
     if d in excluded_seen or (oi,source,source_words,bi)!=(x['source_index'],x['source'],x['source_words'],x['block']):raise ValueError('document exclusion drift')
     excluded_seen.add(d);conn.execute('INSERT INTO meta VALUES (?,?)',('masked_doc:'+d,json.dumps(d)))
     rows.pop(d,None)
     continue
    if not source or not genre or not d:raise ValueError('empty record identity')
    conn.execute('INSERT INTO seen VALUES (?,?)',(str(d),bi))
    grp=source,genre; dg[grp]+=1;wc[grp]+=source_words
    technical_spans=[]
    if d in tech:
     th,technical_spans=tech[d]
     if source!='comere_88milSMS' or th!=text_hash:raise ValueError('technical overlay document/source drift')
     tech_docs+=1
    tj=0
    variants={}; gaps=[]
    edge=-1
    for vr in sorted(rows.pop(d,[]),key=lambda q:q['char_start']):
     x1,y1=vr['char_start'],vr['char_end'];q=vr['eligible_raw_lexical_count']
     if not (edge<=x1<y1 and 0<=q<=vr['covered_letters']<=y1-x1):raise ValueError('invalid fallback spans')
     if not re.fullmatch('[a-f0-9]{64}',vr['span_sha256']):raise ValueError('invalid raw span checksum')
     edge=y1
     if vr['kind']=='gap' and q>0:gaps.append((x1,y1,q))
     elif vr['kind']=='nontrivial_parent_normalization':variants[x1,y1]=q
     else:raise ValueError('unexpected span fallback kind')
    gi=0
    for si,sent in enumerate(stcs):
     previous=-1
     for ti,(x,y,words) in enumerate(sent):
      if not (0<=x<y and x>=previous):raise ValueError('invalid token span')
      previous=y
      while gi<len(gaps) and gaps[gi][1]<=x:
       n_gap=gaps[gi][2];nd[grp]+=n_gap;unknown[grp]+=n_gap;un[(*grp,'','X')]+=n_gap;ev[(*grp,'X','UNCONFIRMED:raw_gap')]+=n_gap;gi+=1
      if gi<len(gaps) and gaps[gi][0]<y:raise ValueError('fallback gap overlaps token')
      if (x,y) in variants:
       n_raw=variants.pop((x,y));nd[grp]+=n_raw;unknown[grp]+=n_raw;un[(*grp,'','X')]+=n_raw;ev[(*grp,'X','UNCONFIRMED:normalized_span')]+=n_raw
       continue
      for wi,w in enumerate(words):
       s,l,u,f,a,b=w
       verify_span((x,y),a,b)
       k=key(d,si,ti,wi)
       mreceipt=mwt_remaining.pop(k,None)
       if mreceipt:mwt_rule=mwt_receipts.precondition(mreceipt,oi,genre,text_hash,sent,ti)
       chosen=patches.pop(k,None)
       excl=mask.pop(k,None)
       masked=excl is not None
       reason=None
       if mreceipt and (chosen is not None or masked):raise ValueError('MWT compiler unexpectedly overlapped exact exclusions/patch')
       if chosen:
        if 'block' in chosen and int(chosen['block'])!=bi:raise ValueError('patch block drift')
        s,l,u,ok=reqpatch(w,chosen,(x,y))
        if masked and ok:raise ValueError('cannot confirm masked occurrence')
        if ok:reason='exact_context_override'
       else:
        ok=admit_base(s,l,u,pol,features=f,span=(a,b),parent_span=(x,y),children=len(words))
        if ok:reason='pinned_lexical_witness'
        elif not masked and included(s,w[2],pol):
         for tag,policy in additions:
          if admit_base(s,l,u,policy,features=f,span=(a,b),parent_span=(x,y),children=len(words)):
           reason=tag;ok=True;break
         if not ok:
          for tag,guard in guards:
           rule=guard.admit(sent,ti,wi)
           if rule is not None:
            if not alpha(l) or u not in LEX-{'X'}:raise ValueError('invalid functional confirmation')
            reason=tag+':'+str(rule);ok=True;break
         if not ok and mreceipt:
          reason='mwt_written:'+mwt_rule;ok=True
       if mreceipt and not included(s,w[2],pol):raise ValueError('MWT sidecar outside lexical domain')
       if masked:
        if 'block' in excl and int(excl['block'])!=bi:raise ValueError('contextual exclusion block drift')
        reqpatch(w,{**excl,'new':{},'status':'rejected','disposition':'rejected'},(x,y))
        if included(s,w[2],pol):ex[(*grp,excl['reason'])]+=1
        continue
       if technical_spans and a is not None:
        while tj<len(technical_spans) and technical_spans[tj][1]<=a:tj+=1
        if tj<len(technical_spans):
         ta,tb,tt=technical_spans[tj]
         if ta<=a<b<=tb:
          if included(s,w[2],pol):
           ex[(*grp,'source_sms_placeholder')]+=1
           tx[(*grp,tt,'lexical_removed')]+=1
          else:tx[(*grp,tt,'already_ineligible')]+=1
          continue
       if included(s,w[2],pol):
        nd[grp]+=1
        if ok:
         freq[(*grp,normal(l),u)]+=1;ev[(*grp,u,reason)]+=1
        else:unknown[grp]+=1;un[(*grp,normal(l) if alpha(l) else '',u)]+=1;ev[(*grp,u,'UNCONFIRMED')]+=1
       elif ok:raise ValueError('confirmed outside denominator')
    if variants:raise ValueError('nontrivial normalization missing exact parent')
    for gx,gy,n_gap in gaps[gi:]:
     nd[grp]+=n_gap;unknown[grp]+=n_gap;un[(*grp,'','X')]+=n_gap;ev[(*grp,'X','UNCONFIRMED:raw_gap')]+=n_gap
   if rows:raise ValueError('span-fallback unknown doc id')
   if mwt_remaining:raise ValueError('MWT receipt not matched')
   N=sum(nd.values()); A=sum(freq.values()); D=sum(dg.values()); W=sum(wc.values()); X=sum(unknown.values())
   if N!=A+X:raise ValueError('block accounting')
   for k,v in [('docs',raw_docs),('source_words',raw_source_words),('raw_analyzer_words',raw_analyzer_words)]:
    if k in ent and ent[k]!=v:raise ValueError('manifest count mismatch '+k)
   conn.executemany('INSERT INTO counts VALUES (?,?,?,?,?) ON CONFLICT(src,genre,lemma,pos) DO UPDATE SET n=n+excluded.n', [(*k,v) for k,v in freq.items()])
   if sum(un.values())!=X:raise ValueError('unresolved inventory accounting')
   conn.executemany('INSERT INTO uncertain VALUES (?,?,?,?,?) ON CONFLICT(src,genre,lemma,pos) DO UPDATE SET n=n+excluded.n', [(*k,v) for k,v in un.items() if v])
   conn.executemany('INSERT INTO technical VALUES (?,?,?,?,?) ON CONFLICT(src,genre,tag,disposition) DO UPDATE SET n=n+excluded.n', [(*k,v) for k,v in tx.items()])
   conn.execute('INSERT INTO meta VALUES (?,?)',('tech_docs:'+str(bi),json.dumps(tech_docs)))
   conn.executemany('INSERT INTO evidence VALUES (?,?,?,?,?) ON CONFLICT(src,genre,pos,rule) DO UPDATE SET n=n+excluded.n', [(*k,v) for k,v in ev.items()])
   conn.executemany('INSERT INTO denominator VALUES (?,?,?,?,?,?) ON CONFLICT(src,genre) DO UPDATE SET N=N+excluded.N,unknown=unknown+excluded.unknown,docs=docs+excluded.docs,source_words=source_words+excluded.source_words', [(*g,nd[g],unknown[g],dg[g],wc[g]) for g in dg])
   conn.executemany('INSERT INTO exclusions VALUES (?,?,?,?) ON CONFLICT(src,genre,reason) DO UPDATE SET n=n+excluded.n', [(*k,v) for k,v in ex.items()])
   conn.execute('INSERT INTO meta VALUES (?,?)',('fallback:'+str(bi),json.dumps(fallback_hash)))
   conn.execute('INSERT INTO block VALUES(?,?,?,?,?,?,?)',(bi,hs,D,W,N,A,X))
  print(f'block {bi} docs={D} N={N} accepted={A} unconfirmed={X}',flush=True)
 if m.get('complete') and sum(int(json.loads(v)) for v, in conn.execute("SELECT v FROM meta WHERE k LIKE 'tech_docs:%'"))!=len(tech):raise ValueError('technical mask document missing')
 if m.get('complete') and excluded_seen!=set(docmask):raise ValueError('unmatched document exclusions')
 if m.get('complete') and (patches or mask):raise ValueError(f'unmatched sidecars: {len(patches)} patches; {len(mask)} masks')
 if m.get('complete'):
  totals=conn.execute('SELECT SUM(docs),SUM(source_words) FROM block').fetchone()
  for k,v in zip(('expected_docs','expected_source_words'),totals):
   if k in m and m[k]!=v:raise ValueError('corpus manifest totals mismatch '+k)
  conn.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',('complete','true'));conn.commit()
 conn.close()
def export(db,dest,allow_partial=False):
 c=sqlite3.connect(db)
 flag=c.execute("SELECT v FROM meta WHERE k='complete'").fetchone()
 if not flag and not allow_partial:raise ValueError('no certified complete reduction')
 dest.mkdir(parents=True,exist_ok=True)
 d={}
 for s,g,N,U,docs_,nw in c.execute('SELECT * FROM denominator ORDER BY src,genre'):
  d['source_genre',s,g]=(N,U,docs_,nw)
 for kind,sql in [('source','SELECT src,SUM(N),SUM(unknown),SUM(docs),SUM(source_words) FROM denominator GROUP BY src'),('genre','SELECT genre,SUM(N),SUM(unknown),SUM(docs),SUM(source_words) FROM denominator GROUP BY genre')]:
  for key_,*x in c.execute(sql):d[kind,key_,'']=tuple(x)
 totals=c.execute('SELECT SUM(N),SUM(unknown),SUM(docs),SUM(source_words) FROM denominator').fetchone()
 d['overall','','']=tuple(totals)
 specs=[('source_genre','src,genre','src,genre'),('source','src,\'\'','src'),('genre','genre,\'\'','genre'),('overall',"\'\',\'\'","")]
 lpos=Counter()
 with (dest/'french_mixed.lemma_pos.scopes.tsv.gz').open('wb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as f:
  f.write(b'scope\tsource_or_genre\tgenre\tlemma\tupos\tn\tN\tIPM\n')
  for scope,cols,fields in specs:
   s=f'SELECT {cols},lemma,pos,SUM(n) FROM counts GROUP BY '+(fields+',' if fields else '')+'lemma,pos ORDER BY 1,2,3,4'
   t=Counter()
   for a,b,l,p,n in c.execute(s):
    k=scope,a,b; N=d[k][0];t[k]+=n
    f.write(('\t'.join(map(str,(scope,a,b,l,p,n,N,ipm(n,N))))+'\n').encode())
    if scope=='overall':lpos[l,p]=n
   for k,v in d.items():
    if k[0]==scope and t[k]!=v[0]-v[1]:raise ValueError('scope totals mismatch '+str(k))
 summary=Counter(); pp={}
 for (l,p),n in lpos.items():summary[l]+=n;pp.setdefault(l,[]).append((p,n))
 N=totals[0]
 if not N:raise ValueError('zero N')
 with (dest/'french_mixed.lemma.cleaned_ipm6.json').open('w',encoding='utf-8') as ff, (dest/'french_mixed.lemma_main_pos.tsv').open('w',encoding='utf-8') as poso:
  ranked=sorted(summary,key=lambda l:(-max(n for p,n in pp[l]),l))
  ff.write('{\n');poso.write('lemma\tmain_pos\tstatus\tmain_confirmed_n\tother_confirmed_n\tmain_ipm\n')
  first=True; rank=0
  for l in ranked:
   ps=sorted(pp[l],key=lambda q:(-q[1],q[0]));p,n=ps[0];tie=len(ps)>1 and ps[1][1]==n
   poso.write(f'{l}\t{"" if tie else p}\t{"ambiguous_pos" if tie else "confirmed_main_pos"}\t{n}\t{summary[l]-n}\t{"" if tie else ipm(n,N)}\n')
   if tie:continue
   rank+=1
   if not first:ff.write(',\n')
   first=False
   ff.write('  '+json.dumps(str(rank))+': {'+json.dumps(l,ensure_ascii=False)+': '+ipm(n,N)+'}')
  ff.write('\n}\n')
 with (dest/'coverage.json').open('w',encoding='utf8') as ff:json.dump({'language':'fr','provenance':{k:json.loads(v) for k,v in c.execute("SELECT k,v FROM meta WHERE k NOT LIKE 'masked_doc:%' AND k NOT LIKE 'fallback:%' ORDER BY k")},'status':'reduction_complete_quality_not_certified' if flag else 'partial_not_a_frequency_release','overall':dict(zip(['N','unconfirmed','docs','source_words'],totals)),'lemma_pos_rows':len(lpos),'lemmas':len(summary),'block_count':c.execute('SELECT COUNT(*) FROM block').fetchone()[0],'scopes':[dict(scope=k[0],name=k[1],genre=k[2],N=v[0],unconfirmed=v[1],docs=v[2],source_words=v[3]) for k,v in d.items()]},ff,ensure_ascii=False,indent=2)
 with (dest/'french_mixed.confirmation_audit.tsv').open('w',encoding='utf-8',newline='') as af:
  writer=csv.writer(af,delimiter='\t',lineterminator='\n')
  writer.writerow(['source','genre','upos','confirmation_basis','word_occurrences'])
  for xx in c.execute('SELECT src,genre,pos,rule,n FROM evidence ORDER BY src,genre,pos,rule'):writer.writerow(xx)
 audit_sums=dict(((s,g),(ok,no)) for s,g,ok,no in c.execute("SELECT src,genre,SUM(CASE WHEN rule NOT LIKE 'UNCONFIRMED%' THEN n ELSE 0 END),SUM(CASE WHEN rule LIKE 'UNCONFIRMED%' THEN n ELSE 0 END) FROM evidence GROUP BY src,genre"))
 for k,v in d.items():
  if k[0]=='source_genre' and audit_sums.get(k[1:],(0,0))!=(v[0]-v[1],v[1]):raise ValueError('evidence accounting mismatch')
 with (dest/'french_mixed.nonlexical_context_exclusions.tsv').open('w',encoding='utf-8',newline='') as af:
  writer=csv.writer(af,delimiter='\t',lineterminator='\n')
  writer.writerow(['source','genre','verified_context_kind','otherwise_lexical_token_occurrences'])
  for xx in c.execute('SELECT * FROM exclusions ORDER BY src,genre,reason'):writer.writerow(xx)
 files=sorted(p for p in dest.iterdir() if p.is_file() and p.name!='SHA256SUMS')
 (dest/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files))
def main():
 a=argparse.ArgumentParser();a.add_argument('stage',choices=['reduce','export']);a.add_argument('--manifest',type=Path);a.add_argument('--policy',type=Path);a.add_argument('--db',type=Path,required=True);a.add_argument('--out',type=Path);a.add_argument('--patches',type=Path);a.add_argument('--mask',type=Path);a.add_argument('--doc-mask',type=Path);a.add_argument('--test-partial',action='store_true');x=a.parse_args()
 if x.stage=='reduce':aggregate(x.manifest,x.policy,x.db,x.test_partial,x.patches,x.mask,x.doc_mask)
 else:export(x.db,x.out,x.test_partial)
if __name__=='__main__':main()
