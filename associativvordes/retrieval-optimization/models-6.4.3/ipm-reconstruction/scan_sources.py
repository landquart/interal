#!/usr/bin/env python3
"""Replay source-native frequency records for every requested head. Retains raw rows and mass,
without claiming that a spelling or annotated POS bucket is a disambiguated lexeme."""
import argparse,collections,csv,hashlib,io,json,lzma,gzip,os,sys,tarfile,tempfile,unicodedata,zipfile
from pathlib import Path
from decimal import Decimal
def nfc(s):return unicodedata.normalize("NFC",s)
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
def sha(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def scan(source,spec,targets,root,out):
    lang=spec["language"]; wanted=set(targets[lang]); folded={w.casefold() for w in wanted}
    # Exact spellings kept; folded aliases are separate evidence and not automatically merged.
    hit=collections.defaultdict(list); totals=collections.Counter(); tags=collections.Counter()
    def row(j,w,t,value,kind,extra=None):
        w=nfc(w)
        if w.casefold() in folded:
            hit[w].append([j,t,str(value),kind,extra])
        totals["parsed_rows"]+=1
        if t:tags[t]+=1
    def addcount(j,w,t,n,kind="count",extra=None):
        if n<0:raise ValueError("negative count")
        totals["count_mass"]+=n
        row(j,w,t,n,kind,extra)
    with zipfile.ZipFile(root/f'github-actions-artifact-{spec["artifact"]}.zip') as z:
      with tempfile.TemporaryDirectory(dir=out) as td:
        p=Path(td)/"original"
        with z.open(spec["member"]) as f,p.open("wb") as g:
          while b:=f.read(1024*1024):g.write(b)
        if sha(p)!=spec["sha256"]:raise ValueError("raw SHA mismatch: "+source)
        if "/hermit_" in source:
          for j,line in enumerate(p.open("rb"),1):
            w,n=line.rstrip().rsplit(maxsplit=1);addcount(j,w.decode("utf8"),None,int(n),"surface_count")
        elif "/bnc-" in source:
          for j,line in enumerate(p.open("rb"),1):
            w,n,n2,*rest=line.rstrip(b"\r\n").split(b"\t")
            addcount(j,w.decode("utf8"),None,int(n),"surface_count",{"secondary_count":int(n2)})
            totals["secondary_count_mass"]+=int(n2)
        elif "/es_wordlist" in source:
          with tarfile.open(p,"r:gz") as t:
            members=[m for m in t if m.isfile() and m.name.endswith("es_wordlist.json")]
            if len(members)!=1:raise ValueError("SLR member")
            def pairs(x):
                for j,(w,n) in enumerate(x,1):addcount(j,w,None,int(n),"surface_count")
                return None
            json.load(t.extractfile(members[0]),object_pairs_hook=pairs)
        elif "/corpes_" in source:
          for j,line in enumerate(p.open(encoding="utf-8-sig"),1):
            a=line.rstrip("\r\n").split("\t")
            # Only lemma/POS summary rows, not their component form rows.
            if len(a)!=9 or not a[0].strip().rstrip(".").isdigit():continue
            w,t=a[2].strip(),a[4].strip(); n=int(a[5].strip());v=Decimal(a[6].strip().replace(",","."))
            totals["count_mass"]+=n;row(j,w,t,v,"publisher_ipm",{"count":n,"rank":a[1].strip()})
        elif "/lifcach_" in source:
          with zipfile.ZipFile(p) as inner:
            names=[n for n in inner.namelist() if n.lower().endswith(".csv")]
            if len(names)!=1:raise ValueError("LIFCACH member")
            with inner.open(names[0]) as g:
              for j,a in enumerate(csv.reader(io.TextIOWrapper(g,encoding="cp1252",errors="strict")),1):
                if j==1:continue
                if len(a)<4:raise ValueError("LIFCACH short row")
                n=int(a[2].replace(",",""))
                if a[0]=="_ALL_":totals["publisher_denominator"]=n;continue
                addcount(j,a[0],a[1],n,"native_count",{"published_ipm":a[3]})
        elif "/lexique" in source:
          repeated={}
          for j,a in enumerate(csv.DictReader(p.open(encoding="utf-8-sig",newline=""),delimiter="\t"),2):
            key=(nfc(a["lemme"]),a["cgram"]); val=Decimal(a["freqlemlivres"].replace(",","."))
            if key in repeated:
              if repeated[key]!=val:raise ValueError("conflicting Lexique lemma POS")
              totals["duplicate_views"]+=1;continue
            repeated[key]=val
            row(j,key[0],key[1],val,"publisher_ipm",{"lemma_total_repeated_on_forms":True})
        elif "/lexik." in source:
          with gzip.open(p,"rt",encoding="utf8",newline="") as g:
            for j,a in enumerate(csv.DictReader(g,delimiter="\t"),2):
              w=a["lemme"];t=a["upos"];v=a["freq_wikipedia"].strip()
              if not v:totals["missing_published_frequency"]+=1;continue
              row(j,w,t,Decimal(v.replace(",",".")),"publisher_ipm",{"native_id":a["id_lemme"]})
        elif "/dlexdb" in source:
          with p.open(encoding="utf8") as g:
            h=g.readline().rstrip("\r\n").split("\t");assert h[:4]==["lem_cit","lem_len","lem_freq_abs","lem_freq_nor"]
            for j,line in enumerate(g,2):
              a=line.rstrip("\r\n").rsplit("\t",7)
              if len(a)!=8:raise ValueError("dlexdb format at "+str(j))
              n=int(a[2]);totals["count_mass"]+=n
              row(j,a[0],None,Decimal(a[3]),"publisher_ipm",{"count":n,"rank":a[6]})
        elif "/rnc-" in source or "/ruwac." in source:
          with lzma.open(p,"rt",encoding="utf8") as g:
            for j,line in enumerate(g,1):
              a=line.rstrip("\r\n").split("\t")
              if len(a)!=5:raise ValueError("Sharoff row")
              w,t=a[0].rsplit("_",1) if "_" in a[0] else (a[0],None);n=int(a[1]);n2=int(a[2])
              addcount(j,w,t,n,"native_count",{"secondary_count":n2})
              totals["secondary_count_mass"]+=n2
        elif "/sorted." in source:
          from read_public_7z import member_bytes
          rest=b""; j=0; body=hashlib.sha256()
          for b in member_bytes(p):
            body.update(b);lines=(rest+b).split(b"\n");rest=lines.pop()
            for line in lines:
              if not line.strip():continue
              a,w=line.rstrip(b"\r").split(b"\t",1);j+=1
              # WaCky original export uses ISO-8859-1.
              addcount(j,w.decode("latin1"),None,int(a),"native_count")
          if rest.strip():raise ValueError("unparsed WaC end")
          totals["member_sha256"]=body.hexdigest()
        else:raise ValueError("unrecognized source")
    result={"source_id":source,"source":spec,"totals":dict(totals),"pos_tags":dict(tags),
            "heads":dict(hit),"exact_target_words":len(wanted),"exact_matched_words":len(wanted&hit.keys()),
            "casefold_only_words":sum(w not in wanted for w in hit)}
    dest=out/(source.replace("/","__")+".json")
    tmp=dest.with_suffix(".tmp");tmp.write_text(canon(result),encoding="utf8");tmp.replace(dest)
    print(source,totals["parsed_rows"],len(hit),dict(totals),flush=True)
    return result
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--manifest",type=Path,required=True);ap.add_argument("--targets",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);ap.add_argument("--match",default="");a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for s,x in sorted(json.loads(a.manifest.read_text()).items()):
      if a.match in s:scan(s,x,json.loads(a.targets.read_text()),a.root,a.out)
