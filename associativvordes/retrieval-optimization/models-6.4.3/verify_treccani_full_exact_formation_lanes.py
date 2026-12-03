"""Apply reviewed literal Italian and independent classical historical paths."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import json,re
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin,read_classical
from verify_english_gcide_first_models import load

CASES="""3383|cur|sicuro|adj|se-|prefix:apart:se|securus|securus|n43283:se-curus
889|sent|consentire|verb|con-|prefix:together:con|consentire|consentio|n10470:con-sentio
1355|fac|perfetto|adj|per-|prefix:completion:per|perfectus|perfectus perficio|n34910:per-ficio
2893|cogn|riconoscere|verb|re-|prefix:back:re|recognoscere|recognosco|n40608:re-cognosco
7990|nasc|natura|noun|-tura|latin-pivot:natura|natura|natura nascor|
2524|ced|accesso|noun|ad-|prefix:direction:ad|accessus|accessus accedo|n318:ac-cedo
9303|port|riportare|verb|re-|prefix:back:re|reportare|reporto|n41212:re-porto
11337|struct|costruire|verb|con-|prefix:together:con|construere|construo|n10654:con-struo
12850|volu|rivolgere|verb|re-|prefix:back:re|revolvere|reuoluo|n41619:re-uoluo
1075|ven|intervenire|verb|inter-|prefix:between:inter|intervenire|interuenio|n24507:inter-uenio
7989|nasc|naturale|adj|-tura|latin-pivot:natura|naturalis|naturalis natura nascor|
2517|ced|procedere|verb|pro-|prefix:forward:pro|procedere|procedo|n38435:pro-cedo
10572|sequ|conseguenza|noun|con-|prefix:continuous_following:con|consequentia|consequentia consequor|n10479:con-sequor
9206|pon|comporre|verb|con-|prefix:together:con|componere|compono|n9647:com-pono
11338|struct|costruzione|noun|con-|prefix:together:con|constructio|constructio construo|n10654:con-struo
11344|struct|distruggere|verb|de-|prefix:away:de|destruere|destruo|n13471:de-struo
1064|ven|convenzione|noun|con-|prefix:together:con|conventio|conuentio conuenio|n10977:con-uenio
1631|ag|attivo|adj|-iv|latin-pivot:activus|activus|actiuus ago|
10873|solu|risolvere|verb|re-|prefix:back:re|resolvere|resoluo|n41359:re-soluo
12277|tribu|attribuire|verb|ad-|prefix:direction:ad|attribuere|attribuo|n4390:at-tribuo
11204|st|sostanza|noun|sub-|prefix:under:sub|substantia|substantia substo|n46091:sub-sto
3452|da|tradizione|noun|trans-|prefix:across:trans|traditio|traditio trado|n48671:transdo
1069|ven|provenire|verb|pro-|prefix:forward:pro|provenire|prouenio|n39196:pro-uenio
8524|ordin|ordinario|adj|-arius|latin-pivot:ordinarius|ordinarius|ordinarius ordo|
4466|form|trasformare|verb|trans-|prefix:across:trans|transformare|transformo|n48788:trans-formo
2519|ced|precedere|verb|prae-|prefix:before:prae|praecedere|praecedo|n37368:prae-cedo
11262|strig|costringere|verb|con-|prefix:together:con|constringere|constringo|n10651:con-stringo
531|scrib|descrivere|verb|de-|prefix:away:de|describere|describo|n13337:de-scribo
982|aper|apertura|noun|-tura|latin-pivot:apertura|apertura|apertura aperio|
7987|nasc|nazione|noun|-tio|latin-pivot:natio|natio|natio nascor|
12279|tribu|contribuire|verb|con-|prefix:together:con|contribuere|contribuo|n10901:con-tribuo
12282|tribu|distribuzione|noun|dis-|prefix:separation:dis|distributio|distributio distribuo|n14486:dis-tribuo
8860|pend|dipendere|verb|de-|prefix:away:de|dependere|dependeo|n13168:de-pendeo
4468|form|informare|verb|in-|prefix:direction:in|informare|informo|n23273:in-formo
12738|voc|provocare|verb|pro-|prefix:forward:pro|provocare|prouoco|n39228:pro-uoco
12401|val|valido|adj|-idus|latin-pivot:ualidus|validus|ualidus ualeo|
9216|pon|supporre|verb|sub-|prefix:under:sub|supponere|suppono|n46980:sup-pono
11914|tend|estendere|verb|ex-|prefix:outward:ex|extendere|extendo|n17323:ex-tendo
11921|tend|attendere|verb|ad-|prefix:direction:ad|attendere|attendo|n4329:adt-
4473|form|trasformazione|noun|trans-|prefix:across:trans|transformatio|transformatio transformo|n48788:trans-formo
11200|st|stazione|noun|-tio|latin-pivot:statio|statio|statio sto|
8619|pat|passione|noun|-sio|latin-pivot:passio|passio|passio patior|
10874|solu|risoluzione|noun|re-|prefix:back:re|resolutio|resolutio resoluo|n41359:re-soluo
3314|curr|ricorrere|verb|re-|prefix:back:re|recurrere|recurro|n40675:re-curro
4326|flex|riflettere|verb|re-|prefix:back:re|reflectere|reflecto|n40810:re-flecto
12281|tribu|distribuire|verb|dis-|prefix:separation:dis|distribuere|distribuo|n14486:dis-tribuo
5849|labor|elaborare|verb|ex-|prefix:out:ex|elaborare|elaboro|n15374:e-laboro
539|scrib|scrittura|noun|-tura|latin-pivot:scriptura|scriptura|scriptura scribo|
5851|labor|elaborazione|noun|ex-|prefix:out:ex|elaboratio|elaboratio elaboro|n15374:e-laboro
537|scrib|scrittore|noun|-tor|latin-pivot:scriptor|scriptor|scriptor scribo|
9207|pon|composizione|noun|con-|prefix:together:con|compositio|compositio compono|n9647:com-pono
9747|quis|acquisizione|noun|ad-|prefix:addition:ad|acquisitio|acquisitio acquiro|n554:ac-quiro
2515|ced|concedere|verb|con-|prefix:together:con|concedere|concedo|n9766:con-cedo
10577|sequ|perseguire|verb|per-|prefix:completion:per|persequi|persequor|n35491:per-sequor
3123|cre|creatura|noun|-tura|latin-pivot:creatura|creatura|creatura creo|
4997|grad|progresso|noun|pro-|prefix:forward:pro|progressus|progressus progredior|n38676:pro-gredior
12742|voc|revocare|verb|re-|prefix:back:re|reuocare|reuoco|n41613:re-uoco
1062|ven|convenire|verb|con-|prefix:together:con|conuenire|conuenio|n10977:con-uenio
11915|tend|estensione|noun|ex-|prefix:outward:ex|extensio|extensio extendo|n17323:ex-tendo
2704|civ|civico|adj|-icus|latin-pivot:ciuicus|ciuicus|ciuicus ciuis|
10940|son|sonoro|adj|-or|latin-pivot:sonor|sonorus|sonorus sonor sono|
9300|port|trasportare|verb|trans-|prefix:across:trans|transportare|transporto|n48870:trans-porto
4463|form|conforme|adj|con-|prefix:agreement:con|conformis|conformis|n10190:conformis
12540|vert|convertire|verb|con-|prefix:together:con|conuertere|conuerto|n11004:con-uerto
3382|cur|procurare|verb|pro-|prefix:forward:pro|procurare|procuro|n38523:pro-curo
8624|pat|pazienza|noun|-entia|latin-pivot:patientia|patientia|patientia patior|
2525|ced|accessibile|adj|ad-|prefix:direction:ad|accessibilis|accessibilis accedo|n318:ac-cedo
1070|ven|prevenire|verb|prae-|prefix:before:prae|praeuenire|praeuenio|n38166:prae-uenio
11821|ten|detenere|verb|de-|prefix:away:de|detinere|detineo|n13533:de-tineo
5000|grad|aggressione|noun|ad-|prefix:direction:ad|aggressio|aggressio aggredior|n1556:ag-gredior
7487|mir|ammirare|verb|ad-|prefix:direction:ad|admirari|admiror|n889:ad-miror
2769|clam|proclamare|verb|pro-|prefix:forward:pro|proclamare|proclamo|n38472:pro-clamo
12736|voc|invocare|verb|in-|prefix:direction:in|inuocare|inuoco|n24808:in-uoco
10007|reg|rettore|noun|-tor|latin-pivot:rector|rector|rector rego|
10875|solu|assolvere|verb|ab-|prefix:separation:ab|absoluere|absoluo|n223:ab-soluo
10802|sol|solitudine|noun|-tudo|latin-pivot:solitudo|solitudo|solitudo solus|
6751|lumin|illuminazione|noun|in-|prefix:direction:in|illuminatio|illuminatio illumino|n21574:inl-
6750|lumin|illuminare|verb|in-|prefix:direction:in|illuminare|illumino|n21574:inl-
10002|reg|correzione|noun|con-|prefix:intensive:con|correctio|correctio corrigo|n11292:cor-rigo
10106|rup|corrompere|verb|con-|prefix:intensive:con|corrumpere|corrumpo|n11310:cor-rumpo
11822|ten|detenzione|noun|de-|prefix:away:de|detentio|detentio detineo|n13533:de-tineo
3315|curr|escursione|noun|ex-|prefix:out:ex|excursio|excursio excurro|n16750:ex-curro
8864|pend|compensare|verb|con-|prefix:together:con|compensare|compenso|n9569:com-penso
12280|tribu|contribuzione|noun|con-|prefix:together:con|contributio|contributio contribuo|n10901:con-tribuo
12740|voc|evocare|verb|ex-|prefix:out:ex|euocare|euoco|n16506:e-uoco
3179|cred|credibile|adj|-bilis|latin-pivot:credibilis|credibilis|credibilis credo|
1646|ag|transazione|noun|trans-|prefix:across:trans|transactio|transactio transigo|n48811:trans-igo"""
# A transparent, later documented Italian derivative requires its exact base's
# already verified earliest formation, not just shared spelling or ending.
LATER={
 "3386":("3383","sicurezza","noun","sicuro"),
 "2894":("2893","riconoscimento","noun","riconoscere"),
 "9299":("9300","trasporto","noun","trasportare"),
 "1632":("1631","attivare","verb","attivo"),
 "1635":("1632","attivazione","noun","attivare"),
 "8861":("8860","dipendenza","noun","dipendere"),
 "7995":("7988","nazionalista","adj","nazionale"),
}
def run(w,base,lewis):
    if (digest(base),digest(lewis))!=(BASE_LOCK,LS_PIN):raise ValueError("old scope or reference edition")
    c={a["word"]:a for a in load(w,"it-treccani-current-pos-formation-cues","output_sha256")}
    old={a["scope"].split(":")[-1]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    l=read_classical(lewis); e={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    report={}; diagnostics=Counter()
    work=[ln.split("|") for ln in CASES.splitlines()]
    for i,(unused,word,pos,term) in LATER.items():
        work.append([i,old[i]["family"].split(":")[-1],word,pos,"","",term,"",""])
    for k,f,word,pos,component,model,donor,chain,early in work:
        q=old[k]; family="et11:family:"+f; entry=c.get(word)
        if not entry or entry["explicitly_alternating_documentary_derivation"]:
            diagnostics["unavailable_or_explicitly_alternative_current_history"]+=1;continue
        if (q["family"],q["language"],q["word"],q["authority"])!=(family,"it",word,"exact_confirmed_archive_scope"):
            raise ValueError("archive scope drift")
        is_later=k in LATER
        if not [q["scope"],family,pos] in entry["current_archive_exact_PoS_scopes"] or not any(
              latin(a["literal"])==latin(donor) and a["kind"]==("direct_named_Italian_lemma" if is_later else "named_Latin_antecedent") for a in entry["leads"]):
            raise ValueError(("crossed literal publisher witnesses",word))
        source=[]
        if is_later:
            parent=report.get(LATER[k][0])
            if not parent and k=="7995":
                prior,=[z for z in load(w,"it-treccani-priority-early-formations","output_sha256")
                        if z["archive_id"]=="et11:membership:7988" and z["word"]=="nazionale"]
                if prior["stable_model"]!="stage643:model:nasc:it:latin-pivot:natio":raise ValueError("certified earlier model was changed")
                parent={**prior,"Latin_anchors":[prior["classical_etymological_locus"]]}
            if not parent or parent["word"]!=donor or parent["family"]!=family:
                diagnostics["later_local_base_lacks_proven_first_scope"]+=1;continue
            key=parent["stable_model"];component=parent["first_component"];source=parent["Latin_anchors"]
        else:
            key=f"stage643:model:{f}:it:{model}"; normalized=chain.split(); ok=True
            for x,y in zip(normalized,normalized[1:]):
                match=[m for m in l[x] if y in m["stated_parent_keys"]]
                if len(match)!=1:ok=False;break
                source.append([match[0]["entry"],match[0]["byte_sha256"]])
            if not ok:
                diagnostics["incomplete_independent_classical_chain"]+=1;continue
            if early:
                lid,variant=early.split(":"); stem=e[lid]
                intro=re.split(rb"<sense\b",stem,maxsplit=1)[0]
                forms=[latin(unescape(x.decode())) for x in re.findall(rb'<orth\b[^>]*>([^<]+)</orth>',intro)]
                if variant not in forms or latin(unescape(H.search(stem)[1].decode())).replace("-","")!=normalized[-1]:
                    raise ValueError(("incorrect early classical witness",word))
                source.append([lid,sha256(stem).hexdigest()])
        if q["documented_model"] not in (key,None):
            raise ValueError(("first model conflicts with previous proof",word))
        report[k]=dict(archive_id=q["scope"],family=family,language="it",word=word,archive_POS=pos,lexeme=q["lexeme"],sense=q["sense"],
            first_component=component,stable_model=key,reference=[entry["publisher_article"],LS_URL],
            decision_reason=f"Publisher identifies {donor}. The independently established earliest formation is {component}, not a later Italian suffix.",
            original_publisher_etymology_sha256=entry["original_etymology_sha256"],Latin_anchors=source,
            normative_membership_changed=False,model_pool_closed=False,production_changed=False)
    out=[v for _,v in sorted(report.items())]
    p=dict(scopes=len(out),distinct_models=len({r["stable_model"] for r in out}),held_diagnostics=dict(diagnostics),
           output_sha256=dump(w/"italian-treccani-classical-and-local-exact-models.jsonl.gz",out),production_changed=False)
    (w/"italian-treccani-classical-and-local-exact-models-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","lewis"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.lewis)
