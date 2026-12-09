#!/usr/bin/env python3
"""Complete source-native itWaC normalization envelope; no absence-to-zero rule."""
import argparse,collections,hashlib,json,tempfile,unicodedata,zipfile,sys
from pathlib import Path
from read_public_7z import member_bytes
PIN="3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd"
BODY="a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138"
def broad(w):
 return "".join(c for c in unicodedata.normalize("NFD",w.lower()) if unicodedata.category(c)!="Mn")
def run(archive,member,targets,out):
 wanted={broad(w) for w in targets};hits=collections.defaultdict(list);n=mass=0;h=hashlib.sha256();rest=b""
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/"it.7z"
  with zipfile.ZipFile(archive) as z,z.open(member) as f,p.open("wb") as g:
   while b:=f.read(1024*1024):g.write(b)
  with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
  for chunk in member_bytes(p):
   h.update(chunk);lines=(rest+chunk).split(b"\n");rest=lines.pop()
   for line in lines:
    a,w=line.rstrip(b"\r").split(b"\t",1);n+=1;cnt=int(a);mass+=cnt;word=w.decode("latin1");k=broad(word)
    if k in wanted:hits[k].append([n,word,cnt])
 assert not rest.strip() and (n,mass,h.hexdigest())==(4724603,1909826324,BODY)
 result={"source_sha256":PIN,"member_sha256":BODY,"rows":n,"export_count_mass":mass,"official_tokens":1909826323,"buckets":dict(sorted(hits.items()))}
 out.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--archive",type=Path,required=True);p.add_argument("--member",default="original.raw");p.add_argument("--targets",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();run(a.archive,a.member,json.loads(a.targets.read_text())["it"],a.out)
