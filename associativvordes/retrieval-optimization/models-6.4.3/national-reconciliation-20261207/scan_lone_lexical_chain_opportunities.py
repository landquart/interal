#!/usr/bin/env python3
"""Locate single-sense exact native derivations against current documented bases in one sealed-source pass."""
import argparse,base64,collections,gzip,json,re,sqlite3,zipfile
from pathlib import Path
from integrate_national_competitor_evidence import load
from attach_v12_documentary_evidence import sha
from reconcile_national_formation import canon,digest,require
from apply_indexed_national_morphology_clusters import CACHES
from build_pinned_national_source_cache import SOURCE_PINS

PARTS={
 '-ness':('adj','noun'),'‑ness':('adj','noun'),
 '-ly':('adj','adv'),'‑ly':('adj','adv'),
 '-ly<id:adverbial>':('adj','adv'),
 '-ability':('verb','noun'),
 '-able':('verb','adj'),
 '-ization':('verb','noun'),
 '-er<id:agent noun>':('verb','noun'),'-er':('verb','noun'),'-ist':('noun','noun'),
 '-less':('noun','adj'),'-ful':('noun','adj'),'-ism':('noun','noun'),
 '-al':('noun','adj'),'-ical':('noun','adj'),'-ic':('noun','adj'),'-ish':('adj','adj'),
}
STOP={'a','an','the','of','or','is','that','be','as','to'}
def norm(w): return re.sub(r"[^a-z]+"," ",w.casefold()).strip()
def ordinary(j):return bool(j.get('glosses')) and not j.get('form_of') and not j.get('alt_of')
def iddict(a):
 b=base64.b64decode(a['raw_base64'],validate=True)
 require(sha(b)==a['raw_sha256'],'sealed physical raw line not verified')
 return json.loads(b)
def comp(d):
 raw=(d.get('etymology_text') or '').strip()
 et=raw.rsplit('\n',1)[-1] if raw.startswith('Etymology tree\n') else raw
 # This rule is deliberately narrow; inherited, alternate, compare,
 # equivalence and names require documentary review rather than inference.
 if not et or '\n' in et or re.search(r'\b(or|compare|from Latin|equivalent|possibly|alternatively)\b',et,re.I):return None
 long=re.fullmatch(r'(?:[Ff]rom )?([A-Za-z][A-Za-z-]*) \+ (-[A-Za-z]+)(?: \([\w, -]+\))?\.?',et)
 if not long:return None
 w,a=long.groups()
 for t in d.get('etymology_templates',[]):
  a0=t.get('args',{})
  kinds=('suffix','suf','affix','af','ety','etymon')
  if t.get('name') not in kinds or a0.get('1')!='en':continue
  pp=[a0.get('2'),a0.get('3')] if not a0.get('2','').startswith(':') else [a0.get('3'),a0.get('4')]
  pp=[(p or '').split('<',1)[0] for p in pp]
  if pp==[w,a] and a in PARTS and PARTS[a][1]==d['pos']:
   return w,a,PARTS[a][0],t
 return None
def sem(d,w,a):
 ss=[x for x in d['senses'] if ordinary(x)]
 if not ss:return []
 nw=norm(w)
 # Definition must explicitly pick the same parent and not an independent use.
 safe={
 '-ness':lambda x: all(y in x.split() for y in ('of','being')) and x.endswith(nw),
 '-ly':lambda x: x in (f'in a {nw} manner',f'in an {nw} manner',f'in the manner of {nw}'),
 '-able':lambda x: norm(d['word']) in x or any(y in x for y in ('can be','able to be','capable of being')),
 '-ability':lambda x: any(y in x for y in ('ability to','capable of','quality of being')),
 '-ization':lambda x: any(y in x for y in ('act of','process of','state of')),
 '-er':lambda x: x.startswith(('one who ','a person who ','a device that ')) and nw in x,
 '-ist':lambda x: x.startswith(('one who ','a person who ','a specialist in ','a practitioner of ')) and nw in x,
 '-less':lambda x: x.startswith(('without ','lacking ','devoid of ')) and nw in x,
 '-ful':lambda x: x.startswith(('full of ','filled with ','containing ')) and nw in x,
 '-ism':lambda x: x.startswith(('the practice of ','the state of ','the quality of ')) and nw in x,
 '-al':lambda x: 'relating to' in x and nw in x,
 '-ical':lambda x: 'relating to' in x and nw in x,
 '-ic':lambda x: 'relating to' in x and nw in x,
 '-ish':lambda x: x.startswith(('somewhat ','rather ','slightly ')) and nw in x,
 }
 if a not in safe:return []
 return [b for b in ss if all(safe[a](norm(x)) for x in b['glosses'])]
def build(home,full,out):
 h=home/'national'; f=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
 require(digest(f)==CACHES['en'] and digest(full)==SOURCE_PINS['en'],'pinned English source edition changed')
 needed={}
 for q in load(h/'active-handoff-v32/prioritized-national-worklist.jsonl.gz'):
  if q['language']!='en' or not q['needs_first_locus'] or not q['lookup_pos']:continue
  needed[q['word'],q['lookup_pos']]=q
 results=[]
 for a in load(f):
  d=iddict(a); k=d['word'],d['pos']; q=needed.get(k)
  if not q:continue
  phrase=comp(d)
  if not phrase:continue
  w,aff,basepos,t=phrase
  for v in sem(d,w,aff):results.append((a,d,q,w,aff,basepos,t,v))
 baseheads={(w,p) for _,_,_,w,_,p,_,_ in results}
 # Scan original only once to distinguish antecedent homographs and archive
 # release info. We do not synthesize reading selectors where unknown.
 heads=collections.defaultdict(list)
 sig=sha(canon(sorted(baseheads)).encode())
 cf=h/f'en-verbatim-parent-search-{sig}.json'
 if cf.is_file():
  data=json.loads(cf.read_text())
  require(data['dictionary_sha256']==SOURCE_PINS['en'] and data['request_sha256']==sig,'parent search cache stale')
  heads.update({(w,pos):v for w,pos,v in data['results']})
 else:
  with gzip.open(full,'rb') as ff:
   for i,b in enumerate(ff,1):
    if b'"lang_code": "en"' not in b and b'"lang_code":"en"' not in b:continue
    j=json.loads(b); k=j.get('word'),j.get('pos')
    if k in baseheads:
     for node in j.get('senses',[]):
      if ordinary(node):heads[k].append(dict(line=i,raw_sha256=sha(b.rstrip(b'\r\n')),glosses=node['glosses'],id=node.get('id')))
  cf.write_text(canon(dict(dictionary_sha256=SOURCE_PINS['en'],request_sha256=sig,results=[(*k,v) for k,v in sorted(heads.items())]))+'\n')
 arch=home/'et11.zip'
 require(digest(arch)=='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72','ET11 archive mismatch')
 with zipfile.ZipFile(arch) as ar:
  archive_pos={v['id']:v['pos'] for line in ar.open('database/lexemes.jsonl') if (v:=json.loads(line))['language']=='en'}
 known=collections.defaultdict(list)
 for lane in ('less','cond'):
  p=h/'live-v32'/f'{lane}.sqlite'
  with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
   for s,m,w,lex,q in db.execute('''select m.id,b.model_id,l.word,l.id,m.payload from binding b join membership m on b.membership_id=m.id
                               join lexical_identity l on l.id=m.lexeme_id where m.language='en' '''):
    j=json.loads(q)
    rr=j.get('source') or {}
    ps=archive_pos.get(lex) or (rr.get('intake_identity') or {}).get('pos') or (rr.get('original_owner_membership') or {}).get('source_reading',{}).get('pos')
    ps={'ADJ':'adj','N':'noun','V':'verb','ADV':'adv'}.get(ps,ps)
    known[lane,m,w,ps].append(dict(scope=s,gloss=j.get('gloss'),first=j.get('documented_first_component'),membership_payload_sha256=sha(q.encode()),sense=j['sense']))
 output=[]; counts=collections.Counter()
 for a,d,q,w,aff,basepos,t,v in results:
  lo=heads[w,basepos]
  for link in q['links']:
   if not (link['status']=='needs_exact_documentary_work' and link['kind']=='external' and link['reference']==d['word']+'\t'+d['pos']):continue
   matched=known[link['lane'],link['model'],w,basepos]
   if not matched:
    counts['no_exact_native_same_model_base']+=1;continue
   state='resolved_explicit_single_dictionary_reading_and_exact_active_gloss'
   if len(lo)!=1:
    state='parent_dictionary_readings_not_unique'
   elif len(matched)!=1:
    state='live_model_antecedent_reading_not_unique'
   elif not matched[0]['gloss'] or norm(matched[0]['gloss']) not in {norm(v) for v in lo[0]['glosses']}:
    state='parent_slot_exact_meaning_alignment_not_established'
   # The two verb nominalization forms need a semantically explicit
   # gloss review even with an apparently unique documented base.
   elif aff not in ('-ness','-ly'):
    state='verb_sense_alignment_pending'
   counts[state]+=1
   output.append(dict(state=state,language='en',word=d['word'],pos=d['pos'],root_model=link['model'],family=link['family'],
                      lane=link['lane'],reference=link['reference'],source=dict(line=a['line'],raw_sha256=a['raw_sha256'],sha256=a['source_sha256']),
                      source_literal_etymology=d['etymology_text'],source_dictionary_gloss=v['glosses'],source_dictionary_sense=v.get('id'),
                      source_typed_template=t,explicit_affix=aff,typed_native_base=w,typed_native_base_pos=basepos,
                      parent_dictionary_readings=lo,live_exact_priors=matched,original_queue_key=link['record_sha256'],
                      no_frequency_admission_or_rank_change=True))
 out.write_text(''.join(canon(v)+'\n' for v in sorted(output,key=lambda q:(q['root_model'],q['word'],q['pos'],q['lane']))))
 print(canon(dict(verified_original_frozen_revision=SOURCE_PINS['en'],exact_typed_derivation_matches=len(results),
           distinct_parent_identity_lookups=len(baseheads),actual_rank_scopes=len(output),counts=dict(counts),sha256=digest(out))))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('home','full','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();build(a.home,a.full,a.out)
