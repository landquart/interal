"""Rebind exact already-admitted readings from the priority historical lookup queue."""
from argparse import ArgumentParser
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import LS_URL
from scout_lewis_short_first_header_bracketed_parents import load_hints
from verify_manufactura_recipient_cohort import editorial

LABEL="priority-located-formation-paths"
CASES={
 "1586":("ag","fr","activer","to activate (to encourage development or induce increased activity; to stimulate)","verb",
  "activer.html","fe2ce3515af7707a415127f980e582fe0c781943b7947100d2253431a2390d18",
  "https://www.cnrtl.fr/etymologie/activer/verbe",("Dér. de actif","mettre en activité"),
  "From actif, both from Latin activus."),
 "2722":("clam","en","proclamation","A statement which is proclaimed; a formal public announcement.","noun",
  "en-proclamation.html","c59e3f5db8753ec21e2732604fda3cac764fb39acd61a4e9f85eeb02f430cd39",
  "https://www.ahdictionary.com/word/search.html?q=proclamation",("especially an official public announcement",),
  "from Anglo-Norman and Old French proclamacion, from Late Latin proclāmātiō, from the verb Latin prōclāmō."),
 "2735":("clam","de","Proklamation","proclamation","noun",
  "de-Proklamation.html","3a18923565c65fb13f4b8efe7d60b154a7c16a6cc6b46d142b2363fb25de02a1",
  "https://www.duden.de/rechtschreibung/Proklamation",("französisch proclamation","spätlateinisch proclamatio","zu lateinisch proclamare"),
  "Borrowed from French proclamation, from Late Latin prōclāmātiō."),
 "2770":("clam","it","proclamazione","declaration, proclamation","noun",
  "proclamazione.html","6783b486e14aae08b25dcecaa47f6ce6ca26bc9fb1b92b1adce2d45d92d6a556",
  "https://www.treccani.it/vocabolario/proclamazione/",("proclamatio -onis","dichiarazione pubblica"),
  "Borrowed from Late Latin prōclāmātiōnem, from Latin prōclāmō."),
}
def run(work,native,lewis,editors):
    ids={"et11:membership:"+i for i in (*CASES,"1585","2769")}
    data={q["scope"]:q for q in locked(work,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in ids}
    development={r["id"] for g in locked(work,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
                 for r in g["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=development: raise ValueError("non-development input")
    arc={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
         if q["archive_id"] in ids}
    eq=load_hints(lewis)["proclamatio","proclamo"]
    if eq["child_locus"][0]!="n38470" or eq["possible_parent_locus"][0]!="n38472":
        raise ValueError("wrong bracketed historical parent")
    verb=editorial("proclamare.html","bdfcfc242db57a32afa03f28c9fc21eceecd42a8e1d5ec8df70693b2d532daf2",
         "https://www.treccani.it/vocabolario/proclamare/",("comp. di pro-","clamare","gridare"),editors)
    out=[]
    for i,(f,l,w,gloss,pos,html,pin,url,cues,etym) in sorted(CASES.items()):
        s="et11:membership:"+i
        q,a=data[s],arc[s]
        if (q["family"],q["language"],q["word"],q["gloss"],q["authority"])!=(
             "et11:family:"+f,l,w,gloss,"exact_confirmed_archive_scope") or q["role"]=="base" or q.get("owner"):
            raise ValueError("existing confirmed exact working identity required")
        if (q["lexeme"],q["sense"],q["word"])!=(a["lexeme"],a["sense"],a["word"]) or a["archived_pos"]!=pos or etym not in a["native_etymology"]:
            raise ValueError("existing signed definition/etymology slot changed")
        loc=a["native_locus"]
        if loc[2]!=0:raise ValueError("wrong reading slot")
        pub=editorial(html,pin,url,cues,editors)
        if i=="1586":
            p=data["et11:membership:1585"]
            model="stage643:model:ag:fr:latin-pivot:activus"
            component="-iv"
            if (p["word"],p["documented_model"],p["documented_first_component"])!=("actif",model,component):
                raise ValueError("local parent model drifted")
            if a["classical_chain"][0]["entry"]!="n620":raise ValueError("wrong activus source")
            sources=[pub,loc,[LS_URL,"n620",a["classical_chain"][0]["byte_sha256"]]]
            reason="The literal stimulatory reading continues the French derivative of actif; the earliest approved branch is Latin activus, not the later French verb ending or a device-only reading."
        else:
            p=data["et11:membership:2769"]
            component="pro-"
            if (p["word"],p["documented_model"],p["documented_first_component"])!=("proclamare","stage643:model:clam:it:prefix:forward:pro",component):
                raise ValueError("already documented original forward-prefix evidence drifted")
            model=f"stage643:model:clam:{l}:prefix:forward:pro"
            sources=[pub,loc,verb,[LS_URL,*eq["child_locus"]],[LS_URL,*eq["possible_parent_locus"]]]
            reason="The exact recipient noun continues late Latin proclamatio, whose first header names proclamo and whose earliest independently documented divergence is pro- before clamare. The late nominalization is not an independent initial formation."
        if q["documented_model"] not in (None,model):raise ValueError("conflicting archived model")
        out.append(dict(archive_id=s,family=q["family"],language=l,word=w,lexeme=q["lexeme"],sense=q["sense"],
            first_component=component,stable_model=model,reference=sources,decision_reason=reason,
            no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        shared_clam_early_source_pairs_checked_once=True,production_changed=False,output_sha256=dump(work/(LABEL+".jsonl.gz"),out))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","lewis","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.lewis,a.editors)
