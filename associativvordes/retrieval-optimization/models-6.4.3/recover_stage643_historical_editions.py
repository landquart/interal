"""Recover exact frozen editions for pending historical routes; locator evidence only."""
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json, tempfile, urllib.request, zipfile, time, sys
from audit_stage643_med_short_routes import MIRROR, XML_PIN, matches, key
from audit_ducange_exact_absent_classical_donors import SRC, scan, latin
W=Path(__file__).parent
rows=json.loads((W/'stage643-historical-edition-recovery-input.json').read_text())
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def write(name,obj):
    (out/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def download(url,p):
    req=urllib.request.Request(url,headers={'User-Agent':'Interal lexicographic research; edition recovery'})
    with urllib.request.urlopen(req,timeout=60) as r,p.open('wb') as f:
        while chunk:=r.read(1024*1024):f.write(chunk)
def med(d):
    try:
        p=d/'med.zip';download(MIRROR,p)
        with zipfile.ZipFile(p) as z:
            candidates=[]
            for i in z.infolist():
                if i.is_dir() or i.file_size>200_000_000:continue
                data=z.read(i)
                if sha256(data).hexdigest()==XML_PIN:candidates.append((i.filename,data))
            if len(candidates)!=1:raise ValueError('frozen MED index not recovered')
        name,raw=candidates[0]; targets={key(h) for l,h in rows if l=='enm'}
        loc,n,_=matches(raw,targets)
        write('med.json',dict(source=MIRROR,edition_pin=XML_PIN,member=name,entries_scanned=n,lookup_count=len(targets),records=[dict(route=[l,h],locators=loc[key(h)],full_entry_sense_not_verified=True) for l,h in rows if l=='enm'],status='exact_edition_verified'))
    except Exception as e:write('med.json',dict(status='source_not_recovered',error=str(e),source=MIRROR))
def dc(d):
    pinned=json.loads((W/'stage643-ducange-exact-alternative-medieval-coverage-receipt.json').read_text())['medieval_source_files']
    targets={latin(h).replace('-','') for l,h in rows if l.startswith('la')}
    # Exact same publisher head normalization as the earlier frozen-edition audit.
    names=sorted({v[0].upper()+'.xml' for v in targets if v and v[0].upper()+'.xml' in pinned}|{'V.xml','U.xml'} & pinned.keys())
    # Historical Latin u/v normalization may place either form in any volume. Scan the full frozen collection.
    names=sorted(pinned)
    def one(name):
        p=d/name
        try:
            download(SRC+name,p)
            if sha256(p.read_bytes()).hexdigest()!=pinned[name]['publisher_file_sha256']:raise ValueError('edition checksum mismatch')
            return p,None
        except Exception as e:return None,dict(file=name,error=str(e))
    with ThreadPoolExecutor(max_workers=6) as pool:ans=list(pool.map(one,names))
    good=[p for p,e in ans if p];errors=[e for p,e in ans if e]
    loc,vol,n=scan(good,targets)
    write('ducange.json',dict(source=SRC,status='exact_edition_verified' if not errors else 'partial_exact_edition',errors=errors,volumes=vol,entries_scanned=n,lookup_count=len(targets),records=[dict(route=[l,h],locators=loc.get(latin(h).replace('-',''),[]),full_entry_sense_not_verified=True,negative_complete=not errors) for l,h in rows if l.startswith('la')]))
with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
    with ThreadPoolExecutor(max_workers=2) as pool:
        f=pool.submit(med,Path(a));g=pool.submit(dc,Path(b));f.result();g.result()
