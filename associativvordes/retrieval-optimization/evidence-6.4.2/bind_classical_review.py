"""Bind exact LSJ heads and the four fully retained one-hop candidates.

Classical head matches are evidence of attestations, never evidence of a current
family boundary on their own. Keep homographs as distinct entries.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha1,sha256
from pathlib import Path
import gzip
import json
import re
import unicodedata as U
from intake_stage642 import dump

PIN="1c34cdf756c63cf37db61bd366d733431dbd7aa0"
ALPHABET=str.maketrans("abgdezhqiklmncoprstufxyw","αβγδεζηθικλμνξοπρστυφχψω")
BETA=re.compile(r"[a-z*()=/\\+|']+[1-9]?[0-9]*\Z")
ENTRIES=re.compile(rb'<entryFree\b[^>]*\bid="([^"]+)"[^>]*\bkey="([^"]+)"[^>]*>.*?</entryFree>',re.S)
FOUR={
("es","astrología"):("et11:element:leg",221460,"n4182","insufficient_exact_family_correspondence",
    "RAE DLE, sense 1","https://dle.rae.es/astrolog%C3%ADa",
    "Spanish astrología comes through Latin astrologia from Greek astrologia. Greek -logía does not independently establish a present Spanish national correspondence of the prescribed Latin leg- root. The specialized first sense is scoped; historical links are not rejected."),
("fr","muséum"):("et11:element:mon",206629,"n30107","excluded_by_nondeformation_in_exact_family",
    "Académie française 9e, muséum","https://www.dictionnaire-academie.fr/article/A9M3255",
    "The scientific museum sense belongs to the Latin museum / Greek mouseion borrowing branch. Present musé- does not retain an identifiable mon- boundary; etymological ancestry or thematic proximity cannot replace it."),
("en","materia"):("iv_3e1e5e67755f4b9aabe2758a1fe414e2",19967,"n28184","documented_correspondence_outside_associative_scope",
    "Lewis & Short, materia n28184","https://github.com/PerseusDL/lexica/blob/"+PIN+"/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng2.xml",
    "The recorded English material-substance reading preserves the written base of Latin materia. Lewis & Short links the Latin word with mater, but the Interal target is an Indo-European word, not a confirmed associative entry."),
("fr","oculus"):("root:interal:ocule:eye",3526,"n32239","documented_correspondence_without_confirmed_associative_scope",
    "Académie française 9e, oculus","https://www.dictionnaire-academie.fr/article/A9O0192",
    "The French architectural opening is a borrowing of Latin oculus 'eye' with ocul- intact. The query points to an Interal word; the evidence alone must not create an associative root or add an effective member."),
}

def normalized(s):
    return "".join(c for c in U.normalize("NFD",s.casefold()) if not U.combining(c)).replace("ς","σ")

def decode_key(s):
    s=s.lower()
    if not BETA.fullmatch(s):return None
    return "".join(c for c in s if c.isalpha()).translate(ALPHABET)

def lsj(libraries,required):
    paths=json.loads((libraries/"tree.json").read_text())
    if paths["sha"]!=PIN:raise ValueError("unexpected source tree")
    entries=defaultdict(list);pins=[]
    for item in paths["tree"]:
        path=item["path"]
        if "/grc/lsj/" not in path or not path.endswith(".xml"):continue
        name=Path(path).name; data=(libraries/name).read_bytes()
        blob=sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if (len(data),blob)!=(item["size"],item["sha"]):raise ValueError(f"{name} byte pin mismatch")
        pins.append({"path":path,"git_blob":blob,"sha256":sha256(data).hexdigest()})
        for x in ENTRIES.finditer(data):
            key=x[2].decode(); norm=decode_key(key)
            if norm not in required:continue
            entries[norm].append({"source_path":path,"entry_id":x[1].decode(),"original_key":key,"record_sha256":sha256(x[0]).hexdigest()})
    if len(pins)!=27:raise ValueError("LSJ shard set incomplete")
    return entries,pins

def run(work,libraries):
    original=gzip.decompress((work/"one-hop-historical-donor-review-1034.jsonl.gz").read_bytes())
    proof=json.loads((work/"one-hop-historical-donor-review-receipt.json").read_text())
    if sha256(original).hexdigest()!=proof["uncompressed_sha256"]:raise ValueError("one-hop source changed")
    rows=list(map(json.loads,original.splitlines()))
    g=[r for r in rows if r["boundary_lane"]=="greek_lexical_head_needs_independent_historical_authority"]
    if len(g)!=144 or {r["donor"]["language"] for r in g}!={"grc"}:raise ValueError("unexpected Greek cohort")
    exact,pins=lsj(libraries,{normalized(r["donor"]["word"]) for r in g})
    four=[]; classical=[]
    for r in g:
        found=exact.get(normalized(r["donor"]["word"]),[])
        status=("independent_head_not_found" if not found else
                "historical_homograph_requires_scope" if len(found)>1 else
                "unique_historical_head_bound_pending_current_family_boundary")
        classical.append({**r,"lsj_entries":found,"status":status,"membership_status":"insufficient"})
    for r in rows:
        if r["boundary_lane"]!="fully_retained_borrowed_spelling_reviewable":continue
        q,line,id,status,source,url,explanation=FOUR[(r["language"],r["word"])]
        scope=r["modern_source_scope"]
        if r["query"]!=q or scope["line"]!=line or scope["lexical_slots"]!=[0] or r["donor"]["classical_entries"][0]["entry_id"]!=id:
            raise ValueError("wrong reading in full-loan cohort")
        four.append({**r,"status":status,"source":{"title":source,"url":url},"documentary_reason":explanation})
    if len(four)!=4:raise ValueError("missing full-loan case")
    receipt={"source_commit":PIN,"verified_greek_shards":pins,
        "greek_records":len(classical),"greek_unique_donors":len({r["donor"]["word"] for r in g}),
        "greek_status":dict(Counter(r["status"] for r in classical)),
        "greek_scope_sha256":dump(work/"greek-exact-classical-heads-144.jsonl.gz",classical),
        "full_loan_records":len(four),"full_loan_status":dict(Counter(r["status"] for r in four)),
        "full_loan_scope_sha256":dump(work/"documented-full-loans-4.jsonl.gz",four),
        "production_changed":False,"effective_membership_changed":False}
    (work/"classical-reading-review-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print({k:v for k,v in receipt.items() if k!="verified_greek_shards"})

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--lsj",type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.lsj)
