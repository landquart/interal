"""Bind the independently named Anglo-French clothing noun, not its Latin parallel."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from lxml import html
import json,re
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

SCOPE="et11:membership:12561"
STABLE="stage643:model:vest:en:native-suffix:result:-ure"
DOCS=(
 ("vesteure.html","https://anglo-norman.net/entry/vesteure","a44c78c7af0fef9100d92b4d097cd688da12d2c54baad4fb9de5cdb3274e7ed8"),
 ("cnrtl-veture.html","https://www.cnrtl.fr/etymologie/v%C3%AAture","b96a035fb26cb6a1a11b85eab8bfeb3dafb84db66673be758ab59529a709acd9"),
 ("cnrtl-vetir.html","https://www.cnrtl.fr/etymologie/v%C3%AAtir","2cbdfca8905830f3a0d33025c3ef3fa3973af5dead5ffeb935438cb787212eb5"),
)
def run(w,cache,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("wrong pinned lexical parent volume")
    docs=[]
    for fn,url,pin in DOCS:
        p=cache/fn
        if digest(p)!=pin:raise ValueError("pinned editorial input changed")
        docs.append(html.fromstring(p.read_bytes()))
    noun,fr,frv=docs
    if not noun.xpath('//*[@class="trans"][@id="id1" and text()="clothing, clothes"]') or not noun.xpath('//*[@id="entryTitle" and starts-with(text(),"vesture")]'):
        raise ValueError("historical clothing noun did not pass the exact head/sense gate")
    t=" ".join(fr.text_content().split()); v=" ".join(frv.text_content().split())
    if not re.search(r"Dér\. de\s+vêtir.{0,65}suff\.\s*-ure",t) or not re.search(r"Du lat\.\s+vestire",v):
        raise ValueError("explicit independent French suffix or earlier verb evidence unavailable")
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")[SCOPE]
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")[SCOPE]
    if (x["language"],x["word"],x["family"],h["archived_pos"],x["gloss"],h["latin_mention_sequence"][0]["key"])!=("en","vesture","et11:family:vest","noun","A covering of, or like, clothing.","uestitura"):
        raise ValueError("exact historical model would cross archival lexical reading")
    if x["authority"] not in {"prior_owner_working_scope","exact_confirmed_archive_scope"} or x["documented_model"] not in (None,STABLE) or x.get("owner_derivative_rank_exclusion"):
        raise ValueError("would cross owner authority or earlier exact model decision")
    b,=[m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n50732"]
    if latin(H.search(b)[1].decode())!="uestio":raise ValueError("no exact earlier clothing verb")
    ref=[[u,p] for _,u,p in DOCS]+["https://www.merriam-webster.com/dictionary/vesture",[LS_URL,"n50732",sha256(b).hexdigest()],["pinned_exact_native_scope",h["native_locus"]]]
    out=[dict(archive_id=SCOPE,word=x["word"],language=x["language"],family=x["family"],lexeme=x["lexeme"],sense=x["sense"],
         exact_archive_POS="noun",stable_model=STABLE,first_component="-ure",membership_unchanged=True,frequency_transferred=False,production_changed=False,reference=ref,
         decision_reason="The original English dictionary links its exact garment and figurative covering head to the independent Anglo-French noun from vestir. The original Anglo-Norman and French editors corroborate the exact head and local -ure derivation. Its separately printed Latin vestitura parallel is preserved as a conflicting source lead, not taken as the borrowed node or assigned its frequency.")]
    slug="anglo-norman-vesture-exact-neutral-branches"
    p=dict(exact_scopes=1,ancient_parallel_not_joined_into_this_native_suffix_model=True,production_changed=False,output_sha256=dump(w/(slug+".jsonl.gz"),out))
    (w/(slug+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","cache","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache,a.lewis)
