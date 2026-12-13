"""Offline recovery of source SQLite from pinned Git blobs."""
import hashlib,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE='ca1942ea31f7d1bf9e93378b085bff0f423983b4bac06d76e64ecb0863745a39'
def checksum(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def unpack(out):
    if out.exists():raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp=Path(tmp)
        rows=(ROOT/'parts.sha256').read_text().splitlines()
        if len(rows)!=63:raise ValueError('incomplete manifest')
        with (tmp/'base.zst').open('wb') as f:
            for i,line in enumerate(rows):
                h,name=line.split()
                if name!=f'parts/d414.zst.{i:03d}':raise ValueError(name)
                data=(ROOT/name).read_bytes()
                if hashlib.sha256(data).hexdigest()!=h:raise ValueError(name)
                f.write(data)
        subprocess.run(['zstd','-qd',tmp/'base.zst','-o',tmp/'base.db'],check=True)
        if checksum(tmp/'base.db')!=BASE:raise ValueError('wrong database')
        (tmp/'base.db').rename(out)
if __name__=='__main__':unpack(Path(sys.argv[1]))
