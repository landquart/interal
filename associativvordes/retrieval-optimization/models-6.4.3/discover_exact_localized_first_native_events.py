"""Locate directly documented native formations against exact archived base lexemes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from bind_direct_archive_formations import derive

SFX=r"[-−]([\w]+)"
MARK={
 "fr":(r"(?:dérivé(?:e)?\s+d[eu']|formé(?:e)?\s+d[eu'])\s*{}",r"(?:avec\s+le\s+suffixe|auquel\s+(?:s['’]ajoute|on ajoute)\s+le\s+suffixe)\s+"),
 "es":(r"(?:derivad[oa]\s+de|de)\s+{}",r"(?:y\s+el\s+sufijo|con\s+el\s+sufijo)\s+"),
 "it":(r"(?:derivat[oa]\s+da|deriva\s+da|da)\s+{}",r"(?:con\s+il\s+suffisso|con\s+l['’]aggiunta\s+del\s+suffisso)\s+"),
 "de":(r"(?:abgeleitet\s+von|zu|von)\s+{}",r"(?:mit\s+(?:dem\s+)?Suffix)\s+"),
 "ru":(r"(?:образован[оа]\s+от|от)\s+{}",r"(?:с\s+помощью\s+суффикса|при\s+помощи\s+суффикса|с\s+суффиксом)\s+")
}
CAUTION=re.compile(r"(?:equivalent to|see also|analysable as|compare|после заимствования|возможно|vermutlich|wahrscheinlich|forse|probabilmente|posiblemente|puede venir|peut-être|d'origine incertaine)",re.I)

def components(language,article,word):
    result=[]
    txt=article.get("etymology_text") or ""
    txt=" ".join(txt) if isinstance(txt,list) else txt
    if not txt or CAUTION.search(txt):return result
    for n,t in enumerate(article.get("etymology_templates",[])):
        for k,m in derive(t,language,word):
            result.append([k,m,"exact_typed_structural_template",n])
    r=MARK.get(language)
    if r:
        rg=r[0].format(re.escape(word))+r"(?=\W|$)[^.;]{0,140}?"+r[1]+SFX
        if re.search(rg,txt,re.I):
            s=re.search(rg,txt,re.I)
            result.append(["suffix","-"+s[1],"explicit_native_dictionary_suffix_clause",None])
    return result

def run(work,base,member):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("archive fingerprint mismatch")
    def rd(n):
        return list(map(json.loads,gzip.decompress((work/n).read_bytes()).splitlines()))
    native=rd("romance-cited-reading-evidence.jsonl.gz")
    local=rd("rebound-localized-exact-archives.jsonl.gz")
    anchor=defaultdict(list)
    with sql(base) as d,sql(member) as m:
        confirm={i:(p,st,json.loads(q)) for i,p,st,q in m.execute("SELECT id,pos,archive_status,document_json FROM archive_evidence")}
        for i,f,l,w,x,s in d.execute("SELECT id,family,language,word,lexeme_id,sense_id FROM archival_diagnostic WHERE role='base'"):
            p=confirm.get(i.rsplit(":",1)[-1])
            if not p or p[1]!="confirmed" or not p[2].get("matching_gloss_refs"):continue
            anchor[f,l].append(dict(scope=i,lexeme=x,sense=s,word=w,original_base_gloss_reference=p[2]["matching_gloss_refs"]))
    joint=defaultdict(list)
    for a in native:
        for p in a["readings"]:
            joint[a["scope"]].append((a,p,p["edition"],[p["pin"],p["source_line"],p["slot"],p["raw_sha256"]]))
    for a in local:
        for r in a["observations"]:
            if r["status"]!="exact_gloss_and_original_reference":continue
            for p in r["proof"]:joint[a["scope"]].append((a,p,p["edition"],[p["archive_sha256"],p["line"],p["slot"],p["record_sha256"]]))
    known={q["scope"] for q in rd("integrated-reviewed-bindings.jsonl.gz") if q["documented_first_component"]}
    rows=[];out=Counter()
    for i,all_cases in sorted(joint.items()):
        a=all_cases[0][0]; f,l=a["family"],a["language"]
        state="no_supported_same_family_exact_base"
        if i in known:state="prior_documented_first_component_preserved"
        elif len(anchor[f,l])==1:
            b,=anchor[f,l]; proofs=[]
            for row,q,edition,loc in all_cases:
                for k,c,m,n in components(l,q,b["word"]):
                    proofs.append([k,c,m,n,edition,loc])
            distinct={(k,c) for k,c,*_ in proofs}
            state="multiple_direct_formations_stay_open" if len(distinct)>1 else "direct_formation_not_reopened"
            if len(distinct)==1:
                k,c=next(iter(distinct))
                rows.append(dict(archive_id=i,family=f,language=l,word=a["word"],lexeme=a["lexeme"],sense=a["sense"],
                   document_base=b,first_documented_component=c,component_type=k,documentary_loci=proofs,
                   canonical_model_not_inferred_from_component_spelling=True,
                   status="earliest_direct_native_research_path_pending_lexical_homonym_review"))
                state="explicit_direct_component_with_exact_base_anchor"
        out[l,state]+=1
    r=dict(source_scopes=len(joint),path_states=[[l,k,n] for (l,k),n in sorted(out.items())],
           candidate_direct_formation_scopes=len(rows),output_sha256=dump(work/"localized-direct-native-first-event-leads.jsonl.gz",rows),
           published_membership_changes=0,production_changed=False)
    (work/"localized-direct-native-first-event-leads-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member)
