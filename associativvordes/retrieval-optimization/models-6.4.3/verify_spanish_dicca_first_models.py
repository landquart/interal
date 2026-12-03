"""Join exact Spanish historical donor readings to previously documented classical first stages."""
from argparse import ArgumentParser
from hashlib import sha256
from html import unescape
from pathlib import Path
import json,re
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin,read_classical
from verify_english_gcide_first_models import load

# Published Latin accusative/infinitive spellings are checked literally.
# Reviewed normalization to the independently attested Latin head is explicit.
CASES="""9197|pon|suponer|V|sub-|prefix:under:sub|supponere|suppono|n46980:sup-pono
6158|loc|local|ADJ|-alis|latin-pivot:localis|localem|localis locus|
11807|ten|obtener|V|ob-|prefix:retention:ob|obtinere|obtineo|n31972:ob-tineo
11901|tend|atención|N|ad-|prefix:direction:ad|attentionem|attentio attendo|n4329:adt-
11321|struct|construcción|N|con-|prefix:together:con|constructionem|constructio construo|n10654:con-struo
12527|vert|divertir|V|dis-|prefix:away:dis|divertere|diuerto|n14551:di-uerto
524|scrib|escritor|N|-tor|latin-pivot:scriptor|scriptorem|scriptor scribo|
10861|solu|resolución|N|re-|prefix:back:re|resolutionem|resolutio resoluo|n41359:re-soluo
2506|ced|acceso|N|ad-|prefix:direction:ad|accessum|accessus accedo|n318:ac-cedo
10561|sequ|consecuencia|N|con-|prefix:continuous_following:con|consequentia|consequentia consequor|n10479:con-sequor
10860|solu|resolver|V|re-|prefix:back:re|resolvere|resoluo|n41359:re-soluo
11903|tend|pretender|V|prae-|prefix:before:prae|praetendere|praetendo|n38061:prae-tendo
8845|pend|depender|V|de-|prefix:away:de|dependere|dependeo|n13168:de-pendeo
3302|curr|discurso|N|dis-|prefix:apart:dis|discursum|discursus discurro|n14239:dis-curro
9287|port|reportar|V|re-|prefix:back:re|reportare|reporto|n41212:re-porto
9735|quis|adquirir|V|ad-|prefix:addition:ad|acquirere|acquiro|n554:ac-quiro
1054|ven|intervención|N|inter-|prefix:between:inter|interventionem|interuentio interuenio|n24507:inter-uenio
3229|cresc|incremento|N|in-|prefix:direction:in|incrementum|incrementum incresco|n22611:in-cresco
3294|curr|concurso|N|con-|prefix:together:con|concursum|concursus concurro|n9956:con-curro
12270|tribu|distribución|N|dis-|prefix:separation:dis|distributionem|distributio distribuo|n14486:dis-tribuo
1051|ven|intervenir|V|inter-|prefix:between:inter|intervenire|interuenio|n24507:inter-uenio
1048|ven|convención|N|con-|prefix:together:con|conventionem|conuentio conuenio|n10977:con-uenio
4983|grad|progreso|N|pro-|prefix:forward:pro|progressum|progressus progredior|n38676:pro-gredior
1055|ven|prevenir|V|prae-|prefix:before:prae|praevenire|praeuenio|n38166:prae-uenio
11896|tend|extensión|N|ex-|prefix:outward:ex|extensionem|extensio extendo|n17323:ex-tendo
1622|ag|transacción|N|trans-|prefix:across:trans|transactionem|transactio transigo|n48811:trans-igo
4445|form|formal|ADJ|-alis|latin-pivot:formalis|formalem|formalis forma|
12266|tribu|atribución|N|ad-|prefix:direction:ad|attributionem|attributio attribuo|n4390:at-tribuo
1057|ven|provenir|V|pro-|prefix:forward:pro|provenire|prouenio|n39196:pro-uenio
7478|mir|admirar|V|ad-|prefix:direction:ad|admirari|admiror|n889:ad-miror
8849|pend|compensar|V|con-|prefix:together:con|compensare|compenso|n9569:com-penso
12186|trah|atracción|N|ad-|prefix:direction:ad|attractionem|attractio attraho|n4383:at-traho
12722|voc|evocar|V|ex-|prefix:out:ex|evocare|euoco|n16506:e-uoco
12718|voc|invocar|V|in-|prefix:direction:in|invocare|inuoco|n24808:in-uoco
7479|mir|admiración|N|ad-|prefix:direction:ad|admirationem|admiratio admiror|n889:ad-miror
12190|trah|contracción|N|con-|prefix:together:con|contractionem|contractio contraho|n10877:con-traho
12194|trah|distracción|N|dis-|prefix:apart:dis|distractionem|distractio distraho|n14485:dis-traho
10859|solu|disolución|N|dis-|prefix:separation:dis|dissolutionem|dissolutio dissoluo|n14429:dis-soluo
2754|clam|exclamar|V|ex-|prefix:out:ex|exclamare|exclamo|n16694:ex-clamo
7480|mir|admirable|ADJ|ad-|prefix:direction:ad|admirabilem|admirabilis admiror|n889:ad-miror
1614|ag|agente|N|agens:lexicalized_agent|latin-pivot:agens|agentem|agens|
3108|cre|creación|N|-tio|latin-pivot:creatio|creationem|creatio|
3300|curr|recurrir|V|re-|prefix:back:re|recurrere|recurro|n40675:re-curro
1305|fac|eficaz|ADJ|ex-|prefix:out:ex|efficacem|efficax efficio|n15232:ef-ficio
10092|rup|interrumpir|V|inter-|prefix:between:inter|interrumpere|interrumpo|n24446:inter-rumpo
12326|vac|evacuar|V|ex-|prefix:out:ex|evacuare|euacuo|n16424:e-uacuo
12268|tribu|contribución|N|con-|prefix:together:con|contributionem|contributio contribuo|n10901:con-tribuo
8850|pend|compensación|N|con-|prefix:together:con|compensatione|compensatio compenso|n9569:com-penso
10928|son|sonoro|ADJ|-or|latin-pivot:sonor|sonorum|sonorus sonor sono|
6970|memor|conmemorar|V|con-|prefix:together:con|commemorare|commemoro|n9325:com-memoro
11252|strig|restringir|V|re-|prefix:back:re|restringere|restringo|n41432:restringo
6741|lumin|iluminación|N|in-|prefix:direction:in|illuminationem|illuminatio illumino|n21574:inl-
10738|simil|similitud|N|-tudo|latin-pivot:similitudo|similitudo|similitudo similis|
8333|numer|enumerar|V|ex-|prefix:out:ex|enumerare|enumero|n15855:e-numero
3793|dign|indignar|V|in-|prefix:negative:in|indignari|indignor|n22823:in-dignor
12723|voc|evocación|N|ex-|prefix:out:ex|evocationem|euocatio euoco|n16506:e-uoco
5223|grat|ingrato|ADJ|in-|prefix:negative:in|ingratum|ingratus|n23387:in-gratus
2513|ced|interceder|V|inter-|prefix:between:inter|intercedere|intercedo|n24182:inter-cedo
3114|cre|procrear|V|pro-|prefix:forward:pro|procreare|procreo|n38498:pro-creo
2755|clam|exclamación|N|ex-|prefix:out:ex|exclamationem|exclamatio exclamo|n16694:ex-clamo
10865|solu|insoluble|ADJ|in-|prefix:negative:in|insolubilem|insolubilis|n23893:in-solubilis
2508|ced|accesión|N|ad-|prefix:direction:ad|accessionem|accessio accedo|n318:ac-cedo
11255|strig|constricción|N|con-|prefix:together:con|constrictionem|constrictio constringo|n10651:con-stringo
11796|ten|tenaz|ADJ|-ax|latin-pivot:tenax|tenacem|tenax|
11797|ten|tenacidad|N|-ax|latin-pivot:tenax|tenacitatem|tenacitas tenax|
7979|nasc|natividad|N|-ivus|latin-pivot:natiuus|nativitatem|natiuitas natiuus nascor|"""
NATIVE={
 "2563":("cert","certeza","N","cierto","-eza","quality"),
 "2567":("cert","incierto","ADJ","cierto","in-","negative"),
}
def go(w,base,member,lewis):
    if (digest(base),digest(member),digest(lewis))!=(BASE_LOCK,MEMBER_LOCK,LS_PIN):raise ValueError("source drift")
    q={x["scope"]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    hs=load(w,"spanish-dicca-current-scope-index-witnesses","output_sha256")
    a={}
    for x in hs:
        for i,f in x["archive_scopes"]:a.setdefault(i,[]).append(x)
    dct=read_classical(lewis); ortho={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    out=[]
    work=[line.split("|") for line in CASES.splitlines()]
    for k,(f,word,pos,donor,comp,key) in NATIVE.items():
        mid=f"native-suffix:{key}:{comp}" if comp.startswith("-") else f"prefix:{key}:{comp.rstrip('-')}"
        work.append([k,f,word,pos,comp,mid,donor,"",""])
    with sql(member) as db:
        for k,f,word,pos,component,mid,donor,inter,early in work:
            i="et11:membership:"+k;row=q[i]; family="et11:family:"+f
            evidence=[x for x in a[i] if x["directly_named_history"] and not x["alternatives_visible"] and
                    latin(x["directly_named_history"]["literal_base"])==latin(donor)]
            vocab=mid.startswith("native-suffix:") or bool(k in NATIVE)
            if vocab:
                evidence=[x for x in evidence if family in x["directly_named_history"]["same_family_base_scopes"]]
            if len(evidence)!=1:raise ValueError(("printed origin not unique",word,len(evidence)))
            t=evidence[0]; old=db.execute("SELECT pos,archive_status FROM archive_evidence WHERE id=?",(k,)).fetchone()
            if old!=({"N":"noun","ADJ":"adj","V":"verb"}[pos],"confirmed"):raise ValueError(("wrong archive classification",word,old))
            key=f"stage643:model:{f}:es:{mid}"
            if (row["family"],row["word"],row["authority"],row["language"])!=(family,word,"exact_confirmed_archive_scope","es") or row["documented_model"] not in (None,key):
                raise ValueError(("frozen word/sense is different",word))
            path=inter.split();partial=[]
            for x,y in zip(path,path[1:]):
                hits=[r for r in dct[x] if y in r["stated_parent_keys"]]
                if len(hits)!=1:raise ValueError(("selected donor link not unique",word,x,y))
                partial.append([hits[0]["entry"],hits[0]["byte_sha256"]])
            if early:
                n,form=early.split(":"); entry=ortho[n]
                segment=re.split(rb"<sense\b",entry,maxsplit=1)[0]
                variants=[latin(unescape(s.decode())) for s in re.findall(rb'<orth\b[^>]*>([^<]+)</orth>',segment)]
                if form not in variants or latin(unescape(H.search(entry)[1].decode())).replace("-","")!=path[-1]:
                    raise ValueError(("exact historical prefix not established",word,variants))
                partial.append([n,sha256(entry).hexdigest()])
            out.append(dict(archive_id=i,family=family,language="es",word=word,archive_POS=pos,lexeme=row["lexeme"],sense=row["sense"],
              first_component=component,stable_model=key,reference=[t["index_page"],t["dictionary_identifier"],LS_URL],
              source_page_locator=[t["index_row"],t["original_row_prose_sha256"]],classical_independent_entry_refs=partial,
              decision_reason=f"Historically cited donor {donor}; normalized ancestor chain {inter or donor}. {component} is the first documented substantive model.",
              normative_membership_changed=False,sense_frequency_assigned=False,model_pool_closed=False,production_changed=False))
    r=dict(scopes=len(out),distinct_first_models=len({a["stable_model"] for a in out}),
           output_sha256=dump(w/"spanish-dicca-attested-first-models.jsonl.gz",out),production_changed=False)
    (w/"spanish-dicca-attested-first-models-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","member","lewis"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();go(a.work,a.base,a.member,a.lewis)
