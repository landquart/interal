"""Verify exact later suffix links from the archive, anchored in a proven first model."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from bind_direct_archive_formations import derive,normal,readings
from model_frequency_proof_gate import MODERN_EQUIVALENCE,HISTORICAL_WORDING

def decode(work,name):
    return map(json.loads,gzip.decompress((work/name).read_bytes()).splitlines())

def explicit_attachment(article,lang,base,affix):
    txt=article.get("etymology_text","")
    text=" ".join(txt) if isinstance(txt,list) else txt
    if MODERN_EQUIVALENCE.search(text or "") and HISTORICAL_WORDING.search(text or ""):
        return None
    if re.search(r"\b(?:possibly|probably|perhaps|peut-être|forse|vielleicht|possibly|возможно|quizá)\b",text or "",re.I):
        return None
    matches=[j for j,t in enumerate(article.get("etymology_templates",[]))
             if ("suffix","-"+affix) in set(derive(t,lang,base))]
    if matches:return ("typed_exact_suffix",matches[0])
    # Strict contemporary origin statements, never 'equivalent to' and never a
    # co-occurrence of an ending and a lemma. Bare "dérivé de" names the stem;
    # the suffix must also be present in the same clause.
    v=re.escape(base); a=re.escape(affix)
    direct=rf"(?:(?:from|derived from|dérivé de|dérivé du|deriva da|derivato da|derivado de|от)\s+{v})\s*(?:,?\s*(?:\+|avec l[ea] suffixe|con il suffisso|con el sufijo|при помощи суффикса))\s*-?{a}(?=\b|\W|$)"
    if re.search(direct,text or "",re.I):return ("explicit_native_direct_suffix_clause",None)
    return None


def explicit_independent_prefix(article,lang,base,morph):
    txt=article.get("etymology_text","")
    text=" ".join(txt) if isinstance(txt,list) else txt
    if MODERN_EQUIVALENCE.search(text or "") and HISTORICAL_WORDING.search(text or ""):
        return None
    if re.search(r"\b(?:probably|perhaps|peut-être|forse|vielleicht|possibly|возможно|quizá)\b",text or "",re.I):
        return None
    for j,t in enumerate(article.get("etymology_templates",[])):
        if ("prefix",morph+"-") in set(derive(t,lang,base)):
            return ("true_direct_prefix_template_not_compound",j)
    to_prefix=rf"\b(?:from|derived from|dérivé de|deriva da|derivado de)\s+{re.escape(morph)}-\s*\+\s*{re.escape(base)}(?=\b|\W|$)"
    # The canonical prefixoids mono-/bin- are not inferred from the prose
    # alone. They still require an explicit prefix-type template.
    if morph not in {"mono","bi","bin"} and re.search(to_prefix,text or "",re.I):
        return ("explicit_documentary_prefix_decomposition",None)
    return None

# Semantic role of an independently composed piece; never infer from spelling.
PREFIX_FUNCTION={
 ("en","in"):"negative",("en","mono"):"one",("en","extra"):"outside",("en","intra"):"inside",("en","peri"):"around",
 ("fr","im"):"negative",("fr","in"):"negative",("fr","mono"):"one",("fr","intra"):"inside",
 ("it","im"):"negative",("it","mono"):"one",("it","bi"):"two",("it","intra"):"inside",
}

def run(work,member,optional_original):
    if digest(member)!=MEMBER_LOCK:raise ValueError("scope archive changed")
    p=json.loads((work/"morphynet-model-continuity-receipt.json").read_text())
    raw=gzip.decompress((work/"morphynet-model-continuity-focused.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=p["scoped_relations_sha256"]:raise ValueError("typed relation sample altered")
    edges=[r for r in map(json.loads,raw.splitlines()) if r["status"].startswith("investigate_")]
    ids={r["b"][0] for r in edges}
    pos={r["b"][0]:r["b"][2] for r in edges}
    pivot={x["scope"]:x for x in decode(work,"integrated-reviewed-bindings.jsonl.gz")}
    old=defaultdict(list)
    for p0 in decode(work,"rebound-localized-exact-archives.jsonl.gz"):
        if p0["scope"] not in ids:continue
        for x in p0["observations"]:
            if x["status"]=="exact_gloss_and_original_reference":
                for q in x["proof"]:
                    old[p0["scope"]].append({**q,"locus":[q["edition"],q["archive_sha256"],q["line"],q["slot"],q["record_sha256"]]})
    names=["romance-cited-reading-evidence.jsonl.gz"]
    if optional_original:names.append("exact-original-english-source-readings.jsonl.gz")
    for path in names:
        for r in decode(work,path):
            if r["scope"] not in ids:continue
            old[r["scope"]].extend({**q,"locus":[q["edition"],q["pin"],q["source_line"],q["slot"],q["raw_sha256"]]} for q in r["readings"])
    with sql(member) as d:
        meta={a:json.loads(b).get("sense","") for a,b in d.execute(
                 "SELECT id,document_json FROM archive_evidence WHERE archive_status='confirmed'")}
    for r in decode(work,"archive-model-article-options.jsonl.gz"):
        i=r["archive_id"]
        if i not in ids:continue
        gl=normal(meta.get(i.rsplit(":",1)[-1],""))
        b=[]
        for q in r["article_options"]:
            if q["pos"]!=pos[i]:continue
            for a in readings(q):
                if gl and gl in {normal(x) for x in a["glosses"]}:
                    b.append({**q,"locus":["en",q["pin"],q["line"],a["slot"],q["raw_sha256"]]})
        if len(b)==1:old[i].extend(b)
    collected=defaultdict(list); prefix_records=defaultdict(list); check=[]; t=Counter()
    for e in edges:
        src,base,sp,key=e["a"];dest,word,dp,_=e["b"];k,aff=e["added_layer"]
        why="no_exact_source_link_with_documentary_direct_suffix"
        if k!="suffix":
            function=PREFIX_FUNCTION.get((e["language"],aff))
            pdocs=[(a["locus"],q) for a in old[dest] if (q:=explicit_independent_prefix(a,e["language"],base,aff))]
            if not function or not pdocs or src not in pivot or not pivot[src]["documented_first_component"]:
                status="prefix_scope_requires_separate_earliest_formation_analysis"
            else:
                status="documentary_independent_prefix_root_model"
                f=e["family"].split(":")[-1]; le=e["language"]
                prefix_records[dest].append(dict(archive_id=dest,family=e["family"],language=le,word=word,
                    base=base,source_scope=src,first_component=aff+"-",
                    stable_model=f"stage643:model:{f}:{le}:prefix:{function}:{aff}",
                    source_earliest_formation=pivot[src]["documented_first_component"],function=function,
                    documentary_loci=pdocs,morphynet_row=e["loc"],current_membership_changed=False,
                    only_within_root_model_scope=True,stage48_root_independent_prefix_precedence=True))
        elif dest=="et11:membership:664":
            status="known_historical_competing_claim_preserved"
        elif src not in pivot or not pivot[src]["documented_first_component"]:
            status="no_subject_prior_component"
        else:
            doc=[(a["locus"],x) for a in old[dest] if (x:=explicit_attachment(a,e["language"],base,aff))]
            if not doc:status=why
            else:
                status="exact_later_suffix_and_earlier_model_attested"
                collected[dest].append(dict(archive_id=dest,family=e["family"],language=e["language"],word=word,
                    base=base,source_scope=src,first_component=pivot[src]["documented_first_component"],stable_model=key,
                    second_suffix=aff,documentary_loci=doc,morphynet_row=e["loc"],current_membership_changed=False))
        t[status]+=1
        check.append(dict(archive_id=dest,word=word,source=src,reason=status))
    out=[]
    for i,items in sorted(collected.items()):
        if len({(x["stable_model"],x["first_component"]) for x in items})==1:out.append(items[0])
        else:t["reconciled_article_different_model_pivots_open"]+=1
    prefixes=[]
    for scope,items in sorted(prefix_records.items()):
        if len({(x["stable_model"],x["first_component"]) for x in items})==1:prefixes.append(items[0])
        else:t["competing_independent_prefix_analyses_stay_open"]+=1
    r=dict(edges=len(edges),outcomes=dict(t),verified_later_scope_count=len(out),
           verified_root_prefix_scope_count=len(prefixes),
           prefix_sha256=dump(work/"documented-independent-native-prefixes.jsonl.gz",prefixes),
           output_sha256=dump(work/"documented-serial-morphynet-formations.jsonl.gz",out),
           audit_sha256=dump(work/"serial-morphynet-formation-decision-census.jsonl.gz",check),
           rooted_membership_changes=0,production_changed=False)
    (work/"documented-serial-morphynet-formations-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--include-original-english",action="store_true")
    a=p.parse_args();run(a.work,a.member,a.include_original_english)
