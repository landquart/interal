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
12665|voc|vocal|ADJ|-alis|latin-pivot:uocalis|uocalis uox|"""

def load(w,label,receipt_key):
    raw=gzip.decompress((w/(label+".jsonl.gz")).read_bytes())
    if sha256(raw).hexdigest()!=json.loads((w/(label+"-receipt.json")).read_text())[receipt_key]:
        raise ValueError(("unaligned source",label))
    return list(map(json.loads,raw.splitlines()))

def run(w,base,member,lewis):
    if (digest(base),digest(member),digest(lewis))!=(BASE_LOCK,MEMBER_LOCK,LS_PIN): raise ValueError("edition changed")
    a={x["word"]:x for x in load(w,"english-gcide-exact-historical-cues","output_sha256")}
    s={x["scope"]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    proper={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    historical=read_classical(lewis)
    out=[]
    with sql(member) as d:
      for case in CASES.splitlines():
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
    report=dict(exact_scopes=len(out),distinct_models=len({x["stable_model"] for x in out}),
        output_sha256=dump(w/"english-gcide-attested-first-models.jsonl.gz",out),production_changed=False)
    (w/"english-gcide-attested-first-models-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.lewis)
