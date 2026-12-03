"""Review a cross-language donor match only when the exact lexical branch is corroborated."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import LS_URL,latin
from verify_english_gcide_first_models import load

M="https://www.merriam-webster.com/dictionary/"
D="https://www.duden.de/rechtschreibung/"
R="https://dle.rae.es/"
# Each row is an independently checked exact publisher reading, not a review
# inferred from a shared spelling or from the candidate generator alone.
ALLOW={
 "10455":("сегмент","segment","segmentum","noun","https://gufo.me/dict/mas/%D1%81%D0%B5%D0%B3%D0%BC%D0%B5%D0%BD%D1%82"),
 "11153":("Stabilität","stability","stabilis","noun",D+"Stabilitaet"),
 "11272":("structure","To give structure to","structura","verb",M+"structure"),
 "12445":("verdad","truth","ueritas","noun",R+"verdad"),
 "1739":("alterner","to alternate","alternus","verbe","https://www.cnrtl.fr/etymologie/alterner"),
 "3090":("Kreation","created by God","creatio","noun",D+"Kreation"),
 "4310":("flexible","flexible","flexibilis","adj",R+"flexible"),
 "4336":("fluid","Any substance which can flow","fluidus","noun",M+"fluid"),
 "8480":("ordinary","order of a litur","ordinarius","noun",M+"ordinary"),
 "9951":("rector","In the Anglican Church","rector","noun",M+"rector"),
}
HOLD={"664":"Owner review pending: the sense-related ancient explanation does not decide between auditor and direct audire.",
      "4292":"Do not project the French formation into the German head without an independently specific editorial donor clause."}
def run(w):
    old={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    b=gzip.decompress((w/"classical-exact-model-route-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/"classical-model-route-receipt.json").read_text())["exact_route_sha256"]:
        raise ValueError("earlier verbatim dictionary lanes have drifted")
    src={x["archive_id"]:x for x in map(json.loads,b.splitlines())}
    anchors=defaultdict(list)
    for a in old.values():
        key=a["documented_model"]
        if key and ":latin-pivot:" in key and a["authority"]=="exact_confirmed_archive_scope":
            anchors[a["family"],key.split(":latin-pivot:")[-1]].append(a)
    out=[]
    for id,(word,gloss,pivot,pos,url) in sorted(ALLOW.items()):
        k="et11:membership:"+id;x=src[k];a=old[k]
        proof=anchors[a["family"],pivot]
        possible={q["documented_first_component"] for q in proof if q["scope"]!=k}
        matching=[o for o in x["classical_chain"] if latin(o["word"])==pivot]
        if not proof or len(possible)!=1 or len(matching)!=1 or x["unlinked_latin_mentions"] or x["status"] not in {"independent_single_historical_head","independent_directed_classical_chain_on_exact_native_scope"}:
            raise ValueError(("not a stable unique exact cross-recipient pivot",word,possible))
        c=next(iter(possible));l=a["language"];f=a["family"].split(":")[-1]
        stable=f"stage643:model:{f}:{l}:latin-pivot:{pivot}"
        if a["word"]!=word or gloss not in a["gloss"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base" or a["documented_model"] not in (None,stable):
            raise ValueError(("incorrect exact lexical identity",word))
        q=matching[0];ref=[url,[LS_URL,q["entry"],q["byte_sha256"]],x["native_locus"]]
        if id=="1739":ref.append("https://www.treccani.it/vocabolario/alternare/")
        out.append(dict(archive_id=k,word=word,language=l,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
                        exact_archive_POS=pos,first_component=c,stable_model=stable,reference=ref,
                        lexical_archive_scope_proofs=sorted(q["scope"] for q in proof if q["scope"]!=k),
                        decision_reason="An explicitly named lexical route traverses the same unique historically proven formative pivot; not a spelling-only inference.",
                        all_senses_do_not_share_frequency=True,membership_unchanged=True,production_changed=False))
    p=dict(exact_current_cross_recipient_pivot_scopes=len(out),documented_holds=HOLD,production_changed=False,
           output_sha256=dump(w/"cross-recipient-pinned-latent-classical-pivots.jsonl.gz",out))
    (w/"cross-recipient-pinned-latent-classical-pivots-receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser();p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)
