"""Recreates small addressed morphology receipts from original national databases (not the databases themselves)."""
from pathlib import Path
import gzip,hashlib,json
H=Path('.');take={'eng':[2766,887],'fra':[294,3427,21554],'spa':[314,582],'ita':[827,1660,37814,38573],'rus':[6703,78402,16309],'deu':[21541,12537]}
data={}
for l,ixs in take.items():
 f=H/(l+'.derivational.v1.tsv');b=f.read_bytes();ls=b.splitlines();data[l]=dict(source_sha=hashlib.sha256(b).hexdigest(),lines=[dict(row=i,fields=ls[i-1].decode().split('\t'),row_sha=hashlib.sha256(ls[i-1]).hexdigest()) for i in ixs])
db=H/'r38-sources.private/de-DErivBase.tsv.gz';ds={}
for i,line in enumerate(gzip.open(db,'rb'),1):
 if i in (488543,488544,488553,488556):ds[str(i)]=line.decode().rstrip('\n').split('\t')[:8]
assert ds['488544'][6]==ds['488543'][0]==ds['488553'][6] and ds['488556'][6]==ds['488553'][0]
(H/'r48-organ-evidence.json').write_text(json.dumps({'national_morphynet':data,'uder_de':ds,'pinned_uder_gz':hashlib.sha256(db.read_bytes()).hexdigest()},sort_keys=True,ensure_ascii=False,indent=2)+'\n')
