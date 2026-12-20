#!/usr/bin/env python3
"""Stage 1 only: convert exact local OANC/ParlaMint releases to candidate JSONL/Zstd.
Usage: python packets.py [oanc|hansard|all] --directory PATH
Requires Python 3 and zstandard. No tar members are unpacked to disk.
"""
import argparse, collections, contextlib, hashlib, io, json, pathlib, re, tarfile
import xml.etree.ElementTree as ET
import zstandard as zstd

TOKEN=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
OANC="https://github.com/nancyide/anc-website/releases/download/datasets-2026-09-25/OANC_GrAF.tgz"
OANC_LICENSE="https://anc.org/OANC/license.txt"
OPL="https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/"
PM="https://www.clarin.si/repository/xmlui/handle/11356/1859"
PM_ARCHIVE="https://www.clarin.si/repository/xmlui/bitstream/handle/11356/1859/ParlaMint-GB.tgz?isAllowed=y&sequence=14"
OANC_SHA="8ae47447ab7a8903baa09b6df1d9b6757ebd8a3a305adc6489cc5dfa217c7d19"
PM_SHA="b4fdd392eb6462532048c55e5c49fa4e6fbc84aa905ba5625a3318e1fdab6ee6"
XML="{http://www.w3.org/XML/1998/namespace}"
TEI="{http://www.tei-c.org/ns/1.0}"
MAP={"switchboard":"conversation","charlotte":"conversation","slate":"journalism"}
CHANGE_DATE="2026-12-20"

def sha(d):
    return hashlib.sha256(d).hexdigest()

def checksum(path):
    with open(path,"rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def read_tar(path,want):
    with tarfile.open(path,"r|gz") as t:
        for member in t:
            if member.isfile() and want(member.name):
                yield member.name,t.extractfile(member).read()

def packet(id,text,source,genre,url,date,country,license,**meta):
    return dict(id=id,text=text,source=source,genre=genre,url=url,date=date,country=country,license=license,
        words=sum(1 for _ in TOKEN.finditer(text)),sha256=sha(text.encode()),**meta)

def to_date(raw):
    if not raw: return None
    match=re.match(r"^([12][0-9]{3})(?:-(0[1-9]|1[0-2])(?:-(0[1-9]|[12][0-9]|3[01]))?)?(?:\b|$)",raw.strip())
    return match.group().strip("-") if match else None

def trim(text):
    return text.replace("\r\n","\n").replace("\r","\n").strip("\n \t")

def oanc(path,stats):
    selected={}
    headers={}
    for name,b in read_tar(path,lambda n: not pathlib.PurePosixPath(n).name.startswith("._")
           and n.endswith((".txt",".anc")) and bool(set(n.lower().split("/")) & MAP.keys())):
        cat=next(x for x in name.lower().split("/") if x in MAP)
        key=name.rsplit(".",1)[0]
        if name.endswith(".anc"):
            headers[key]=b
        else:
            selected[key]=(cat,name,b)
    for key in sorted(selected):
        cat,name,b=selected[key]
        source=f"OANC/{cat}"
        try:
            txt=trim(b.decode("utf-8-sig"))
            root=ET.fromstring(headers[key])
        except (UnicodeDecodeError,ET.ParseError,KeyError) as err:
            stats[f"{source}:decode_or_metadata_error"]+=1
            continue
        def value(xpath):
            return ((root.findtext(xpath) or "").strip() or None)
        meta=root.find(".//{*}sourceDesc/{*}pubDate")
        date=to_date((meta.get("value") or meta.text) if meta is not None else None)
        subject=value(".//{*}textClass/{*}subject")
        if cat=="switchboard":
            d=value(".//{*}settingDesc//{*}time")
            dt=re.match(r"^(\d\d)(0[1-9]|1[0-2])(0[1-9]|[12][0-9]|3[01])\b", d or "")
            if dt and int(dt[1])>=80:
                date="19"+"-".join(dt.groups())
        speaker_ids=sorted({n.get("id") for n in root.findall(".//{*}particDesc/{*}person")
            if cat=="switchboard" and re.fullmatch(r"spkr\d+", n.get("id",""),re.I)})
        title=value(".//{*}sourceDesc/{*}title") or value(".//{*}titleStmt/{*}title")
        author=value(".//{*}sourceDesc/{*}author")
        publisher=value(".//{*}sourceDesc/{*}publisher")
        if cat=="switchboard":
            attribution="Copyright (c) 1997–2002 Trustees of the University of Pennsylvania; Linguistic Data Consortium; Switchboard, Open American National Corpus."
        elif cat=="slate":
            attribution="Copyright (c) 1996–2000 Microsoft Corporation; Slate Magazine; "+(author or "document author not listed by OANC")
        else:
            attribution="Project MORE: Charlotte; Charlotte Narrative and Conversation Collection, Open American National Corpus."
        # The publisher field "pubPlace" may be a bare website, not a document URL.
        # The stable source location is the exact archive member, separately preserved.
        yield packet(f"oanc:{key}",txt,source,MAP[cat],None,date,"US","O-ANC End User License, §2b",
             title=title,author=author,publisher=publisher,subject=subject,attribution=attribution,
             origin={"download":OANC,"member":name,"input_sha256":sha(b),"metadata_member":key+".anc"},
             **({"speaker_ids":speaker_ids} if cat=="switchboard" else {}),
             license_url=OANC_LICENSE, modification="Transparent modification: complete OANC archive text unit serialized in UTF-8 JSONL without further truncation; edge whitespace and line endings normalized; corpus selection and metadata added.",
             modified_by="Interal corpus project, automated Stage 1 assembly",modified_date=CHANGE_DATE)

def hansard(path,stats):
    house_days=set()
    people={}
    def wanted(n):
        return n.endswith("-listPerson.xml") and ".TEI/" in n or \
            re.search(r"/ParlaMint-GB_(?:2018|2019|2020|2021|2022)-\d{2}-\d{2}-(?:commons|lords)\.xml$",n)
    for name,b in read_tar(path,lambda n: n.endswith("-listPerson.xml") and ".TEI/" in n):
        for person in ET.fromstring(b).iter(TEI+"person"):
            pid=person.get(XML+"id")
            name_node=person.find("./"+TEI+"persName")
            if pid and name_node is not None:
                people[pid]=" ".join(" ".join(s.split()) for s in name_node.itertext() if s.strip())
    if not people:
        raise ValueError("Missing or unusable ParlaMint-GB TEI listPerson")
    for name,b in read_tar(path,lambda n: wanted(n) and not n.endswith("-listPerson.xml")):
        day_chamber=re.search(r"_(\d{4}-\d{2}-\d{2})-(commons|lords)\.xml$",name)
        date,house=day_chamber.groups()
        # Stable stratified candidate selection: spread intact debate turns over five years.
        if int(sha(f"interal-en-stage1:2026-12-20:{date}:{house}".encode())[:8],16)%100 >= 11:
            continue
        root=ET.fromstring(b)
        if root.get(XML+"lang")!="en":
            stats["Hansard/ParlaMint-GB:nonenglish_file"]+=1
            continue
        if (date,house) in house_days:
            stats["Hansard/ParlaMint-GB:duplicate_sitting"]+=1
            continue
        house_days.add((date,house))
        url=root.findtext(f".//{TEI}sourceDesc//{TEI}idno[@subtype='parliament']")
        if not url:
            stats["Hansard/ParlaMint-GB:missing_source_sitting_link"]+=1
            continue
        outid=root.get(XML+"id")
        for div in root.findall(f"./{TEI}text/{TEI}body//{TEI}div"):
            head=div.findtext(f"{TEI}head")
            debate=div.find(f"{TEI}head")
            debate_id=debate.get(XML+"id") if debate is not None else None
            if re.search(r"^(?:correction|written (?:answers|statements))\b",head or "",re.I):
                stats["Hansard/ParlaMint-GB:written_or_correction_section"]+=len(div.findall(f"./{TEI}u"))
                continue
            for turn in div.findall(f"./{TEI}u"):
                who=turn.get("who","").lstrip("#")
                if not who or who.startswith("unknown"):
                    stats["Hansard/ParlaMint-GB:unidentified_speaker"]+=1
                    continue
                segs=turn.findall(f"./{TEI}seg")
                if any(c.get(XML+"lang","en").split("-")[0]!="en" for c in turn.iter()):
                    stats["Hansard/ParlaMint-GB:nonenglish_turn_or_segment"]+=1
                    continue
                txt="\n\n".join(trim("".join(c.itertext())) for c in segs)
                id=turn.get(XML+"id")
                if not id:
                    stats["Hansard/ParlaMint-GB:missing_turn_id"]+=1
                    continue
                yield packet(f"parlamint-gb:{id}",txt,"Hansard/ParlaMint-GB-4.0","speech",url,date,"GB",
                    "OGL-UK-Parliament-3.0; CC-BY-4.0 (ParlaMint edition)",author=people.get(who),
                    speaker_id=who,title=head,debate_id=debate_id,house=house,sitting_id=outid,author_group="Hansard",
                    attribution="Contains Parliamentary information licensed under the Open Parliament Licence v3.0. ParlaMint-GB 4.0, CLARIN ERIC; Erjavec et al. (2023), doi:10.1007/s10579-021-09574-0.",
                    license_url=OPL,additional_license_url="https://creativecommons.org/licenses/by/4.0/",
                    origin={"download":PM_ARCHIVE,"record":PM,"member":name,"turn":id}, modification="Original unannotated UK English TEI segments extracted as paragraphs; speaker metadata copied; sample of complete turns.")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",choices=["oanc","hansard","all"])
    parser.add_argument("--directory",type=pathlib.Path,default=pathlib.Path.cwd())
    a=parser.parse_args()
    base=a.directory
    jobs=[("oanc",oanc,"OANC_GrAF.tgz.part",OANC_SHA,("conversation","journalism")),
          ("hansard",hansard,"ParlaMint-GB.tgz.part",PM_SHA,("speech",))]
    for key,builder,name,expected,genres in jobs:
        if a.source not in (key,"all"): continue
        full=base/name
        actual=checksum(full)
        if actual!=expected: raise ValueError(f"{name}: archive checksum mismatch: {actual}")
        stats=collections.Counter()
        counts=collections.Counter()
        seen=set()
        seen_ids=set()
        with contextlib.ExitStack() as stack:
            outputs={}
            for g in genres:
                f=stack.enter_context((base/f"{g}.jsonl.zst.part").open("wb"))
                outputs[g]=stack.enter_context(zstd.ZstdCompressor(level=7).stream_writer(f,closefd=False))
            for row in builder(full,stats):
                if not row["words"]:
                    stats[f"{row['source']}:empty"]+=1; continue
                if row["sha256"] in seen or row["id"] in seen_ids:
                    stats[f"{row['source']}:identical_text_or_id"]+=1; continue
                seen.add(row["sha256"]); seen_ids.add(row["id"])
                counts[f"{row['source']}:words"]+=row["words"]
                counts[f"{row['source']}:documents"]+=1
                outputs[row["genre"]].write((json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n").encode())
        results={}
        for g in genres:
            final=base/f"{g}.jsonl.zst"
            (base/f"{g}.jsonl.zst.part").replace(final)
            results[g]={"bytes":final.stat().st_size,"sha256":checksum(final)}
        report={"data":dict(counts),"excluded":dict(stats),"files":results,"source_sha256":actual}
        (base/f"{key}.stats.json.part").write_text(json.dumps(report,indent=2)+"\n")
        (base/f"{key}.stats.json.part").replace(base/f"{key}.stats.json")
        print(json.dumps(report,indent=2),flush=True)

if __name__=="__main__":
    main()
