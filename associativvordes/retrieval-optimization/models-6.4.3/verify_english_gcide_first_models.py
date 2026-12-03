"""Validate manually selected English historical chains on exact archived readings."""
from argparse import ArgumentParser
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_URL,LS_PIN,latin,read_classical
from audit_english_gcide_historical_cues import URL

# These documented selections are explicit: no general rule based on spelling.
# ID | frozen family | word | archived POS | first element | stable family model |
# exact sequence of explicit ancient parents | exact earlier prefix article if any.
CASES = """6124|loc|local|ADJ|-alis|latin-pivot:localis|localis locus|
9699|quis|question|N|-tio|latin-pivot:quaestio|quaestio quaero|
1537|ag|action|N|-tio|latin-pivot:actio|actio ago|
9132|pon|position|N|-tio|latin-pivot:positio|positio pono|
11139|st|station|N|-tio|latin-pivot:statio|statio sto|
7904|nasc|natural|ADJ|-tura|latin-pivot:natura|naturalis natura nascor|
11851|tend|attention|N|ad-|prefix:direction:ad|attentio attendo|n4329:adt-
12234|tribu|contribution|N|con-|prefix:together:con|contributio contribuo|n10901:con-tribuo
1539|ag|active|ADJ|-iv|latin-pivot:activus|activus ago|
11275|struct|construction|N|con-|prefix:together:con|constructio construo|n10654:con-struo
7023|ment|mental|ADJ|-alis|latin-pivot:mentalis|mentalis mens|
9141|pon|opposition|N|ob-|prefix:against:ob|oppositio oppono|n32806:obp-
7902|nasc|nation|N|-tio|latin-pivot:natio|natio nascor|
10529|sequ|consequence|N|con-|prefix:continuous_following:con|consequentia consequor|n10479:con-sequor
12236|tribu|distribution|N|dis-|prefix:separation:dis|distributio distribuo|n14486:dis-tribuo
3406|da|tradition|N|trans-|prefix:across:trans|traditio trado|n48671:transdo
11849|tend|intention|N|in-|prefix:direction:in|intentio intendo|n24136:in-tendo
11846|tend|extension|N|ex-|prefix:outward:ex|extensio extendo|n17323:ex-tendo
11847|tend|extensive|ADJ|ex-|prefix:outward:ex|extensivus extendo|n17323:ex-tendo
736|mov|motion|N|-tio|latin-pivot:motio|motio moueo|
1717|alter|alternate|ADJ|-n(us)|latin-pivot:alternus|alternus alter|
1718|alter|alternation|N|-n(us)|latin-pivot:alternus|alternatio alterno alternus alter|
4213|fin|finality|N|-alis|latin-pivot:finalis|finalitas finalis finis|
7626|mod|modulate|V|-ulus|latin-pivot:modulus|modulus modus|
7623|mod|modulation|N|-ulus|latin-pivot:modulus|modulatio modulor modulus modus|
904|mor|mortality|N|-alis|latin-pivot:mortalis|mortalitas mortalis mors|
8581|pat|passion|N|-sio|latin-pivot:passio|passio patior|
9559|pugn|pugnacious|ADJ|-ax|latin-pivot:pugnax|pugnax pugno|
10890|son|sonority|N|-or|latin-pivot:sonor|sonoritas sonorus sonor sono|
10889|son|sonorous|ADJ|-or|latin-pivot:sonor|sonorus sonor sono|
12665|voc|vocal|ADJ|-alis|latin-pivot:uocalis|uocalis uox|
3337|cur|security|N|se-|prefix:apart:se|securitas securus|n43283:se-curus
6940|memor|memory|N|-ia|latin-pivot:memoria|memoria memor|
10824|solu|resolution|N|re-|prefix:back:re|resolutio resoluo|n41359:re-soluo
12141|trah|attract|V|ad-|prefix:direction:ad|attractus attraho|n4383:at-traho
12142|trah|attraction|N|ad-|prefix:direction:ad|attractio attraho|n4383:at-traho
2461|ced|accessible|ADJ|ad-|prefix:direction:ad|accessibilis accedo|n318:ac-cedo
2462|ced|accession|N|ad-|prefix:direction:ad|accessio accedo|n318:ac-cedo
997|ven|convention|N|con-|prefix:together:con|conuentio conuenio|n10977:con-uenio
3082|cre|creature|N|-tura|latin-pivot:creatura|creatura creo|
1556|ag|transaction|N|trans-|prefix:across:trans|transactio transigo|n48811:trans-igo
1001|ven|intervention|N|inter-|prefix:between:inter|interuentio interuenio|n24507:inter-uenio
11842|tend|tension|N|-sio|latin-pivot:tensio|tensio tendo|
8812|pend|compensation|N|con-|prefix:together:con|compensatio compenso|n9569:com-penso
9702|quis|acquisition|N|ad-|prefix:addition:ad|acquisitio acquiro|n554:ac-quiro
11143|st|substance|N|sub-|prefix:under:sub|substantia substo|n46091:sub-sto
488|scrib|subscription|N|sub-|prefix:under:sub|subscriptio subscribo|n46026:sub-scribo
12302|vac|vacation|N|-atio|latin-pivot:uacatio|uacatio uaco|
9135|pon|composition|N|con-|prefix:together:con|compositio compono|n9647:com-pono
10536|sequ|prosecution|N|pro-|prefix:forward:pro|prosecutio prosequor|n39038:pro-sequor
4412|form|transformation|N|trans-|prefix:across:trans|transformatio transformo|n48788:trans-formo
9143|pon|proposition|N|pro-|prefix:forward:pro|propositio propono|n38930:pro-pono
479|scrib|scripture|N|-tura|latin-pivot:scriptura|scriptura scribo|
491|scrib|prescription|N|prae-|prefix:before:prae|praescriptio praescribo|n37924:prae-scribo
8586|pat|patience|N|-entia|latin-pivot:patientia|patientia patior|
11755|ten|retention|N|re-|prefix:back:re|retentio retineo|n41493:re-tineo
3032|corp|incorporation|N|in-|prefix:direction:in|incorporatio incorporo|n22571:in-corporo
9237|port|transportation|N|trans-|prefix:across:trans|transportatio transporto|n48870:trans-porto
3662|dic|contradiction|N|contra-|prefix:against:contra|contradictio contradico|n10870:contra-dico
5582|jac|rejection|N|re-|prefix:back:re|reiectio reicio|n40929:re-icio
9946|reg|correction|N|con-|prefix:intensive:con|correctio corrigo|n11292:cor-rigo
11989|tex|texture|N|-tura|latin-pivot:textura|textura texo|
4947|grad|aggression|N|ad-|prefix:direction:ad|aggressio aggredior|n1556:ag-gredior
1003|ven|inventory|N|in-|prefix:direction:in|inuentarium inuenio|n24717:in-uenio
3026|corp|corporal|ADJ|-alis|latin-pivot:corporalis|corporalis corpus|
4488|frag|fracture|N|-tura|latin-pivot:fractura|fractura frango|
12604|viv|vivid|ADJ|-idus|latin-pivot:uiuidus|uiuidus uiuo|
12352|val|prevalence|N|prae-|prefix:before:prae|praeualentia praeualeo|n38150:prae-ualeo
7458|mir|admiration|N|ad-|prefix:direction:ad|admiratio admiror|n889:ad-miror
11757|ten|detention|N|de-|prefix:away:de|detentio detineo|n13533:de-tineo
264|ped|pedal|ADJ|-alis|latin-pivot:pedalis|pedalis pes|
9151|pon|disposition|N|dis-|prefix:apart:dis|dispositio dispono|n14341:dis-pono
469|scrib|inscription|N|in-|prefix:direction:in|inscriptio inscribo|n23748:in-scribo
12146|trah|contraction|N|con-|prefix:together:con|contractio contraho|n10877:con-traho
10822|solu|dissolution|N|dis-|prefix:separation:dis|dissolutio dissoluo|n14429:dis-soluo
12150|trah|distraction|N|dis-|prefix:apart:dis|distractio distraho|n14485:dis-traho
4948|grad|regression|N|re-|prefix:back:re|regressio regredior|n40916:re-gredior
11430|tag|tangible|ADJ|-bilis|latin-pivot:tangibilis|tangibilis tango|
12301|vac|evacuation|N|ex-|prefix:out:ex|euacuatio euacuo|n16424:e-uacuo
4411|form|reformation|N|re-|prefix:back:re|reformatio reformo|n40829:re-formo
7459|mir|admirable|ADJ|ad-|prefix:direction:ad|admirabilis admiror|n889:ad-miror"""

def load(w,label,receipt_key):
    raw=gzip.decompress((w/(label+".jsonl.gz")).read_bytes())
    if sha256(raw).hexdigest()!=json.loads((w/(label+"-receipt.json")).read_text())[receipt_key]:
        raise ValueError(("unaligned source",label))
    return list(map(json.loads,raw.splitlines()))

def run(w,base,member,lewis,supplement=False):
    if (digest(base),digest(member),digest(lewis))!=(BASE_LOCK,MEMBER_LOCK,LS_PIN): raise ValueError("edition changed")
    a={x["word"]:x for x in load(w,"english-gcide-exact-historical-cues","output_sha256")}
    s={x["scope"]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    proper={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    historical=read_classical(lewis)
    out=[]
    with sql(member) as d:
      plan=(w/"gcide-frozen-supplementary-paths.tsv").read_text() if supplement else CASES
      for case in plan.splitlines():
        k,f,word,pos,component,model,ancestry,early=case.split("|")
        i="et11:membership:"+k; family="et11:family:"+f; q=s[i]
        field=d.execute("SELECT pos, archive_status FROM archive_evidence WHERE id=?",(k,)).fetchone()
        allowed={"N":{"n","noun"},"ADJ":{"adj","adjective","a"},"V":{"v","verb"}}
        if not field or field[1]!="confirmed" or field[0].lower() not in allowed[pos]:
            raise ValueError(("wrong archived word class",word,field))
        key=f"stage643:model:{f}:en:{model}"
        earlier={"attention":"stage643:model:tend:en:prefix:direction_toward:ad",
                 "intention":"stage643:model:tend:en:prefix:direction_into:in"}
        if (q["word"],q["language"],q["family"],q["authority"])!=(word,"en",family,"exact_confirmed_archive_scope") or q["documented_model"] not in (None,key,earlier.get(word)):
            raise ValueError(("scope mismatch",word))
        if [i,family] not in a[word]["exact_archive_scopes"]:raise ValueError("another reading")
        terms=[latin(x) for x in ancestry.split()]
        records=[]
        for e in a[word]["historical_entries"]:
            if e["notes_have_comparatives_or_uncertainty"] or e["printed_POS"]!={"N":"n.","ADJ":"a.","V":"v. t."}[pos]:continue
            es={latin(c["term"]):c for c in e["formative_cue_terms"]}
            if terms[0] not in es:continue
            links=[]
            for x,y in zip(terms,terms[1:]):
                dct=historical.get(x,[])
                if x in es and y in es[x]["strict_classical_parents"]:
                    links.append(es[x]["classical_locus"])
                elif len(dct)==1 and dct[0]["stated_parent_keys"]==(y,):
                    links.append([dct[0]["entry"],dct[0]["byte_sha256"]])
                else:break
            if len(links)!=len(terms)-1:continue
            if word=="extensive" and "extensus" not in es[latin("extensivus")]["strict_classical_parents"]:continue
            records.append((e,links))
        if len(records)!=1:raise ValueError(("ambiguous retained donor",word,len(records)))
        e,links=records[0]; prefix_locus=None
        if early:
            loc,form=early.split(":"); entry=proper[loc]
            early_segment=re.split(rb"<sense\b",entry,maxsplit=1)[0]
            printed=[latin(unescape(x.decode())) for x in re.findall(rb'<orth\b[^>]*>([^<]+)</orth>',early_segment)]
            if form not in printed or (latin(unescape(H.search(entry)[1].decode())).replace("-","")!=terms[-1]):
                raise ValueError(("not exact earliest prefix anchor",word,printed))
            prefix_locus=[loc,sha256(entry).hexdigest()]
        out.append(dict(archive_id=i,family=family,language="en",word=word,pos=pos,lexeme=q["lexeme"],sense=q["sense"],
            first_component=component,stable_model=key,reference=[URL,LS_URL],
            exact_frozen_reading=q["gloss"],gcide_entry=[e["member"],e["byte_offset"],e["archive_entry_sha256"]],
            historical_cues=links,historical_prefix_locus=prefix_locus,
            decision_reason=f"Exact dictionary ancestry: {ancestry}. The earliest substantive formation is {component}; later suffixes and transfer do not define it.",
            normative_membership_changed=False,sense_frequency_assigned=False,model_pool_closed=False,production_changed=False))
    fname="english-gcide-supplementary-first-models" if supplement else "english-gcide-attested-first-models"
    report=dict(exact_scopes=len(out),distinct_models=len({x["stable_model"] for x in out}),
        output_sha256=dump(w/(fname+".jsonl.gz"),out),production_changed=False)
    (w/(fname+"-receipt.json")).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","lewis"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--supplement",action="store_true")
    a=p.parse_args();run(a.work,a.base,a.member,a.lewis,a.supplement)
