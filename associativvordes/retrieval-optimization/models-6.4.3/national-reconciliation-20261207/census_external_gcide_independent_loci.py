#!/usr/bin/env python3
"""Locate independent printed readings for still-unlinked *typed competitors*, not archive admissions."""
import argparse,collections,gzip,hashlib,json,re,tarfile,unicodedata
from pathlib import Path
from audit_english_gcide_historical_cues import ARCH,ENT,ETY,POS,URL,text
from audit_english_gcide_exact_historical_roles import classify
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return map(json.loads,gzip.open(p,'rb'))
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split()).strip(' .,;:!?')
POSMAP={'n.':'noun','a.':'adj','adv.':'adv','v. t.':'verb','v. i.':'verb','v.':'verb','prop. n.':'proper-noun','interj.':'intj'}
DEF=re.compile(rb'<def>(.*?)</def>',re.S|re.I)
def build(census,live,raw,out):
 h=sha(raw.read_bytes());assert h==ARCH
 active={}
 for l in ('less','cond'):
  p=live/l/f'{l}-exact-recorded-competition.jsonl.gz'
  active[l]={ (r['model'],r['ref'],r['rank_ordinal']):r for r in read(p)}
  active[l,'pin']=sha(p.read_bytes())
 wanted=collections.defaultdict(list);stats=collections.Counter()
 for x in read(census):
  if x['language']!='en' or x['kind']!='external':continue
  q=active[x['lane']][x['model'],x['reference'],x['rank_ordinal']]
  assert q['pool_sha256']==x['pool_sha256']
  w,p=x['reference'].split('\t')
  ks={z['reading_key']for z in q['proof_links']}
  for s in x['source_readings']:
   v=s['slot']
   if not v['id'] or not v['glosses'] or v.get('alt_of') or v.get('form_of') or v['id'] in ks or s['existing_proof_links']:continue
   wanted[norm(w),p].append((x,q,s));stats['exact_active_source_slots_examined']+=1
 grouped=collections.defaultdict(list); members={}
 with tarfile.open(raw,'r|xz')as z:
  for f in z:
   if not re.fullmatch(r'gcide-0\.54/CIDE\.[A-Z]',f.name):continue
   b=z.extractfile(f).read();members[f.name]=sha(b);ee=list(ENT.finditer(b));stats['complete_historical_heads_scanned']+=len(ee)
   for i,e in enumerate(ee):
    w=text(e[1]);key=norm(w)
    if not any((key,p) in wanted for p in set(POSMAP.values())):continue
    body=b[e.start():ee[i+1].start()if i+1<len(ee)else len(b)]
    p=POS.search(body);s=ETY.search(body);g0=POSMAP.get(text(p[1]).lower())if p else None
    if not g0 or (key,g0) not in wanted:continue
    g=[dict(slot=j,gloss_sha256=sha(d[1]),normalized_text=norm(text(d[1])))for j,d in enumerate(DEF.finditer(body))]
    grouped[key,g0].append(dict(word=w,member=f.name,offset=e.start(),block_sha256=sha(body),ety=text(s[1])if s else None,
                                 definitions=g,printed_POS=text(p[1]),etymology_sha256=sha(s[1])if s else None))
 assert len(members)==26
 result=[]
 for (w,p),lst in sorted(wanted.items()):
  docs=grouped[w,p]
  for x,q,a in lst:
   s=a['slot']; stats['slots_with_typed_old_dictionary_locus']+=bool(docs)
   if not docs:continue
   # Direct full-gloss equivalence only: whitespace, casing, Unicode and terminal punctuation.
   gg={norm(g)for g in s['glosses']}
   exact=[(d,e)for d in docs for e in d['definitions']if e['normalized_text'] in gg]
   if len(exact)!=1:
    if exact:stats['ambiguous_older_reading_collision']+=1
    continue
   d,e=exact[0]
   stats['unique_printed_definition_same_exact_semantic_scope']+=1
   m=x['model'];nv=m.split(':');pivot=nv[-1] if len(nv)==6 and nv[4]=='latin-pivot' else None
   label=classify(d['ety'],pivot)if d['ety'] and pivot and re.fullmatch('[a-z]+',pivot) else None
   stats['explicit_same_latin_pivot_in_old_definition']+=label=='explicit_Latin_source_for_exact_reading'
   result.append(dict(language='en',lane=x['lane'],model=m,ref=x['reference'],rank_ordinal=x['rank_ordinal'],exact_lexical_reading=s['id'],proof_scope_only=True,
    will_not_use_as_whole_typed_rank_removal=True,scope_if_source_agrees_in_exact_etymology=label,
    source_edition=a['source_edition'],source_line=a['physical_line'],source_slot=s['slot'],source_line_sha256=a['raw_sha256'],
    literal_formation=a['formation_literal'],glosses=s['glosses'],approved_original_archive=dict(url=URL,sha256=ARCH,member=d['member'],byte_offset=d['offset'],block_sha256=d['block_sha256'],
    article_POS=d['printed_POS'],definition_ordinal=e['slot'],definition_sha256=e['gloss_sha256'],etymology_sha256=d['etymology_sha256'],etymology_labeled_role=label),
    recorded_comparison=dict(pool_sha256=q['pool_sha256'],rank_export_sha256=active[x['lane'],'pin'],rank_reference=q['ref'],
        rank_ordinal=q['rank_ordinal'],affects=q['comparator_can_affect_representative']),
    no_admission_inferred=True))
 d=''.join(canon(x)+'\n'for x in result).encode();(out/'exact-older-reading-locations.jsonl').write_bytes(d)
 summary=dict(frozen_gcide_sha256=ARCH,source_member_sha256=members,census_sha256=sha(census.read_bytes()),counts=dict(stats),
    requires_exact_branch_and_membership_separately=True,output_sha256=sha(d),official_source_prose_redistributed=False)
 (out/'exact-older-reading-locations-receipt.json').write_text(canon(summary)+'\n')
 print(canon(stats))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('census','live','raw','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();build(a.census,a.live,a.raw,a.out)
