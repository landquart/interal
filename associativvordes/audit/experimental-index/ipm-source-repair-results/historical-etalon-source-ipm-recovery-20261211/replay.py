#!/usr/bin/env python3
"""Verify historical DOCX embedded IPM registers against the locked residual heads."""
import base64,csv,hashlib,io,json,lzma,sys,unicodedata,zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
doc=Path(sys.argv[1]); targets=json.loads(Path(sys.argv[2]).read_text())
assert sum(len(v['heads']) for v in targets.values())==736
assert hashlib.sha256(doc.read_bytes()).hexdigest()=="0c8657147dd23189a2570f2f58c72059e1e520443821a8701834f05f8a7dbc63"
with zipfile.ZipFile(doc) as z:
    root=ET.fromstring(z.read('customXml/item2.xml'))
files={}
for e in root:
    b=base64.b64decode(e.text)
    if e.get('encoding')=='xz-base64': b=lzma.decompress(b)
    assert hashlib.sha256(b).hexdigest()==e.get('sha256')
    files[e.get('name')]=b
assert len(files)==52
def norm(s): return unicodedata.normalize('NFC',s).casefold().strip()
results=[]
for name in ['ipm_per_source.tsv','ipm_per_source_corrected.tsv','ipm_per_source_updated.tsv']:
    rows=list(csv.DictReader(io.StringIO(files[name].decode('utf-8-sig')),delimiter='\t'))
    summary={}
    for source,v in targets.items():
        keys=set(map(norm,v['heads']))
        matched=[r for r in rows if r['corpus_file']==v['file'] and (norm(r['lookup_form']) in keys or norm(r['word']) in keys)]
        positives=[r for r in matched if float(r['ipm_min'] or 0)>0]
        summary[source]={'rows':len(matched),'unique':len({norm(r['lookup_form']) for r in matched}&keys),'status':dict(Counter(r['status'] for r in matched)),'positive_rows':positives,'source_blobs':sorted({r['blob_sha'] for r in matched})}
    results.append({'file':name,'sha256':hashlib.sha256(files[name]).hexdigest(),'rows':len(rows),'matches':summary})
assert sum(r['rows'] for r in results)==100869
assert not any(x['positive_rows'] for r in results for x in r['matches'].values())
print(json.dumps(results,ensure_ascii=False,indent=2))
