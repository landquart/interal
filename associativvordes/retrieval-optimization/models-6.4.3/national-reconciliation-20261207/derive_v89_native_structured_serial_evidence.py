#!/usr/bin/env python3
"""Find documentary reuse only when an original lexical base reading is unambiguous."""
import argparse,collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
C=collections.Counter
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return map(json.loads,gzip.open(p,'rb'))
def words(x):return ' '.join(x.casefold().split()).strip(' .;:!')
ROLES = {'-ly':('adj','adv'),'-ness':('adj','noun'),'-less':('noun','adj'),'-al':('noun','adj'),
         '-er':('verb','noun'),'-able':('verb','adj'),'-ment':('verb','noun'),'-ship':('noun','noun'),
         '-ism':('noun','noun'),'-ist':('noun','noun'),'-ic':('noun','adj'),'-ial':('noun','adj')}
def templates(j):
 # Parse the source's native structured ety :af records as well as the
 # older affix records. Require a matching unambiguous final source sentence.
 out={}
 for t in j.get('etymology_templates',[]):
  a=t.get('args',{});n=t.get('name');keys={k for k in a if k.isdecimal()}
  if n=='ety' and keys=={'1','2','3','4'} and a['1']=='en' and a['2']==':af':
   stem,sfx=a['3'],a['4']
  elif n in ('suffix','affix','af','suf') and keys=={'1','2','3'} and a['1']=='en':
   stem,sfx=a['2'],a['3']
  else:continue
  if not isinstance(stem,str) or not re.fullmatch(r"[a-z]+(?:[- ][a-z]+)*",stem) or not isinstance(sfx,str):continue
  sfx=re.sub(r"<id:[^<>]+>$","",sfx)
  if sfx in ROLES:out.setdefault((stem,sfx),dict(name=n,args=a))
 if len(out)==1:
  (stem,sfx),t=next(iter(out.items()))
  phrase=re.escape('From '+stem+' + '+sfx+'.')
  if re.search(r'(?m)^'+phrase+r'$',j.get('etymology_text') or ''):return stem,sfx,t
 return None
def meaningful(s,st,sfx):
 # The source supplies both the explicit lexical relation and the slot's
 # hyperlink to the same lexical base, not just approximate gloss overlap.
 links={x[1] for x in s.get('links',[]) if isinstance(x,list) and len(x)==2}
 if st not in links:return False
 a=re.escape(st)
 ger=re.escape(st[:-1]+'ing' if st.endswith('e') and not st.endswith(('ee','ye')) else st+'ing')
 pp=re.escape(st+'d' if st.endswith('e') else st+'ed')
 pat={
   '-ly':rf"in (?:an?|the) {a} (?:manner|way)",
   '-ness':rf"(?:the )?(?:state(?: or quality)?|quality|condition|property) of being {a}(?:; [^.;]+)?",
   '-less':rf"(?:without|lacking|devoid of) (?:any |an? )?{a}",
   '-al':rf"(?:of or |of, or )?(?:relating to|pertaining to) (?:an? |the )?{a}",
   '-ic':rf"(?:of or |of, or )?(?:relating to|pertaining to) (?:an? |the )?{a}",
   '-ial':rf"(?:of or |of, or )?(?:relating to|pertaining to) (?:an? |the )?{a}",
   '-er':rf"(?:one|a person(?: or thing)?|a device) (?:who|that|which) {a}(?:s|es)?",
   '-able':rf"(?:able|capable) (?:to be {pp}|of being {pp})",
   '-ment':rf"(?:the )?(?:action|act|process|result) of {ger}",
   '-ship':rf"(?:the )?(?:status|state|position|rank(?: or period)?|office) of (?:being )?(?:an? |the )?{a}",
   '-ism':rf"(?:the )?(?:practice|doctrine|belief|system|theory) of (?:the )?{a}",
   '-ist':rf"(?:an? |the )?(?:adherent|follower|proponent|practitioner) of (?:the )?{a}"}[sfx]
 return any(re.fullmatch(pat,words(v)) for v in s.get('glosses',[]))
def run(census,joined,raw,active,paths,out):
 with raw.open('rb') as f:require=hashlib.file_digest(f,'sha256').hexdigest()
 if require!=ED:raise ValueError('frozen English exact edition changed')
 revised={(q['lane'],q['model'],q['reference'],q['raw_sha256'],q['physical_line'],q['slot'])for q in read(joined) if q['language']=='en'}
 pending=collections.defaultdict(list); tally=C()
 for x in read(census):
  if x['language']!='en':continue
  for s in x['source_readings']:
   if s['existing_proof_links']:continue
   k=x['lane'],x['model'],x['reference'],s['raw_sha256'],s['physical_line'],s['slot']['slot']
   if k in revised:continue
   pending[s['physical_line']].append((x,s))
 raw_route=[]; wanted=set()
 with gzip.open(raw,'rb') as f:
  for i,s in enumerate(f,1):
   if i not in pending:continue
   j=json.loads(s);b=s.rstrip(b'\r\n')
   for x,a in pending[i]:
    slot=a['slot'];s0=j['senses'][slot['slot']]
    assert sha(b)==a['raw_sha256'] and x['reference']==j['word']+'\t'+j['pos'] and slot['id']==s0['id']
    tally['unaligned_physical_exact_slot_positions']+=1
    t=templates(j)
    if not t:continue
    tally['single_explicit_source_template']+=1
    stem,suffix,_=t
    if not meaningful(s0,stem,suffix):continue
    tally['exact_derived_reading_parent_link_and_definition']+=1
    # Require the derived literal spelling preserves the complete base,
    # including no systematic vowel edits or even final-e restoration.
    if j['word']!=stem+suffix[1:]:continue
    expected=ROLES[suffix]
    if j['pos']!=expected[1]:continue
    if s0.get('form_of') or s0.get('alt_of'):continue
    raw_route.append((x,a,t,expected[0],slot,i))
    wanted.add((stem,expected[0]))
    tally['explicit_original_stem_suffix_exact_gloss_and_link_positions']+=1
 data=collections.defaultdict(list)
 stems={json.dumps(w,ensure_ascii=False).encode()[1:-1] for w,_ in wanted}
 rx=re.compile(rb'"word"\s*:\s*"((?:[^"\\]|\\.)*)"')
 if wanted:
  with gzip.open(raw,'rb') as f:
   for i,s in enumerate(f,1):
    if not any(m.group(1) in stems for m in rx.finditer(s)):continue
    j=json.loads(s);pos=j.get('pos');w=j.get('word')
    if j.get('lang_code')=='en' and (w,pos) in wanted:
     b=s.rstrip(b'\r\n');data[w,pos].append((i,sha(b),j))
 ranked={}
 for l,p in paths.items():
  g=active/l/f'{l}-exact-recorded-competition.jsonl.gz'
  ranked[l]={ (q['model'],q['ref'],q['rank_ordinal']):q for q in read(g)}
 result=[]
 for lane,p in paths.items():
  with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
   for x,a,t,bpos,slot,i in raw_route:
    if x['lane']!=lane:continue
    stem,suffix,t0=t
    candidates=data[stem,bpos]
    if len(candidates)!=1 or len(candidates[0][2]['senses'])!=1:
     tally['homonym_or_multiple_original_base_slots_kept_open']+=1
     continue
    bi,bhash,j0=candidates[0];b0,=j0['senses']
    if b0.get('alt_of') or b0.get('form_of'):
     tally['original_base_is_variant_or_form']+=1
     continue
    gg={words(s)for s in b0.get('glosses',[])}
    if not gg:continue
    b=db.execute('select m.id,m.sense_id,m.payload from binding t join membership m on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where l.word=? and m.language=? and t.model_id=? order by m.id',(stem,'en',x['model'])).fetchall()
    matches=[]
    for mid,si,payload in b:
     d=json.loads(payload)
     if d.get('authority') not in {'exact_confirmed_archive_scope','stage642_admitted_experimental'}:continue
     if words(d.get('gloss','')) not in gg:continue
     if not d.get('documented_first_component'):continue
     matches.append((mid,si,payload,d))
    if len(matches)!=1:
     tally['no_single_exact_current_affix_base_archive_reading']+=1
     continue
    mid,si,pp,d=matches[0]
    q=ranked[lane][x['model'],x['reference'],x['rank_ordinal']]
    assert q['pool_sha256']==x['pool_sha256'] and not any(y['reading_key']==slot['id'] for y in q['proof_links'])
    result.append(dict(language='en',lane=lane,model=q['model'],word=q['ref'].split('\t')[0],pos=q['ref'].split('\t')[1],
        reference=q['ref'],source_edition=ED,source_line=i,source_slot=slot['slot'],source_sha256=a['raw_sha256'],source_sense=slot['id'],
        source_glosses=slot['glosses'],literal_formation=a['formation_literal'],source_structured_later_suffix_template=t0,
        existing_active_older_model_anchor=dict(id=mid,sense=si,word=stem,pos=bpos,first=d['documented_first_component'],
          archived_gloss=d['gloss'],archive_body_sha256=sha(pp.encode()),physical_native_line=bi,physical_native_source_sha256=bhash,
          native_source_sense=b0.get('id'),native_source_glosses=b0.get('glosses',[])),
        exact_rank_row=q,source_scope_only=True,rank_changed=False,membership_admitted=False,frequency_changed=False))
    tally['proved_reusable_documentary_first_formative_positions']+=1
 result.sort(key=lambda t:(t['lane'],t['model'],t['reference'],t['source_line'],t['source_slot']))
 out.mkdir(parents=True,exist_ok=True)
 d=''.join(canon(x)+'\n'for x in result).encode();(out/'exact-unambiguous-base-inheritance-evidence.jsonl').write_bytes(d)
 summary=dict(tally=dict(tally),evidence_sha256=sha(d),no_new_ranking_or_membership=True,
              exact_source_edition=ED,census_sha256=sha(census.read_bytes()),prior_join_sha256=sha(joined.read_bytes()))
 (out/'exact-unambiguous-base-inheritance-receipt.json').write_text(canon(summary)+'\n');print(canon(summary))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('census','joined','raw','active','less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.census,a.joined,a.raw,a.active,{'less':a.less,'cond':a.cond},a.out)
