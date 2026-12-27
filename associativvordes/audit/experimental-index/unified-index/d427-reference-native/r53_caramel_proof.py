"""Combine small receipts already extracted from the 30 published rank JSON objects; do not redistribute raw word lists."""
from pathlib import Path
import json,gzip,hashlib
a,b=[json.load(open('r53-'+t+'-freq.local.json')) for t in ('legacy','new')];assert a['commit']==b['commit'];a['files']=sorted(a['files']+b['files'],key=lambda x:(x['language'],x['file']))
a['additional_national_forms']={}
for k,n in [('deu',7990),('rus',45976),('eng',14316)]:
 data=Path(k+'.derivational.v1.tsv').read_bytes().splitlines();row=data[n-1]
 a['additional_national_forms'][k]=dict(line=n,fields=row.decode().split('\t'),row_sha256=hashlib.sha256(row).hexdigest())
Path('r53-caramel-proof.json.gz').write_bytes(gzip.compress(json.dumps(a,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0))
