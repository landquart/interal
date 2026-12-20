#!/usr/bin/env python3
"""CORAAL DCB conversational-only alternate corpus packet. Inputs must be downloaded from ORAAL."""
import collections,csv,datetime,io,json,pathlib,re,tarfile
import zstandard as zstd
from packets import packet,checksum,sha

DATA="https://lingtools.uoregon.edu/coraal/dcb/2018.10.06/DCB_textfiles_2018.10.06.tar.gz"
META="https://lingtools.uoregon.edu/coraal/dcb/2018.10.06/DCB_metadata_2018.10.06.txt"
LICENSE="https://creativecommons.org/licenses/by-nc-sa/4.0/"
CREDIT="Tyler Kendall, Minnie Quartey, Charlie Farrington, Jason McLarty, Shelby Arnson, and Brooke Josler. 2018. The Corpus of Regional African American Language: DCB (Washington DC 2016). Version 2018.10.06. Eugene, OR: The Online Resources for African American Language Project. https://oraal.github.io/coraal-components"
# Remove only publication markup and timings; maintain all lexical segments and source redactions.
NONWORDS=re.compile(r"<[^>]*>|\((?:pause\b[^)]*|laughing|whispered|atypical pronunciation)\)|/(?:\?+|inaudible|unintelligible)/",re.I)
REDACT=re.compile(r"/RD-[A-Z0-9-]+/")
def clean(s):
    s=NONWORDS.sub("",s)
    s=REDACT.sub("…",s)
    s=s.strip(" \t")
    return " ".join(s.split()) if s and not re.fullmatch(r"[\s\[\]\-]+",s) else ""

def dcb():
    archive=pathlib.Path("CORAAL-DCB.tgz")
    metadata=pathlib.Path("CORAAL-DCB-metadata.tsv")
    pairs={archive:"77331dd56ed5ab1b3d9ae5a4833cdf5fd8174e8c1752439d817124e787fe22d5",
           metadata:"f705126709b364e915877108028f9eaf831f6f7c857dcdb93dfe26a3a193d913"}
    for p,s in pairs.items():
        if checksum(p)!=s: raise ValueError(f"{p}: digest mismatch")
    dates=collections.defaultdict(set)
    with metadata.open(encoding="utf-8-sig",newline="") as src:
        for row in csv.DictReader(src,delimiter="\t"):
            d=(row.get("Date.of.Interview") or "").strip()
            for f in ("%m/%d/%y","%m/%d/%Y","%Y-%m-%d"):
                try:
                    d=datetime.datetime.strptime(d,f).date().isoformat()
                    dates[row["CORAAL.File"]].add(d); break
                except ValueError: pass
    out=pathlib.Path("conversation-coraal-dcb.jsonl.zst")
    tmp=out.with_suffix(".zst.part")
    counts=collections.Counter()
    seen=set()
    with zstd.ZstdCompressor(level=7).stream_writer(tmp.open("wb")) as o,tarfile.open(archive,"r|gz") as t:
        for m in t:
            key=pathlib.PurePosixPath(m.name).stem
            if not (m.isfile() and re.fullmatch(r"DCB_se\d+_ag\d+_[fm]_\d+_\d+",key)):
                if m.isfile() and not key.startswith("._"): counts["excluded_nonconversational_path"]+=1
                continue
            b=t.extractfile(m).read()
            pd=dates[key]
            date=next(iter(pd)) if len(pd)==1 else None
            if not date: counts["unresolved_date"]+=1
            prev=None
            turns=[]
            parts=[]
            def finish():
                if parts:
                    turns.append(" ".join(parts))
                    parts.clear()
            for row in csv.DictReader(io.StringIO(b.decode("utf-8-sig")),delimiter="\t"):
                speaker=row.get("Spkr")
                if not speaker: raise ValueError(f"{m.name}: missing speaker")
                text=clean(row["Content"])
                if not text:
                    counts["nonlexical_markup_rows"]+=1
                    continue
                if speaker!=prev:
                    finish(); prev=speaker
                parts.append(text)
            finish()
            row=packet(f"coraal-dcb:{key}","\n\n".join(turns),"CORAAL/DCB-2018.10.06","conversation",
               "https://lingtools.uoregon.edu/coraal/",date,"US","CC-BY-NC-SA-4.0",author=None,
               attribution=CREDIT,license_url=LICENSE,transcript_type="unscripted sociolinguistic interview",
               modification="Source content column extracted into full released transcript; turn boundaries rendered as paragraphs; nonlexical markup stripped and original anonymization marks shown as ellipsis.",
               origin={"download":DATA,"dates":META,"member":m.name,"input_sha256":sha(b)})
            if row["sha256"] in seen or not row["words"]:
                counts["empty_or_duplicate"]+=1; continue
            seen.add(row["sha256"])
            counts["documents"]+=1
            counts["words"]+=row["words"]
            o.write((json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n").encode())
    tmp.replace(out)
    report={"input_sha256":{str(p):s for p,s in pairs.items()},"data":dict(counts),"out":{"bytes":out.stat().st_size,"sha256":checksum(out)}}
    pathlib.Path("coraal.stats.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    dcb()
