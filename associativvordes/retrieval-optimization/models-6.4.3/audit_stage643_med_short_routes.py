"""Locate editorial Middle English entry IDs, never infer a word-formation decision."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re,sqlite3,time,unicodedata,xml.etree.ElementTree as ET
from audit_stage643_short_latin_lookup import lines
from load_stage643_reviewed_model_batches import EXCLUSIONS

SOURCE="https://websites.umich.edu/~pfs/mec/med/"
MIRROR="https://www.dropbox.com/scl/fo/9it8glg4m1f96mfojng72/AG1P8d6YO3dnyExwhD3hBHs?rlkey=zwh9j7fsw4ddw9mkv7y8v7oj7&dl=1"
ENTRY="https://quod.lib.umich.edu/m/middle-english-dictionary/dictionary/"
XML_PIN="a3e47251eda5d83f546ddadd2412374855210c92d8ef066000eb8b984b9f0be3"
PLAN_PIN="865ec85bee0efc07a63848fc0ff29e1e87ddf67176fb6bccf35590b16595eac1"
BLOCKER_PIN="0e6ecc1bfda06c96505c2da8fbee5569f768afab25b2f69e11d8a7a6a56558e4"
DB_PIN="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
SKIP={"478","3544","8384","145","3221","10402","9673","5764","466","9996","3318","8021","7089","7099",
      "11709","10157","10125"} # Already held or a previous user-directed case, never reopened here.


def key(s):
    return unicodedata.normalize("NFC",s.strip()).casefold()


def payload(p,pin,zipped=False):
    data=p.read_bytes()
    if zipped:data=gzip.decompress(data)
    if sha256(data).hexdigest()!=pin:raise ValueError(f"{p.name}: wrong edition")
    return data


def matches(data, targets):
    """Use normalized REG only. Do not equate exact head with exact variant."""
    prepared=[]
    for m in re.finditer(rb"<ENTRY\b.*?</ENTRY>",data,re.S):
        b=m[0];e=ET.fromstring(b);i=e.attrib["ID"]
        head={key("".join(el.itertext())) for el in e.findall("FORM/HDORTH/REG")}
        var={key("".join(el.itertext())) for el in e.findall(".//ORTH/REG")}-head
        pos=sorted({z.attrib.get("EXPAN","") for z in e.findall("FORM/POS/PS")})
        flag=sorted(k for k in ("DUB","DEL") if k in e.attrib)
        prepared.append((head,var,i,pos,flag,b))
    if len({x[2] for x in prepared})!=len(prepared):raise ValueError("MED article identities not unique")
    def record(row, term):
        h,v,i,pos,f,b=row
        return dict(entry=i,url=ENTRY+i,exact_kind="head" if term in h else "variant",pos=pos,flags=f,entry_sha256=sha256(b).hexdigest())
    t=time.perf_counter()
    slow={term:[record(row,term) for row in prepared if term in row[0] or term in row[1]] for term in targets}
    a=time.perf_counter()-t
    t=time.perf_counter()
    idx={term:[] for term in targets}
    for row in prepared:
        for term in (row[0]|row[1])&targets:idx[term].append(record(row,term))
    b=time.perf_counter()-t
    if slow!=idx:raise ValueError("lookup regression")
    return idx,len(prepared),[a,b]


def run(source,plan,blockers,base,out):
    xml=payload(source,XML_PIN);routes=list(map(json.loads,payload(plan,PLAN_PIN,True).splitlines()))
    pools={s:q["old_model"] for q in map(json.loads,payload(blockers,BLOCKER_PIN,True).splitlines())
           for s in q["scopes_awaiting_current_formative_proof"] if q["first_actual_blocker"]=="earliest_model_documentation_needed"}
    if sha256(base.read_bytes()).hexdigest()!=DB_PIN:raise ValueError("development archive changed")
    excluded=set()
    for f in EXCLUSIONS:
        with gzip.open(Path(__file__).with_name(f),"rt") as q:
            excluded.update((r["language"],key(r["word"])) for r in map(json.loads,q))
    picked=[];count=Counter()
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for r in routes:
            if r["route"][0]!="enm" or r["lookup_status"]!="not_latin_source":continue
            count["input_routes"]+=1
            for s in r["scopes"]:
                cap=pools.get(s)
                if cap!=r["archival_model"] or s.rsplit(":",1)[-1] in SKIP:
                    count["skipped_resolved_or_held_scopes"]+=1; continue
                q=db.execute("select family,language,word,status,payload from archival_diagnostic where id=? and split='development'",(s,)).fetchone()
                if not q or (q[0],q[1])!=(r["family"],r["language"]) or q[3]!="derivative_working_only" or (q[1],key(q[2])) in excluded:
                    count["skipped_unavailable_or_excluded_scopes"]+=1;continue
                meta=json.loads(q[4])
                if meta["source_status"]!="confirmed":continue
                picked.append(dict(scope=s,family=q[0],word=q[2],language=q[1],gloss=meta["gloss"],old_model=cap,donor=r["route"][1]))
    if count["input_routes"]!=49:raise ValueError("Middle English input route count drift")
    targets={key(r["donor"]) for r in picked}
    found,n,timing=matches(xml,targets)
    for r in picked:
        rr=found[key(r["donor"])]
        strict=[q for q in rr if not q["flags"]]
        r["entries"]=strict
        r["flagged_match_count"]=len(rr)-len(strict)
        r["lookup_status"]="no_exact_clean_locator" if not strict else "multiple_clean_locators" if len(strict)>1 else f"unique_clean_{strict[0]['exact_kind']}_locator"
        r["classification_inferred"]=False
        count[r["lookup_status"]]+=1
    data=lines(picked);out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-med-short-route-locators.jsonl.gz").write_bytes(gzip.compress(data,mtime=0))
    receipt=dict(source_page=SOURCE,source_mirror=MIRROR,source_pin=XML_PIN,source_entry_count=n,source_edition="October 2022",
                 plan_pin=PLAN_PIN,development_blocker_pin=BLOCKER_PIN,unique_normalized_queries=len(targets),
                 lookup_counts=dict(count),output_sha256=sha256(data).hexdigest(),exact_result_equal_to_naive_loop=True,
                 membership_changed=False,model_changed=False,frequency_changed=False,protected_scores_accessed=False)
    (out/"stage643-med-short-route-locators-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps({**receipt,"lookup_seconds_only_naive_and_batch":timing},sort_keys=True))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("source","plan","blockers","base","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
