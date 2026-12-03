"""Read the public 2016 OPUS XML archive in bounded verified ranges.

Historical generator keeps the first subtitle file for each film directory.
Do not run that original program: one legacy mode deletes input files.
This independent reader writes only numeric evidence, not subtitle content.
"""
from argparse import ArgumentParser
import concurrent.futures, json, re, struct, subprocess, zlib
from collections import defaultdict,Counter
from pathlib import Path
from zipfile import ZipFile
URL="https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2016/xml/es.zip"
TOT=10364456948
CENTRAL=10332811547
PIN='"c6db790476373a45dab1c8d2d2da0ac7"'
MAX=64*1024*1024
TOK=re.compile(rb'<w(?:\s[^<>]*)?>([^<>]*)</w>')
ORD={b"el",b"del",b"al",b"un",b"su",b"mi",b"tu",b"su",b"ningun",b"ning\xc3\xban",b"gran",b"poco",b"mucho",b"este",b"ese"}
CONTROL={b"de",b"el",b"valor",b"valores",b"valorar",b"audiciar",b"audicionar",b"la",b"yo",b"y",b"que",b"no",b"fiesta",b"cielo"}

def get(start,end):
    data=subprocess.run(["curl","-fsSL","--retry","3","--max-time","90","--max-filesize",str(end-start),
         "-r",f"{start}-{end-1}",URL],capture_output=True,check=True).stdout
    if len(data)!=end-start:raise ValueError(("bad range",start,end,len(data)))
    return data

def decide(entries,lo,hi,strict=False):
    blob=get(lo,hi)
    words=Counter(); selected=0;case=Counter(); contexts=Counter();examples=[];xml_heads=0
    for q in entries:
        off=q.header_offset-lo
        hd=struct.unpack_from("<4s5H3I2H",blob,off)
        if hd[0]!=b"PK\x03\x04":raise ValueError("wrong matched original local file header")
        pos=off+30+hd[-2]+hd[-1]
        payload=zlib.decompress(blob[pos:pos+q.compress_size],-15)
        if len(payload)!=q.file_size or zlib.crc32(payload)!=q.CRC:raise ValueError("checksum differs for "+q.filename)
        selected+=1;prev=b""; end=0
        for m in TOK.finditer(payload):
            w=m[1]
            if not w:continue
            xml_heads+=1
            lo_w=w.lower()
            if lo_w in CONTROL:words[lo_w]+=1
            if lo_w==b"valor":
                case["canonical_lowercase" if w==b"valor" else "other_surfaces"]+=1
                if w==b"valor" and prev in ORD and (not strict or not payload[end:m.start()].strip()):
                    contexts[prev.decode("utf8")]+=1
                    if len(examples)<10:examples.append([q.filename,m.start()])
            prev=lo_w; end=m.end()
    return dict(documents=selected,xml_word_tags=xml_heads,source_selected_counts={k.decode():v for k,v in words.items()},
                lowercase_counts=dict(case),reviewed_common_noun_contexts=dict(contexts),named_record_locators=examples)

def run(work,index,surface,limited,resume,single_only,edition,declared_members,declared_titles,strict=False):
    if index.stat().st_size!=TOT:raise ValueError("wrong original ZIP index length")
    first={}; alternatives=Counter()
    with ZipFile(index) as z:
        records=z.infolist()
        if len(records)!=declared_members:raise ValueError("different frozen central directory")
        for q in records:
            if q.filename.startswith("OpenSubtitles/xml/es/") and q.filename.endswith(".xml"):
                key=q.filename.rsplit("/",1)[0].lower()
                first.setdefault(key,q)
                alternatives[key]+=1
    order=sorted(first.values(),key=lambda x:x.header_offset)
    if len(order)!=declared_titles:raise ValueError("archive inventory disagrees with first-title census")
    batches=[]
    for q in order:
        a=q.header_offset;b=min( CENTRAL, a+q.compress_size+1200)
        if batches and a-batches[-1][1]<4*1024*1024 and b-batches[-1][0]<=MAX:
            batches[-1]=(batches[-1][0],max(batches[-1][1],b),batches[-1][2]+[q])
        else:batches.append((a,b,[q]))
    if limited:batches=batches[:limited]
    if single_only:
        batches=[(a,b,[q for q in data if alternatives[q.filename.rsplit("/",1)[0].lower()]==1]) for a,b,data in batches]
    nametag="single-title" if single_only else ("prefix" if limited else "exact")
    if strict:nametag+="-strict"
    checkpoint=work/f"opus{edition}-es-title-{nametag}-replay-checkpoint.json"
    received=[]
    if resume and checkpoint.exists():
        received=json.loads(checkpoint.read_text())
        if len({r["batch"] for r in received})!=len(received) or any(
           not 0<=r["batch"]<len(batches) or r["documents"]!=len(batches[r["batch"]][2]) for r in received):
            raise ValueError("checkpoint source-range census differs")
    done=len(received);complete={r["batch"] for r in received}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:
        pending={e.submit(decide,data,lo,hi,strict):i for i,(lo,hi,data) in enumerate(batches) if i not in complete}
        for f in concurrent.futures.as_completed(pending):
            r=f.result();r["batch"]=pending[f];received.append(r);done+=1
            if done%5==0 or done==len(batches):print("finished",done,"of",len(batches),flush=True)
            if done%5==0 or done==len(batches):
                part=checkpoint.with_suffix(".in-progress")
                part.write_text(json.dumps(sorted(received,key=lambda x:x["batch"]),ensure_ascii=False)+"\n")
                part.replace(checkpoint)
    counts=Counter();tags=0;docs=0;cases=Counter();contexts=Counter()
    for a in received:
        counts.update(a["source_selected_counts"]);docs+=a["documents"];tags+=a["xml_word_tags"]
        cases.update(a["lowercase_counts"]);contexts.update(a["reviewed_common_noun_contexts"])
    baseline={w:int(v) for line in surface.open(encoding="utf8") if (pair:=line.rstrip().rsplit(" ",1)) and (w:=pair[0]).encode() in CONTROL for v in [pair[1]]}
    compare={k:[counts[k],v] for k,v in baseline.items()}
    out=dict(original_download=URL,ETag=PIN,batches=len(batches),complete_archive=not limited and not single_only,
       unique_film_title_has_one_available_XML_total=sum(n==1 for n in alternatives.values()),
       counting_only_title_directories_with_single_subtitle_file=single_only,
       selected_film_title_directories=docs,total_original_available_first_titles=len(order),xml_word_tags=tags,
       approved_raw_wordform_control_counts=compare,
       control_rows_matching_original=sum(x==y for x,y in compare.values()),
       strict_contexts_no_intervening_xml_tags_or_bytes=strict,
       matched_threshold_source_version=not limited and not single_only and all(x==y for x,y in compare.values()),
       complete_archive_source_counts_reproduced=False,
       case_preserved_valor_counts=dict(cases),candidate_noun_context_counts=dict(contexts),
       trusted_lexical_IPM_assigned=False,production_changed=False)
    name=f"opus{edition}-es-title-{nametag}-replay-receipt.json"
    (work/name).write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(out,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","index","surface"):p.add_argument("--"+s,type=Path,required=True)
    p.add_argument("--limit-batches",type=int,default=0)
    p.add_argument("--resume",action="store_true")
    p.add_argument("--single-title-only",action="store_true")
    p.add_argument("--strict-context",action="store_true")
    p.add_argument("--edition",choices=["2016","2018"],default="2016")
    p.add_argument("--expected-titles",type=int)
    a=p.parse_args()
    member_count, titles=268303,76142
    if a.edition=="2018":
        URL="https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2018/xml/es.zip"
        TOT,CENTRAL,PIN=12339997731,12301152646,'"034fc7728df04efc34304cdd320f47a6"'
        member_count=326320
        if a.expected_titles is None:raise ValueError("supply independently measured original 2018 directory count")
        titles=a.expected_titles
    run(a.work,a.index,a.surface,a.limit_batches,a.resume,a.single_title_only,a.edition,member_count,titles,a.strict_context)
