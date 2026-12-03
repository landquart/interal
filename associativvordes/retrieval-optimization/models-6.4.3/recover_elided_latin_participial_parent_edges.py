"""Interpret explicit classical participle parent pointers without guessing from endings."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin,read_classical
from propose_shared_explicit_classical_candidates import graph
from verify_english_gcide_first_models import load

SEC=re.compile(rb"<(sense|cit|quote|def)\b")
HEAD_MOOD=re.compile(rb"<mood>Part[.]</mood>|<pos>P[.] a[.]</pos>",re.I)
EDGE=re.compile(r"\b(?:from\s+([a-z-]+)|v[.]\s+([a-z-]+))(?=[. ,;]|$)")
RULES={"independent_single_historical_head","independent_directed_classical_chain_on_exact_native_scope"}
def explicit(p):
    if digest(p)!=LS_PIN:raise ValueError("classical source identity changed")
    family=defaultdict(set);v={}
    for r in E.finditer(p.read_bytes()):
        h=H.search(r[0])
        if h is None:continue
        k=latin(unescape(h[1].decode())).replace("-","")
        if not k.isalpha() or not k.isascii():continue
        i=r[1].decode();family[k].add(i)
        head=SEC.split(r[0],maxsplit=1)[0]
        if not HEAD_MOOD.search(head):continue
        txt=" ".join(unescape(re.sub(rb"<[^>]*>",b" ",head).decode()).split())
        q={m[1] or m[2] for m in EDGE.finditer(latin(txt))}
        if len(q)!=1:continue
        par=next(iter(q)).replace("-","")
        if par and par!=k and re.fullmatch("[a-z]+",par):
            v[k,i]=(par,i,sha256(r[0]).hexdigest())
    # All other possible classical head homographs are intentionally left open.
    return {k:v[k,i] for k,ids in family.items() if len(ids)==1 for i in ids if (k,i) in v}
def run(w,lewis):
    s=load(w,"integrated-model-scope-evidence","scope_sha256")
    scope={a["scope"]:a for a in s}
    prior=json.loads((w/"transitive-documented-model-neighbors-receipt.json").read_text())
    anchors=defaultdict(lambda:defaultdict(set))
    for i,key,head,*p in prior["source_linked_historical_prefix_anchors"]:
        row=scope[i]
        if row["documented_model"]!=key:raise ValueError("accepted anchor route changed")
        anchors[row["family"]][head].add((key.split(":",4)[-1],row["documented_first_component"],i))
    strict=graph(read_classical(lewis));additional=explicit(lewis)
    stats=Counter();out=[]
    with gzip.open(w/"classical-exact-model-route-evidence.jsonl.gz","rb") as f:
        raw=f.read()
    frozen=json.loads((w/"classical-model-route-receipt.json").read_text())
    if sha256(raw).hexdigest()!=frozen["exact_route_sha256"]:raise ValueError("current language direct donor archive changed")
    for a in map(json.loads,raw.splitlines()):
        r=scope[a["archive_id"]]
        already=any(e.get("lane")=="exact-classical-participle-parent-bridges.jsonl.gz" for e in r["evidence_locators"])
        if (r["documented_model"] and not already) or a["status"] not in RULES or a["archive_id"]=="et11:membership:664":continue
        if (r["authority"],r["role"]) not in {("exact_confirmed_archive_scope","representative"),("exact_confirmed_archive_scope","member")}:
            continue
        if len(a["latin_mention_sequence"])!=1:stats["more_than_one_current_Latin_reading_candidate"]+=1;continue
        k=a["latin_mention_sequence"][0]["key"];f=r["family"];chain=[];seen=set();matched=defaultdict(list);new=False
        while k not in seen:
            seen.add(k)
            for m,c,i in anchors[f][k]:
                if new:matched[m,c].append([i,k,list(chain)])
            q=(strict.get(k) or additional.get(k))
            if q is None:break
            is_new=k not in strict
            p,i,d=q
            chain.append([k,p,i,d,"explicit_participial_ancestry_read_from_publisher_grammar" if is_new else "ordinary_exact_dictionary_ancestry"])
            new|=is_new;k=p
        if len(matched)!=1:
            stats["never_reaches_previously_confirmed_first_prefix_after_exact_participle" if not matched else "two_earliest_argument_models_remain"]+=1
            continue
        (m,c),=matched
        key=f"stage643:model:{f.split(':')[-1]}:{r['language']}:{m}"
        if r["documented_model"] not in (None,key):raise ValueError("different earlier model must not be overridden")
        y=[k for k in ("family","word","language","lexeme","sense")]
        out.append({k:r[k] for k in y}|dict(archive_id=r["scope"],first_component=c,
          stable_model=key,
          reference=[LS_URL,a["native_locus"],matched[m,c]],
          decision_reason="Exact national donor and explicit classical participial parent identify an already established independent root prefix; a participial marker is not another firsthand model.",
          former_head_slot=a["latin_mention_sequence"][0]["slot"],
          independent_wordform_is_not_promoted_to_derivative=r["role"] not in {"member","representative"},
          normative_membership_changed=False,explicit_research_model_only=True,model_pool_closed=False,production_changed=False))
        stats["bound_explicit_participle_to_known_earliest_prefix"]+=1
    p=dict(corpus_publisher_unique_explicit_participle_parent_heads=len(additional),scope_states=dict(stats),
        newly_documented_exact_current_scopes=len(out),production_changed=False,
        output_sha256=dump(w/"exact-classical-participle-parent-bridges.jsonl.gz",out))
    (w/"exact-classical-participle-parent-bridges-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","lewis"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)
