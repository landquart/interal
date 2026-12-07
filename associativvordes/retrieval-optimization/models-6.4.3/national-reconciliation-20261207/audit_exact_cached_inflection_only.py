#!/usr/bin/env python3
"""Find exactly cited frozen source form-only readings; no name-to-model inference."""
import argparse,collections,functools,gzip,hashlib,json,sqlite3,zlib
from pathlib import Path
C=collections.Counter
def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x): return hashlib.sha256(x).hexdigest()
POS={k:k for k in ('adj','adv','noun','verb','name','num','prep','conj','det','intj')}
POS.update(adjective='adj',adverb='adv',proper_noun='name',proper='name',preposition='prep',conjunction='conj',determiner='det',interjection='intj',numeral='num')
def registry(root,version,out):
 cache=root/'v107-original-cache'
 meta={p['language']:p for p in json.loads((root/'v107-original-cache-receipt.json').read_text())}
 db={}
 for l,m in meta.items():
  p=cache/m['language_file']
  if sha(p.read_bytes())!=m['cache_sha256']: raise ValueError(f'{l}: cache drift')
  db[l]=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 @functools.lru_cache(None)
 def head(l,w):
  selected=[]
  for line,pos,body,dig in db[l].execute('select line,pos,body_z,sha256 from raw where word=? order by line',(w,)):
   b=zlib.decompress(body)
   if sha(b)!=dig: raise ValueError('original row drift')
   x=json.loads(b)
   if (x.get('word'),x.get('pos'),x.get('lang_code'))!=(w,pos,l): raise ValueError('source identity')
   slots=[]
   for i,s in enumerate(x.get('senses') or ()):
    f=s.get('form_of') or []
    tags=s.get('tags') or []
    bases=[a['word'] for a in f if isinstance(a,dict) and isinstance(a.get('word'),str)]
    slots.append(dict(index=i,id=s.get('id'),forms_of=bases,form_explicit='form-of' in tags and bool(bases) and len(bases)==len(f) and not s.get('alt_of') and w not in bases))
   selected.append(dict(line=line,pos=pos,source_row_sha256=dig,slots=slots))
  return selected
 stats=collections.defaultdict(C); rows=[]; seen={}
 for lane in ('less','cond'):
  p=root/f'active-handoff-v{version}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  seen[lane]=sha(p.read_bytes())
  for r in map(json.loads,gzip.open(p,'rt')):
   if r['kind']!='external' or not r.get('ref'): continue
   l=r['language']; k=r['ref'].split('\t'); w=k[0]; a=head(l,w); mode='literal-untyped-all-pos' if len(k)==1 else 'typed-exact-pos'
   if len(k)>1:
    if k[1] not in POS: stats[(lane,l)]['unsupported_pos_label']+=1; continue
    a=[t for t in a if t['pos']==POS[k[1]]]
   if not a: stats[(lane,l)]['no_identical_frozen_reading']+=1; continue
   n=sum(len(t['slots']) for t in a)
   f=sum(s['form_explicit'] for t in a for s in t['slots'])
   if not f: continue
   exact=[t for t in a if t['slots'] and all(s['form_explicit'] for s in t['slots'])]
   status='all_frozen_slots_explicit_inflections' if len(exact)==len(a) else 'some_frozen_slots_explicit_inflections_keep_other_readings'
   stats[(lane,l)][status]+=1
   rows.append(dict(lane=lane,model=r['model'],language=l,pool_sha256=r['pool_sha256'],rank_ordinal=r['rank_ordinal'],exact_reference=r['ref'],source_edition=meta[l]['edition_sha256'],source_selection=mode,reading_result=status,source_rows=a,frequency_or_admission_changed=False,may_affect_recorded_rank=r['comparator_can_affect_representative'],candidate_source_slots=n,explicit_form_slots=f))
 out.mkdir(exist_ok=True,parents=True)
 d=gzip.compress(''.join(dump(x)+'\n' for x in rows).encode(),mtime=0)
 (out/'original-form-slots.jsonl.gz').write_bytes(d)
 final=dict(rank_exports=seen,coverage=[[list(k),dict(v)] for k,v in sorted(stats.items())],rows=len(rows),artifact_sha256=sha(d),form_only_result_valid_at_source_scope_not_exhaustive_candidate_universe=True)
 (out/'receipt.json').write_text(dump(final)+'\n')
 print(dump(final))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--root',type=Path,required=True);p.add_argument('--version',type=int,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();registry(a.root,a.version,a.out)
