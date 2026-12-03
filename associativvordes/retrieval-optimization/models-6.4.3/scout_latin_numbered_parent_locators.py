"""Find unresolved Latin parent links with explicit numbered editorial references."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from html import unescape
import json,re
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin,WN

LABEL="stage643-unresolved-numbered-parent-locators"
PENDING="stage643-earliest-formation-blocker-source-triage"
WORD=re.compile(r"^([^\W\d_]+),?\s+(.*)$",re.UNICODE)
FORM=re.compile(r"(?:[IVX]+\.)(?:\s+[A-Z]\.)(?:\s+[0-9]+\.)|[IVX]+\.(?:\s+[A-Z]\.)(?!\s+[0-9])|[IVX]+\.(?!\s+[A-Z])")
TAIL=re.compile(r"^([A-Z])\.(?:\s+([0-9]+)\.)?$")
N=re.compile(rb'<sense\b[^>]*\bn="([^"]+)"')
ATTR=re.compile(rb'\bkey="([^"]+)"')

def parse(note):
    m=WORD.fullmatch(note.strip())
    if not m:return None
    key=latin(m[1])
    if not WN.fullmatch(key) or key in {"cf","al","see","id","idem","supra","infra","ibid","compare"}:return None
    refs=re.split(r"\s+(?:and|or)\s+|;\s*",m[2])
    if re.search(r"\bor\b",m[2],re.I):return None
    chain=[];parent=None
    for s in refs:
        if FORM.fullmatch(s):
            q=tuple(x.strip(".") for x in s.split())
            parent=q[0]
        elif parent is not None and (z:=TAIL.fullmatch(s)):
            q=(parent,*[x for x in z.groups() if x])
        else:return None
        chain.append(q)
    return (key,chain) if chain else None

def run(w,native,source):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin source")
    by_key=defaultdict(list)
    by_id={}
    for m in E.finditer(source.read_bytes()):
        b=m[0];h=H.search(b)
        if not h:continue
        word=unescape(h[1].decode());key=latin(word)
        if "-" in key:
            attr=ATTR.search(b[:b.index(b">")+1])
            joined=key.replace("-","")
            if not attr or latin(unescape(attr[1].decode()))!=joined:continue
            key=joined
        if not WN.fullmatch(key):continue
        ident=m[1].decode();q=(ident,sha256(b).hexdigest(),word,b)
        by_key[key].append(q);by_id[ident]=q
    pending={q["scope"]:g for g in locked(w,PENDING+".jsonl.gz",PENDING+"-receipt.json","output_sha256")
             for q in g["pending_development_readings"]}
    out=[]
    for r in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256"):
        i=r["archive_id"]
        if i not in pending or not r["classical_chain"]:continue
        tail=r["classical_chain"][-1]
        child=by_id.get(tail["entry"])
        if not child or child[1]!=tail["byte_sha256"]:continue
        note=tail["documentary_etymon_text"];found=parse(note)
        if not found:continue
        key,refs=found; candidates=[x for x in by_key[key] if x[0]!=child[0]]
        if len(candidates)!=1:continue
        parent,=candidates
        levels={z.decode() for z in N.findall(parent[3])}
        if not all(set(path)<=levels for path in refs):continue
        a=pending[i]
        if (r["family"],r["language"])!=(a["family"],a["language"]) or r["model_assigned"] or r["membership_changed"]:
            raise ValueError("working scope no longer matches")
        out.append(dict(scope=i,archival_group=a["archival_group"],family=a["family"],language=a["language"],word=r["word"],
            exact_native_location=r["native_locus"],earlier_article=child[:3],candidate_parent_article=parent[:3],
            source_editorial_reference=note,listed_sense_number_components=refs,
            each_number_component_present_but_reading_continuity_not_inferred=True))
    out.sort(key=lambda r:(r["language"],r["family"],r["scope"]))
    rc=dict(source=LS_URL,source_sha256=LS_PIN,development_scope_locators=len({x["scope"] for x in out}),
       development_groups_with_locator=len({x["archival_group"] for x in out}),
       candidate_parent_articles=len({x["candidate_parent_article"][0] for x in out}),
       by_language=dict(Counter(x["language"] for x in out)),candidate_hints_only=True,assigned_roles_models_memberships_or_frequencies=0,
       production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","source"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source)
