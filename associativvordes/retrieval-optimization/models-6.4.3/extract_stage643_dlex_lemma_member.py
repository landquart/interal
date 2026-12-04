"""Reproduce the exact dlex v2 lemma TSV via official, checked HTTP ranges."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import re,struct,subprocess,zlib

PIN="62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2"
URL="https://zenodo.org/records/15264903/files/dlex.zip?download=1"
START,STOP,TOTAL=193373,12716050,2164015221
BLOCK=4_500_000

def checked_fragment(path,headers,begin,last):
    h=headers.read_text(encoding="iso-8859-1").replace("\r","")
    actual=re.findall(r"^content-range: bytes (\d+)-(\d+)/(\d+)$",h,re.I|re.M)
    final_status=re.findall(r"^HTTP/[\d.]+\s+(\d{3})\b",h,re.M)
    if final_status[-1:]!=["206"] or not actual or tuple(map(int,actual[-1]))!=(begin,last,TOTAL) or path.stat().st_size!=last-begin+1:
        raise ValueError(f"server did not return exact range {begin}-{last}")
    return path

def fetch_fragment(temp,begin,last):
    h=temp/f"{begin}.headers";o=temp/f"{begin}.bin"
    subprocess.run(["curl","-fsSL","--retry","1","--max-time","50","-D",str(h),"-H",f"Range: bytes={begin}-{last}",
                    URL+f"&lemma_member_range={begin}-{last}","-o",str(o)],check=True)
    return checked_fragment(o,h,begin,last)

def extract(parts,out):
    zip_part=b"".join(p.read_bytes() for p in parts)
    if len(zip_part)!=STOP-START+1:raise ValueError("incomplete or overlong range bytes")
    magic,version,flags,method,_,_,crc,cs,us,nl,el=struct.unpack("<IHHHHHIIIHH",zip_part[:30])
    met=(magic,flags,method,crc,cs,us,nl,el)
    if met!=(0x04034b50,0,8,0xe7b13cf0,12522065,139625093,17,28) or zip_part[30:30+nl]!=b"dlex/data/lem.tsv":
        raise ValueError("wrong ZIP local member metadata")
    start=30+nl+el
    raw=zlib.decompress(zip_part[start:start+cs],-15)
    if len(raw)!=us or zlib.crc32(raw)!=crc or sha256(raw).hexdigest()!=PIN:raise ValueError("exact original lemma member cannot be attested")
    out.write_bytes(raw)

def run(out,offline=None):
    if offline:
        extract(offline,out)
        return
    with TemporaryDirectory() as d, ThreadPoolExecutor(3) as pool:
        x=Path(d)
        jobs=[pool.submit(fetch_fragment,x,a,min(a+BLOCK-1,STOP)) for a in range(START,STOP+1,BLOCK)]
        extract([j.result() for j in jobs],out)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__,epilog=f"Default official source: {URL}; bytes {START}-{STOP}. Optional offline pieces are always CRC/SHA checked.")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--offline-parts",type=Path,nargs="+")
    a=p.parse_args()
    run(a.out,a.offline_parts)
