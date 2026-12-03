"""Distinguish missing ancient donors from pinned entry presentation and spelling variants."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from audit_remaining_earliest_source_paths import locked

WN=re.compile("[a-z]+")
KEY=re.compile(rb'<entryFree\b[^>]*\bkey="([^"]+)"')
# Index only the primary printed orthography and the publisher's exact
# main key. A spelling printed elsewhere in an entry cannot act as its head.
def normalized_heads(lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("wrong pinned classical publisher file")
    out=defaultdict(dict)
    for e in E.finditer(lewis.read_bytes()):
        h=H.search(e[0]);k=KEY.match(e[0]);i=e[1].decode()
        if not h or not k:continue
        orth=unescape(h[1].decode())
        rawkey=unescape(k[1].decode())
        a,b=latin(orth).replace("-",""),latin(rawkey)
        if not WN.fullmatch(a):continue
        kind="exact_printed_main_head"
        if "-" in orth:kind="literal_printed_compound_segment_delimiter"
        rec=[i,sha256(e[0]).hexdigest(),orth,rawkey,kind]
        out[a][i]=rec
        if b!=a and WN.fullmatch(b):
            out[b][i]=rec[:-1]+["publisher_main_key_variant_not_printed_head"]
    return out
def run(w,lewis):
    states=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    scopes=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    catalog=normalized_heads(lewis)
    stats=Counter();rows=[]
    for i,h in sorted(states.items()):
        a=scopes[i]
        if h["status"]!="not_in_exact_classical_edition" or a["documented_model"] or a.get("owner_derivative_rank_exclusion") or a["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"} or a["role"]=="base":
            continue
        first=h["latin_mention_sequence"][0]
        v=catalog.get(first["key"],{})
        if len(v)>1:label="publisher_alias_matches_multiple_distinct_historical_lexemes"
        elif len(v)==1:label=next(iter(v.values()))[-1]
        else:label="still_absent_from_exact_pinned_primary_head_index"
        stats[a["language"],label]+=1
        if v:
            rows.append(dict(archive_id=i,word=a["word"],language=a["language"],family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
                archive_gloss=a["gloss"],current_native_quote=h["native_locus"],native_donor_literal=first,
                candidate_ancient_publisher_loci=list(v.values()),research_state=label,
                lexical_ancient_role_not_assigned=True,normative_membership_not_changed=True,production_changed=False))
    p=dict(missing_exact_ancient_donor_rows_checked=sum(stats.values()),normalized_classical_names=len(catalog),
      investigated_actual_presented_source_rows=len(rows),by_language_and_gate=[[l,s,n] for (l,s),n in sorted(stats.items())],
      stable_classical_edition_sha256=LS_PIN,production_changed=False,no_automated_lexical_or_suffix_model_admission=True)
    n="stage643-classical-publisher-presentation-recovery"
    p["private_current_scope_diagnostics_sha256"]=dump(w/(n+".jsonl.gz"),rows)
    (w/(n+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","lewis"):p.add_argument("--"+a,type=Path,required=True)
    x=p.parse_args();run(x.work,x.lewis)
