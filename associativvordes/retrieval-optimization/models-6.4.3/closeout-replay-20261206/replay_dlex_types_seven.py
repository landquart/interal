"""Reproduce the selected dlexDB v2 typed rows with a no-storage source scan."""
import concurrent.futures as cf
from collections import defaultdict
import hashlib
import json
import sys
from urllib.request import Request, urlopen
import zlib

START, COMPRESSED, PLAIN, ARCHIVE = 12722738, 1152644718, 4582863509, 2164015221
CHUNK, DEN = 96000000, 122322977
SOURCE = "https://zenodo.org/records/15264903/files/dlex.zip?download=1"
PIN = "af283aec1c8c7e2953e4db389d014dfd438211ed7216bd8cfb58ad6b547fae37"
TOTALS = dict(zip("heterozygot juridisch indigniert heterotroph ridikül ferromagnetisch körperbetont".split(), (82,80,36,28,27,9,2)))

def fetch(r):
    i,a,b=r
    u=SOURCE+f"&rangePart643=exact-stream-v2-{i}"
    h={"Range":f"bytes={a}-{b}","Accept-Encoding":"identity","User-Agent":"Interal source reproducibility validation"}
    with urlopen(Request(u,headers=h),timeout=85) as f:
        assert f.status==206 and f.headers.get("Content-Range")==f"bytes {a}-{b}/{ARCHIVE}"
        x=f.read(b-a+2)
    assert len(x)==b-a+1
    return x

def verify():
    wanted={x.encode() for w in TOTALS for x in (w,w.capitalize(),w.upper())}
    limits=[(i,a,min(a+CHUNK,START+COMPRESSED)-1) for i,a in enumerate(range(START,START+COMPRESSED,CHUNK))]
    z=zlib.decompressobj(-15)
    sh,ch=hashlib.sha256(),hashlib.sha256()
    crc=cn=un=ln=0
    carry=b""
    rows=defaultdict(list)
    def consume(p,final=False):
        nonlocal crc,un,ln,carry
        crc=zlib.crc32(p,crc)
        un+=len(p)
        sh.update(p)
        q=(carry+p).split(b"\n")
        carry=q.pop()
        if final and carry:
            q.append(carry)
            carry=b""
        for b in q:
            ln+=1
            t=b.split(b"\t",9)
            assert len(t)>=9
            if ln==1:
                assert t[:5]==[b"typ_cit",b"typ_len",b"pos_tag",b"lem_cit",b"lem_len"]
                continue
            if t[3] not in wanted:
                continue
            pos=t[2].lower().decode("ascii")
            n=int(t[7])
            other=t[9].split(b"\t",12)
            total=int(other[10])
            lemma=t[3].decode()
            assert abs(float(t[8])-n*1e6/DEN)<=1e-6 and abs(float(other[11])-total*1e6/DEN)<=1e-6
            rows[lemma].append([ln,t[0].decode(),lemma,pos,n,total,hashlib.sha256(b+b"\n").hexdigest()])
    with cf.ThreadPoolExecutor(3) as pool:
        future={i:pool.submit(fetch,limits[i]) for i in range(3)}
        for i in range(len(limits)):
            x=future.pop(i).result()
            if i+3<len(limits):
                future[i+3]=pool.submit(fetch,limits[i+3])
            cn+=len(x)
            ch.update(x)
            for off in range(0,len(x),1<<20):
                p=x[off:off+(1<<20)]
                while p:
                    consume(z.decompress(p,4<<20))
                    p=z.unconsumed_tail
                assert not z.unused_data
            print(i+1,len(limits),cn,un,ln,file=sys.stderr,flush=True)
    consume(z.flush(),final=True)
    assert (cn,un,crc,sh.hexdigest(),ln,z.eof)==(COMPRESSED,PLAIN,0x4a166c25,PIN,2732349,True)
    assert ch.hexdigest()=="05d6616a5fac3334c7f507673c5e0a4b32b15cf20971596760612c5299929f3f"
    assert set(rows)==set(TOTALS) and sum(map(len,rows.values()))==37
    for w,rr in rows.items():
        assert {r[5] for r in rr}=={TOTALS[w]} and sum(r[4] for r in rr)==TOTALS[w] and {r[3] for r in rr}<={"adja","adjd"}
    return dict(compressed_bytes=COMPRESSED,compressed_sha256=ch.hexdigest(),uncompressed_bytes=PLAIN,
                crc32=hex(crc),sha256=sh.hexdigest(),lines=ln,selected_rows=dict(sorted(rows.items())),raw_lemma_counts=TOTALS)

if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,sort_keys=True))
