"""Bind verified original formative nodes when no older working model anchors the exact donor."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from audit_remaining_earliest_source_paths import locked
from verify_english_gcide_first_models import load

# New historical nodes were inspected in the pinned classical article and
# corroborated against exact current lexical etymology. Orthographic
# prefixes in a modern spelling are not accepted as model evidence.
RULE={
 "superuenio":("ven","n46915","supra:super","super-","come over or upon"),
 "insanus":("san","n23721","negative:in","in-","unsound in mind"),
 "contrauenio":("ven","n10887","against:contra","contra-","to oppose"),
 "sufficio":("fac","n46416","under:sub","sub-","facio"),
 "superuiuo":("viv","n46921","beyond:super","super-","to outlive"),
 "inanimatus":("anim","n22181","negative:in","in-","lifeless"),
 "occurro":("curr","n32128","against:ob","ob-","run to meet"),
 "infinitus":("fin","n23210","negative:in","in-","boundless"),
 "inflexibilis":("flex","n23246","negative:in","in-","cannot be bent"),
 "ascribo":("scrib","n3900","direction:ad","ad-","to annex by writing"),
 "circumscribo":("scrib","n8284","around:circum","circum-","draw a line around"),
 "proscribo":("scrib","n39012","forward:pro","pro-","to write before or in front"),
 "praeiudicium":("judic","n37672","before:prae","prae-","a preceding judgment"),
 "collaboro":("labor","n9005","together:con","con-","to labor with or together"),
 "demens":("ment","n12992","away:de","de-","out of one's mind"),
 "commercium":("merc","n9357","together:con","con-","Commercial intercourse"),
 "denego":("neg","n13086","intensive:de","de-","To deny a thing"),
 "dissentio":("sent","n14381","apart:dis","dis-","to differ in sentiment"),
 "innumerabilis":("numer","n23579","negative:in","in-","countless"),
 "extraordinarius":("ordin","n17392","outside:extra","extra-","out of the common order"),
 "expendo":("pend","n17005","out:ex","ex-","To weigh out"),
 "dispenso":("pend","n14312","apart:dis","dis-","distribute by weight"),
 "supporto":("port","n46983","under:sub","sub-","to carry"),
 "deporto":("port","n13211","away:de","de-","to carry off"),
}
ALLOW={
 "1012":("superuenio","supervenīre"),"10215":("insanus","īnsānus"),"1061":("contrauenio","contrāvenīre"),
 "1172":("sufficio","sufficiō"),"12643":("superuiuo","supervīvere"),"1788":("inanimatus","inanimātus"),
 "3256":("occurro","occurrō"),"4207":("infinitus","īnfīnītus"),"4222":("infinitus","īnfīnītus"),"4328":("inflexibilis","īnflexibilis"),
 "464":("ascribo","āscrībere"),"465":("circumscribo","circumscrībō"),"473":("proscribo","prōscrībō"),
 "5672":("praeiudicium","praeiūdicium"),"5687":("praeiudicium","praeiūdicium"),"5834":("collaboro","collabōrō"),
 "7036":("demens","demens"),"7068":("commercium","commercium"),"7078":("commercium","commercium"),"7086":("commercium","commercium"),
 "8094":("denego","dēnegāre"),"819":("dissentio","dissentiō"),"8308":("innumerabilis","innumerābilis"),
 "8540":("extraordinarius","extrāordinārius"),"8818":("expendo","expendō"),"8871":("dispenso","dispēnsāre"),
 "9241":("supporto","supportō"),"9273":("deporto","dēportāre"),
}
DEPENDENT_NOT_PROMOTED={
 "12611":"Attached direct corpus label also names super independently; require a verified donor chain rather than treating raw target sequence as a unique donor.",
 "10635":"Classical text explicitly presents designo/dissigno; reconcile the force of de- before allocating a distinct root branch.",
 "5673":"Two archived families have the same form and legal meaning; do not apply cross-family prefix without the correct root boundary.",
 "2857":"Latin cognosco is named but the target nominal lexical history needs fuller proof before assigning the first meaningful root layer.",
 "991":"Do not turn an indirect association to the verb into a modern street derivational model without naming its historical nominal parent."
}
def run(w,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("new exact Latin edition is not approved")
    need={x[1] for x in RULE.values()};anc={}
    for match in E.finditer(lewis.read_bytes()):
        j=match[1].decode()
        if j in need:
            h=H.search(match[0])[1].decode()
            text=" ".join(re.sub("<[^>]+>"," ",match[0].decode()).split())
            anc[j]=[h,text,sha256(match[0]).hexdigest()]
    for k,(_,j,_,_,fragment) in RULE.items():
        h,t,d=anc[j]
        if "-" not in h or latin(h).replace("-","")!=k or fragment.casefold() not in t.casefold():
            raise ValueError(("the pinned authoritative Latin head/role changed",k,j))
    old={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    exact=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    out=[]
    for num,(node,literal) in ALLOW.items():
        i="et11:membership:"+num;a=old[i];q=exact[i];f,j,role,c,fragment=RULE[node];model=f"stage643:model:{f}:{a['language']}:prefix:{role}"
        if a["family"]!="et11:family:"+f or (a["lexeme"],a["sense"],a["word"])!=(q["lexeme"],q["sense"],q["word"]) or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base" or a.get("owner_derivative_rank_exclusion") or a["documented_model"] not in (None,model):
            raise ValueError(("exact current archived reading differs",i))
        donors=q["latin_mention_sequence"]
        if len(donors)!=1 or donors[0]["key"]!=node or q["status"]!="not_in_exact_classical_edition" or literal not in q["native_etymology"]:
            raise ValueError(("exact current reading does not explicitly name uniquely reconciled segmented head",i))
        head,_,proof=anc[j]
        out.append(dict(archive_id=i,word=a["word"],family=a["family"],language=a["language"],lexeme=a["lexeme"],sense=a["sense"],
            exact_archive_POS=q["archived_pos"],first_component=c,stable_model=model,
            reference=[[LS_URL,j,head,proof],["current_independently_pinned_native_entry",q["native_locus"]]],
            decision_reason="Formative root role corroborated by the described lexical meaning and literal named donor of this exact reading, not an approximate modern suffix.",
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="verified-independent-segmented-ancient-formations"
    p=dict(exact_new_word_histories=len(out),distinct_named_ancient_nodes=len({u[0] for u in ALLOW.values()}),by_language=dict(Counter(q["language"] for q in out)),
       deliberately_open_Donor_or_semantic_conflicts=DEPENDENT_NOT_PROMOTED,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--lewis",type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)
