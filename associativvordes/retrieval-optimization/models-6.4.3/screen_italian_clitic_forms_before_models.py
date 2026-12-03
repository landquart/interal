"""Reject the form-only reading of independently verified Italian enclitics as models."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from hashlib import sha256
import gzip,json,tarfile
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN

CLITICS=set("ci cela cele celi celo cene gli gliela gliele glieli glielo gliene la le li lo mi mela mele meli melo mene ne si sela sele seli selo sene ti tela tele teli telo tene vi vela vele veli velo vene".split())
LOCAL_EDITION="075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80"
def ftype(v):
    return v.startswith("VER:") and any(x in CLITICS for x in v.partition(":")[2].split("+"))
def run(work,base,morph,native):
    if (digest(base),digest(morph),digest(native))!=(BASE_LOCK,ARCHIVE_PIN,LOCAL_EDITION):
        raise ValueError("wrong source revision")
    route=json.loads((work/"new-exact-base-route-frequency-triage-receipt.json").read_text())
    b=gzip.decompress((work/"new-exact-base-route-frequency-triage.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=route["output_sha256"]:raise ValueError("change in input candidate census")
    newer=[r for s in b.splitlines() if (r:=json.loads(s))["language"]=="it"]
    with sql(base) as d:
        old=list(d.execute("SELECT id,word,family,role,model_id FROM archival_diagnostic WHERE language='it'"))
    taps={x["word"] for x in newer}|{x[1] for x in old}
    with tarfile.open(morph,"r:gz") as z:
        f=z.extractfile("current_version/morph-it_048.txt")
        if f is None:raise ValueError("missing published morphological lexicon")
        a=f.read()
    if sha256(a).hexdigest()!=MORPH_PIN:raise ValueError("different recorded Morph-it body")
    m=defaultdict(list)
    for i,b in enumerate(a.split(b"\n"),1):
        x=b.rstrip(b"\r").decode("latin1").split("\t")
        if len(x)==3 and x[0] in taps:m[x[0]].append((i,*x))
    supported={w:x for w,x in m.items() if len({q[2] for q in x})==1 and all(ftype(q[3]) and q[2]!=w for q in x)}
    possible=set(supported);native_rows=defaultdict(list);n=0
    if possible:
        pre=tuple(w.encode("utf8") for w in possible)
        with gzip.open(native,"rb") as f:
            for n,b in enumerate(f,1):
                if not any(w in b for w in pre):continue
                a=json.loads(b)
                if a.get("word") not in possible or a.get("lang_code")!="it":continue
                c=[]
                for k,s in enumerate(a.get("senses",[])):
                    if s.get("glosses"):c.append([k,s.get("form_of"),s.get("alt_of"),s.get("tags")])
                native_rows[a["word"]].append([n,a.get("pos"),c,sha256(b).hexdigest()])
        if n!=805088:raise ValueError("incomplete localized lexicon")
    out=[]
    for a in newer:
        w=a["word"]
        if w not in supported:continue
        d=supported[w];lemma=d[0][2]
        if a["pos"]!="verb" or {q[-1] for q in a["archive_base_scopes"]}!={lemma}:continue
        rows=native_rows[w]
        if any(q[1] not in {"verb","suffix"} for q in rows):continue
        slots={q[-1].strip("-") for x in a["loci"] for q in x[-1] if q[2]==lemma and q[3]=="suffix"}
        if not slots or not slots<=(set(p for q in d for p in q[3].split("+"))&CLITICS):continue
        out.append(dict(candidate_word=w,language="it",family=a["family"],lexical_base=lemma,
            positive_original_token_frequency_preserved=bool(a["exact_approved_spelling_rows"]),
            morphological_database_loci=d,localized_dictionary_loci=rows,
            explicit_derivational_template_contradicted=True,allowed_as_separate_model_member=False,
            reassigned_IPM=False,new_normative_membership=False,may_have_other_true_lexeme_scope_reviewed_separately=True))
    old_possible=[[i,w,f,r,m0] for i,w,f,r,m0 in old if w in supported]
    r=dict(es_or_other_language_impacted=False,unique_supported_verbal_clitic_headwords=len(supported),
           unbound_or_independent_model_leads_screened=len(newer),new_clitic_false_model_paths_rejected=len(out),
           affected_approved_candidate_paths=sum(x["positive_original_token_frequency_preserved"] for x in out),
           existing_archival_exact_title_flags_for_review=old_possible,
           confirmed_archive_memberships_removed=0,production_changed=False,
           output_sha256=dump(work/"verified-italian-clitic-model-exclusions.jsonl.gz",out))
    (work/"verified-italian-clitic-model-exclusions-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","base","morph","native"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.morph,a.native)
