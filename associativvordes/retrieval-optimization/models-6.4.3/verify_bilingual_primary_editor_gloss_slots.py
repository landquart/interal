"""Independently bind exact translated archival glosses using current primary editor entries."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from lxml import html
import gzip,json,re
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

CASES={
 "7031":("de","mental","adj","ment","mentalis","-alis","n28722","de-mental.html",
         "da57e6d5c57a8b3733f96bed3eb5b2e7b56db4ece205560397774665c62d9a5e",
         "https://www.duden.de/rechtschreibung/mental_geistig",
         ("den Bereich des Verstandes betreffend","mittellateinisch mentalis","geistig"),
         "The original German editor corroborates the archived intellectual/mental reading normally translated by the one current adjective slot, and names the same historic adjectival donor."),
 "11038":("ru","спектр","noun","spec","spectrum","-trum","n44935","ru-spektr.html",
         "924de6b2f911f82fcdda9df21235840ba49a2a2fa47cbdaf89250a14f34e418a",
         "https://gramota.ru/poisk?query=%D1%81%D0%BF%D0%B5%D0%BA%D1%82%D1%80&mode=slovari",
         ("Многоцветная полоса","светового луча через призму","spectrum"),
         "The original Russian dictionary publisher includes the exact visible-colour optical spectrum and the same named Latin donor. This does not merge other historical homonyms or create any individual-sense frequency."),
}
def run(w,source,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("original classical edition changed")
    current=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    n="stage643-one-slot-legacy-gloss-recovery-queue"
    q=locked(w,n+".jsonl.gz",n+"-receipt.json","local_private_candidate_queue_sha256")
    doc={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    out=[]
    for no,(l,word,pos,f,don,element,i,fn,pin,url,marks,why) in CASES.items():
        id="et11:membership:"+no
        x=current[id];m=f"stage643:model:{f}:{l}:latin-pivot:{don}"
        r=q.get(id)
        if r is None:
            if x["documented_model"]!=m:raise ValueError("the earlier unique-slot lexical alignment no longer exists")
            raise ValueError("replay this block before the graph rebuild or retain its signed evidence")
        if (x["language"],x["word"],x["family"],x["lexeme"],x["sense"],x["gloss"])!=(l,word,"et11:family:"+f,r["lexeme"],r["sense"],r["archival_gloss"]) or x["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or x["role"]=="base" or x.get("owner_derivative_rank_exclusion") or x["documented_model"] not in (None,m):
            raise ValueError(("unsafe or conflicting source lexical mapping",id))
        if r["candidate_current_dictionary_POS"]!=pos or r["explicit_direct_latin"]!=[don] or r["possible_known_family_pivots"]!={don:[element]} or r["review_state"]!="one_old_pivot_with_directed_ancestry_check_gloss_in_original_dictionary":
            raise ValueError(("different exact donor or current single slot",id))
        p=source/fn
        if digest(p)!=pin:raise ValueError(("original modern editor bytes changed",fn))
        text=" ".join(html.fromstring(p.read_bytes()).text_content().split())
        if not all(t.casefold() in text.casefold() for t in marks):raise ValueError(("unsupported exact modern gloss or etymology",fn))
        b=doc[i]
        if latin(H.search(b)[1].decode())!=don or [i,sha256(b).hexdigest()] not in r["classical_loci"]:
            raise ValueError("unreconciled earlier historical role")
        out.append(dict(archive_id=id,language=l,word=word,family=x["family"],lexeme=x["lexeme"],sense=x["sense"],exact_archive_POS=pos,
            first_component=element,stable_model=m,decision_reason=why,reference=[[url,pin],[LS_URL,i,sha256(b).hexdigest()],["frozen_current_slot",r["candidate_current_locus"]]],
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="independent-german-russian-primary-gloss-branches"
    p=dict(exact_current_scopes=len(out),conducted_solely_on_prior_confirmed_archive_scopes=True,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","source","lewis"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.source,z.lewis)
