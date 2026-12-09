#!/usr/bin/env python3
"""Check exact spelling preimages and published source rows for separate EN POS scopes."""
import argparse,collections,decimal,gzip,hashlib,html,json,re,unicodedata
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('bnc','frequency-root','source-lock','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={'edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5','bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'}
assert all(sha(a.bnc/k)==v for k,v in pins.items())
assert sha(a.source_lock)=='d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
def norm(s):return unicodedata.normalize('NFC',s.casefold()).replace('‐','-').replace('‑','-')
groups={x:{x+suffix for suffix in ('','s','ed','ing')}|{y+suffix for suffix in ('','s','ed','ing')}
 for x,y in [('fanac','fan-ac'),('undercurrent','under-current'),('aftermarket','after-market')]}
lookup=json.loads(gzip.decompress((a.bnc/'en_lookup.gz').read_bytes()))
pre={k: forms|{norm(x) for x,v in lookup.items() if isinstance(v,str) and norm(v) in forms} for k,forms in groups.items()}
wanted=set.union(*pre.values())
targets=set.union(*groups.values())
raw=collections.defaultdict(list); tagged=collections.defaultdict(collections.Counter)
with (a.bnc/'bnc-clean2.num').open(encoding='utf8') as f:
 for i,line in enumerate(f,1):
  w,n,*_=line.split()
  for k,forms in pre.items():
   if norm(w) in forms:raw[k].append([i,w,int(n)])
assert i==109083
tag=re.compile(rb'<w\b(?P<attrs>[^>]*)>\s*(?P<token>(?:fan|under|after)[^<\s]*|[^<\s]*&[^<\s]*)\s*</w>',re.I)
attr=re.compile(rb'([A-Za-z5]+)="([^"]*)"')
docpat=re.compile(r'download/Texts/[^/]+/[^/]+/[^/]+\.xml\Z')
manifest=[];docset=collections.defaultdict(set)
with ZipFile(a.bnc/'edition.zip') as z:
 names=sorted(n for n in z.namelist() if docpat.fullmatch(n))
 assert len(names)==4049
 for n in names:
  b=z.read(n);manifest.append([n,hashlib.sha256(b).hexdigest()])
  for m in tag.finditer(b):
   w=norm(html.unescape(m['token'].decode('utf-8')).strip())
   if w not in wanted:continue
   at={k.decode():html.unescape(v.decode('utf-8')) for k,v in attr.findall(m['attrs'])}
   for k,forms in pre.items():
    if w in forms:
     tagged[k][w,at.get('pos','?'),at.get('c5','?')]+=1
     docset[k].add(n)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
mhash=hashlib.sha256((canonical(manifest)+'\n').encode()).hexdigest()
assert mhash=='63ec7372b42daa518235a759287dd7fddc0b7122eda9070472482396fa2543fa'
src={}
for e in json.loads(a.source_lock.read_bytes())['sources']:
 if not e['id'].startswith('en/'):continue
 path=a.frequency_root/e['id']; assert sha(path)==e['sha256']
 rows=json.loads(path.read_bytes(),parse_float=decimal.Decimal)
 src[e['id']]={k:{w:[r,str(v)] for r,g in rows.items() for w,v in g.items() if norm(w) in t} for k,t in groups.items()}
assert len(src)==4
out={'schema':'stage643-v181-d123-named-BNC-spelling-and-POS-diagnostics/1','original_documents':len(names),'xml_manifest_sha256':mhash,'pins':pins,
     'v181_scope_ids':{'fanac':[527868,0],'undercurrent':[81514,0],'aftermarket':[133145,0]},
     'target_groups':{k:{'named_forms':sorted(groups[k]),'included_lookup_preimages':sorted(pre[k]),'legacy_loci':raw[k],
                         'xml_tag_surface_counts':[[*keys,v] for keys,v in sorted(tagged[k].items())],
                         'xml_documents_with_matches':len(docset[k]),
                         'published_rows_by_approved_source':{sid:d[k] for sid,d in src.items()},
                         'zero_for_named_BNC_word_tokens_only':not tagged[k] and not raw[k]} for k in sorted(groups)},
     'xml_POS_not_an_automatic_approved_contract':True,'absent_nonBNC_rows_not_treated_as_zero':True,
     'full_lexeme_or_sense_frequency_not_certified':True,'ranking_written':False,'canonical_changes':False}
a.output.write_text(canonical(out)+'\n')
