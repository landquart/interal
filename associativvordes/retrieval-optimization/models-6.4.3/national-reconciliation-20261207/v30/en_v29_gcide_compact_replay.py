import json,re,hashlib,tarfile,collections,gzip
from pathlib import Path
w=Path(__file__).parent
a=w/'gcide-0.54.tar.xz'
D=lambda b:hashlib.sha256(b).hexdigest()
ack=D(a.read_bytes())
assert ack=='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
src=w/'en-v28-full-gcide-external-crosswalk.jsonl'
rs=[r for r in map(json.loads,src.open()) if any(h['ety'] for h in r['attestations'])]
by=collections.defaultdict(dict)
for r in rs:
 for p in r['attestations']:
  if not p['ety']:continue
  by[p['member']][p['offset']]=p
out=[]; verify=0
ENT=re.compile(rb'<ent>(.*?)</ent>',re.S|re.I)
ETY=re.compile(rb'<ety>(.*?)</ety>',re.S|re.I)
with tarfile.open(a,'r:xz') as ar:
 for q in ar:
  if q.name not in by:continue
  p=ar.extractfile(q).read(); msha=D(p)
  for off,x in sorted(by[q.name].items()):
   head=ENT.match(p,off); assert head
   next=ENT.search(p,head.end()); end=next.start() if next else len(p)
   data=p[off:end]; assert D(data)==x['raw_sha256']
   e=ETY.search(data); assert e
   out.append(dict(file=q.name,entry_offset=off,entry_byte_length=len(data),entry_sha256=x['raw_sha256'],member_sha256=msha,etymology_offset=off+e.start(1),etymology_length=len(e[1]),etymology_sha256=D(e[1]),case_preserved_printed_head=x['printed_head'],case_preserved_printed_POS=x['printed_pos']))
bundle=w/'en-v29-gcide-compact-237-source-loci.jsonl'
bundle.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in out))
known=collections.Counter()
for f in ('reviewed-english-v28-primary-historical-external-competitor-proof.jsonl','reviewed-english-v29-primary-historical-external-followup.jsonl','en-v29-gcide-historical-root-relative-disagreements.jsonl'):
 for r in map(json.loads,(w/f).open()):
  m=r.get('target_model') or r['model']; k=r['word'],r['pos'],m
  known[k]+=1
print('GCIDE archive',str(a),a.stat().st_size,ack)
print('candidate comparator etymology scopes',len(rs),'unique actual source byte blocks',len(out),'independently verified',len(out),'scope-known prior/new',sum(known[(r['word'],r['pos'],r['model'])]>0 for r in rs))
print('compact locator packet',D(bundle.read_bytes()),bundle.stat().st_size)
