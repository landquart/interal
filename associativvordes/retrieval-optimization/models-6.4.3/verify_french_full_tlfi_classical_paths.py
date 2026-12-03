"""Verify exact current TLFi heads and independently stated Latin formative chains."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import json,re
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin,read_classical
from verify_english_gcide_first_models import load

CASES="""1583|ag|action|-tio|latin-pivot:actio|actio ago|
3358|cur|sécurité|se-|prefix:apart:se|securitas securus|n43283:se-curus
1802|anim|animation|-tio|latin-pivot:animatio|animatio animo|
12516|vert|conversation|con-|prefix:together:con|conuersatio conuerso|n10999:con-uerso
9168|pon|composition|con-|prefix:together:con|compositio compono|n9647:com-pono
9724|quis|acquisition|ad-|prefix:addition:ad|acquisitio acquiro|n554:ac-quiro
10785|sol|solitude|-tudo|latin-pivot:solitudo|solitudo solus|
8370|nutr|nourriture|-tura|latin-pivot:nutritura|nutritura nutrio|
11880|tend|intention|in-|prefix:direction:in|intentio intendo|n24136:in-tendo
9180|pon|compositeur|con-|prefix:together:con|compositor compono|n9647:com-pono
5835|labor|élaboration|ex-|prefix:out:ex|elaboratio elaboro|n15374:e-laboro
10848|solu|résolution|re-|prefix:back:re|resolutio resoluo|n41359:re-soluo
12254|tribu|attribution|ad-|prefix:direction:ad|attributio attribuo|n4390:at-tribuo
11174|st|substance|sub-|prefix:under:sub|substantia substo|n46091:sub-sto
8604|pat|patience|-entia|latin-pivot:patientia|patientia patior|
7470|mir|admiration|ad-|prefix:direction:ad|admiratio admiror|n889:ad-miror
10996|spec|inspection|in-|prefix:direction:in|inspectio inspicio|n23931:inspicio
7471|mir|admirable|ad-|prefix:direction:ad|admirabilis admiror|n889:ad-miror
508|scrib|prescription|prae-|prefix:before:prae|praescriptio praescribo|n37924:prae-scribo
9973|reg|correction|con-|prefix:intensive:con|correctio corrigo|n11292:cor-rigo
10846|solu|dissolution|dis-|prefix:separation:dis|dissolutio dissoluo|n14429:dis-soluo
4358|flu|fluide|-idus|latin-pivot:fluidus|fluidus fluo|
689|aud|audition|-tio|latin-pivot:auditio|auditio audio|
4430|form|formel|-alis|latin-pivot:formalis|formalis forma|
8835|pend|compensation|con-|prefix:together:con|compensatio compenso|n9569:com-penso
1254|fac|perfection|per-|prefix:completion:per|perfectio perficio|n34910:per-ficio
3045|corp|corporel|-alis|latin-pivot:corporalis|corporalis corpus|
3779|dign|indignation|in-|prefix:negative:in|indignatio indignor|n22823:in-dignor
7964|nasc|natif|-ivus|latin-pivot:natiuus|natiuus nascor|
11717|tempor|temporel|-alis|latin-pivot:temporalis|temporalis tempus|
2685|civ|civique|-icus|latin-pivot:ciuicus|ciuicus ciuis|
4508|frag|fracture|-tura|latin-pivot:fractura|fractura frango|
2490|ced|accession|ad-|prefix:direction:ad|accessio accedo|n318:ac-cedo
1046|ven|inventeur|in-|prefix:direction:in|inuentor inuenio|n24717:in-uenio
2743|clam|exclamation|ex-|prefix:out:ex|exclamatio exclamo|n16694:ex-clamo
12011|tex|texture|-tura|latin-pivot:textura|textura texo|
12375|val|valide|-idus|latin-pivot:ualidus|ualidus ualeo|
769|mov|motion|-tio|latin-pivot:motio|motio moueo|
11782|ten|rétention|re-|prefix:back:re|retentio retineo|n41493:re-tineo
3289|curr|excursion|ex-|prefix:out:ex|excursio excurro|n16750:ex-curro
12706|voc|évocation|ex-|prefix:out:ex|euocatio euoco|n16506:e-uoco
11179|st|substantiel|sub-|prefix:under:sub|substantialis substantia substo|n46091:sub-sto
4973|grad|régression|re-|prefix:back:re|regressio regredior|n40916:re-gredior
10728|simil|similitude|-tudo|latin-pivot:similitudo|similitudo similis|
7652|mod|modulation|-ulus|latin-pivot:modulus|modulatio modulor modulus modus|
12173|trah|contraction|con-|prefix:together:con|contractio contraho|n10877:con-traho"""
LATER={
 "6149":("loc","localiser","local","-iser","localis","-alis","latin-pivot:localis"),
 "7954":("nasc","nationaliste","national","-iste","natio","-tio","latin-pivot:natio"),
 "7953":("nasc","nationalisme","national","-isme","natio","-tio","latin-pivot:natio"),
 "11303":("struct","structurel","structure","-el","structura","-ura","latin-pivot:structura"),
 "3158":("cred","crédibilité","crédible","-ité","credibilis","-bilis","latin-pivot:credibilis"),
 "7041":("ment","mentalement","mental","-ment","mentalis","-alis","latin-pivot:mentalis")
}
SOURCE={
 "localis":("localis","locus"),"natio":("natio","nascor"),
 "structura":("structura","struo"),"credibilis":("credibilis","credo"),"mentalis":("mentalis","mens")
}
def run(w,base,lewis):
    if (digest(base),digest(lewis))!=(BASE_LOCK,LS_PIN):raise ValueError("fixed scope drift")
    cues=load(w,"fr-tlfi-audited-exact-formation-cues.full","output_sha256")
    current={x["scope"].split(":")[-1]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    strict=read_classical(lewis); entries={e[1].decode():e[0] for e in E.finditer(lewis.read_bytes())}
    lookup={k:(r,chain) for r in cues for k,f in r["scope_loci"] for chain in [r["reviewed_clues"]]}
    out=[];notes=Counter()
    rows=[l.split("|") for l in CASES.splitlines()]
    for i,(f,wrd,paren,post,term,c,mid) in LATER.items():
        rows.append((i,f,wrd,c,mid," ".join(SOURCE[term]),""))
    for i,f,word,c,mid,route,earlier in rows:
        q=current[i]; k=q["scope"]; base_family="et11:family:"+f; e,proof=lookup[k]
        if (q["family"],q["word"],q["language"],q["authority"])!=(base_family,word,"fr","exact_confirmed_archive_scope") or q["role"] not in ("member","representative"):
            raise ValueError(("archive reading not confirmed",word))
        key=f"stage643:model:{f}:fr:{mid}"
        if q["documented_model"] not in (None,key):raise ValueError(("would overrule a known model",word))
        v=route.split(); evidence=[]
        if i in {"6149","7041"}:
            notes["exact_parent_established_in_separate_serial_lane"]+=1;continue
        if i in LATER:
            _,_,base_word,sfx,*_=LATER[i]
            pp=[r for r in proof if r["type"]=="explicit_native_base_and_suffix" and r["base"]==base_word and r["first_candidate_component"]==sfx and not r["local_alternative_hypothesis"]]
            # Check the documented independently earlier French base when
            # present; otherwise keep the proposed serial link held.
            p=[x for x in current.values() if x["language"]=="fr" and x["family"]==base_family and x["word"]==base_word and x["documented_model"]==key]
            if not p:notes["held_unproven_French_local_base"]+=1;continue
        else:
            pp=[r for r in proof if r["type"]=="historical_latin_clue" and latin(r["donor"])==v[0] and not r["local_alternative_hypothesis"]]
        if len(pp)!=1:raise ValueError(("unexpected TLFi ancestry locus",word))
        for a,b in zip(v,v[1:]):
            choices=[x for x in strict[a] if b in x["stated_parent_keys"]]
            if len(choices)!=1:raise ValueError(("incorrect old chain",word,a,b))
            evidence.append([choices[0]["entry"],choices[0]["byte_sha256"]])
        if earlier:
            eid,variant=earlier.split(":"); raw=entries[eid]
            h=re.split(rb"<sense\b",raw,maxsplit=1)[0]
            forms=[latin(unescape(s.decode())) for s in re.findall(rb'<orth\b[^>]*>([^<]+)</orth>',h)]
            if variant not in forms or latin(unescape(H.search(raw)[1].decode())).replace("-","")!=v[-1]:
                raise ValueError(("wrong exact antecedent of same prefix",word,forms))
            evidence.append([eid,sha256(raw).hexdigest()])
        out.append(dict(archive_id=k,family=q["family"],language="fr",word=word,lexeme=q["lexeme"],sense=q["sense"],
           first_component=c,stable_model=key,reference=[e["exact_article"],LS_URL],historical_prefix_requested=bool(earlier),
           exact_archive_POS=e["declared_pos"],supporting_earliest_chain=route,first_formation_original_loci=evidence,
           decision_reason=f"Exact TLFi historical clue and independent ancestor {route}; the earliest identified component is {c}.",
           normative_membership_changed=False,model_pool_closed=False,production_changed=False))
    z=dict(exact_recognized_French_current_scopes=len(out),working_first_models=len({a["stable_model"] for a in out}),
           hold_diagnostics=dict(notes),output_sha256=dump(w/"french-tlfi-full-classical-formation-paths.jsonl.gz",out),production_changed=False)
    (w/"french-tlfi-full-classical-formation-paths-receipt.json").write_text(json.dumps(z,sort_keys=True,indent=2)+"\n")
    print(z,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","lewis"):p.add_argument("--"+n,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.lewis)
