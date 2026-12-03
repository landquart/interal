"""Verify exact recipient roles against bookmarked medieval sources and exact modern authorities."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,re
from audit_mlw_bookmarked_exact_donors import ED,ROOT,PUB
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

HIST={
 "dentalis":("09",163,"dentalis vel","n13100","dens","dent"),
 "consecutiuus":("08",37,"consecutivus, -a","n10479","consequor","sequ"),
 "cognitiuus":("06",160,"cognitivus, -a","n8938","cognosco","cogn"),
 "fluiditas":("11",165,"fluiditas, -atis","n18439","fluidus","flu"),
 "alteratio":("02",33,"alteratio (-cio), -onis","n2015","alter","alter"),
}
CASES={
 "3537":("dental","en","adj","dentalis","-alis","latin-pivot:dentalis","https://www.merriam-webster.com/dictionary/dental"),
 "3572":("dentale","it","adj","dentalis","-ale","native-suffix:relational:-ale","https://www.treccani.it/vocabolario/dentale1/"),
 "10539":("consecutive","en","adj","consecutiuus","con-","prefix:continuous_following:con","https://www.merriam-webster.com/dictionary/consecutive"),
 "10557":("consécutif","fr","adj","consecutiuus","con-","prefix:continuous_following:con","https://www.cnrtl.fr/etymologie/cons%C3%A9cutif"),
 "2856":("cognitive","en","adj","cognitiuus","-ivus","latin-pivot:cognitiuus","https://www.merriam-webster.com/dictionary/cognitive"),
 "2873":("cognitif","fr","adj","cognitiuus","-ivus","latin-pivot:cognitiuus","https://www.dictionnaire-academie.fr/article/A9C2840"),
 "4356":("Fluidität","de","noun","fluiditas","-idus","latin-pivot:fluidus","https://www.duden.de/rechtschreibung/Fluiditaet"),
 "1760":("alterazione","it","noun","alteratio","-tio","latin-pivot:alteratio","https://www.treccani.it/vocabolario/alterazione/"),
}
WHY={
 "dentalis":"The published Latin adjective describes the relation to teeth. The native English head is borrowed from that Latin noun-based adjective.",
 "consecutiuus":"The published medieval following adjective independently pins the donor. The two modern editors agree on the earlier consecutus/consequi route, with the same first continuous-following prefix despite distinct later accounts of the adjective.",
 "cognitiuus":"The independently named medieval adjective is anchored in cognit- of cognoscere. Within the family already based on cogn-, -ivus is the first lexical derivation on this adjectival route, not the prefix preceding the family root.",
 "fluiditas":"The medieval fluidity noun is attested; Duden independently relates the exact liquid-property German noun to fluidus, so the inherited fluidus is earlier than nominal -ität.",
 "alteratio":"The early source describes change, not only dispute. Treccani ties the Italian change noun to late Latin alteratio, and the separately retained italic verb alterare is a base reading in this family. -tio is the first substantive model for this exact change-noun branch.",
}
def run(w,folder,lewis,modern):
    import fitz
    if digest(lewis)!=LS_PIN:raise ValueError("wrong original earlier Latin volume")
    if digest(modern)!="2ca4cbf2e42f3c5017984a62dcbb0c7fc0a49407dfe97bfe5dddf423c65d510c":raise ValueError("independent Italian edition changed")
    raw=modern.read_bytes()
    if b"der. di dente" not in raw and b"der. di <" not in raw:raise ValueError("Italian independent local formation lost")
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    earlier={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    docs={}; out=[]
    for n,(word,l,p,key,component,role,publisher) in CASES.items():
        vol,page,mark,i0,head,f=HIST[key]
        i="et11:membership:"+n; old=x[i]; a=h[i]; m=f"stage643:model:{f}:{l}:{role}"
        if (old["language"],old["word"],old["family"],a["archived_pos"],a["latin_mention_sequence"][0]["key"])!=(l,word,"et11:family:"+f,p,key):
            raise ValueError(("exact archived native reading differs",i))
        if old["documented_model"] not in (None,m) or old["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or old.get("owner_derivative_rank_exclusion") or old["role"]=="base":
            raise ValueError(("existing owner or lexical boundary would change",i))
        pdf=folder/("mlw-"+vol+".pdf")
        if vol not in docs:
            if digest(pdf)!=ED[vol][1]:raise ValueError("original BAdW PDF pin changed")
            docs[vol]=fitz.open(pdf)
        b=" ".join(docs[vol][page-1].get_text().split()); c=earlier[i0]
        if mark not in b or latin(H.search(c)[1].decode()).replace("-","")!=head:
            raise ValueError(("historical article or earlier origin locator changed",i))
        decision=WHY[key]
        if n=="3572":decision="Treccani independently identifies Italian dentale from the local noun dente. The medieval parallel is not imported as the direct formative pivot; the exact adjective takes the native -ale model."
        if n=="1760":
            if not any(r["word"]=="alterare" and r["language"]=="it" and r["family"]==old["family"] and r["role"]=="base" for r in x.values()):raise ValueError("base-scope rationale disappeared")
        sources=[[PUB,ROOT+ED[vol][0]+f"#page={page}",ED[vol][1],sha256(b.encode()).hexdigest()],
            [LS_URL,i0,sha256(c).hexdigest()],publisher,["pinned_exact_recipient_scope",a["native_locus"]]]
        if n=="1760":sources.append("https://www.treccani.it/vocabolario/alterare/")
        if n=="3572":sources.append(["pinned_recipient_editor_edition",digest(modern)])
        out.append(dict(archive_id=i,family=old["family"],language=l,word=word,lexeme=old["lexeme"],sense=old["sense"],exact_archive_POS=p,
              stable_model=m,first_component=component,decision_reason=decision,reference=sources,membership_unchanged=True,frequency_transferred=False,
              original_article_text_not_redistributed=True,production_changed=False))
    slug="mlw-exact-medieval-recipient-branches"
    receipt=dict(exact_archival_scopes=len(out),independent_donor_cohorts=len(HIST),native_or_borrowed_not_inferred_from_spelling=True,
      no_source_article_text_redistributed=True,production_changed=False,output_sha256=dump(w/(slug+".jsonl.gz"),out))
    (w/(slug+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","folder","lewis","modern"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.folder,a.lewis,a.modern)
