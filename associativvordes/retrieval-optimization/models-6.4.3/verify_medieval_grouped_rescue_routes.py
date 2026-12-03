"""Resolve prioritized medieval donor cohorts with independent exact recipient checks."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from lxml import etree as E
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load
from audit_remaining_earliest_source_paths import locked
from audit_ducange_exact_absent_classical_donors import ATTRIBUTION,EDITION,SRC,TEI,ID,LICENSE
from reopen_classical_model_chains import LS_PIN,LS_URL,E as OLD,H

# Verbatim cue strings are small markers used to validate public source
# editions locally. The proof artifacts include only bibliographic locators,
# digests, and our own proposed model; no retrieved source articles.
COHORTS={
 "RETRACTIO":("trah","n41518","re-","prefix:back:re",{"12192":"retracción","12209":"ritrazione"},
           {"12192":"https://dle.rae.es/retracci%C3%B3n","12209":"https://www.treccani.it/vocabolario/ritrazione/"}),
 "COORDINARE":("ordin","n32944","con-","prefix:together:con",{"8516":"coordinar","8527":"coordinare"},
           {"8516":"https://dle.rae.es/coordinar","8527":"https://www.treccani.it/vocabolario/coordinare/"}),
 "EXCESSIVUS":("ced","n16644","ex-","prefix:out:ex",{"2464":"excessive","2528":"eccessivo"},
           {"2464":"https://www.merriam-webster.com/dictionary/excessive","2528":"https://www.treccani.it/vocabolario/eccessivo/"}),
 "AUDIBILIS1":("aud","n4453","-bilis","latin-pivot:audibilis",{"655":"audible"},
           {"655":"https://www.merriam-webster.com/dictionary/audible"}),
 "IURISTA":("jur","n25395","-ista","latin-pivot:iurista",{"5804":"юрист"},
           {"5804":"https://lexicography.online/etymology/vasmer/%D1%8E/%D1%8E%D1%80%D0%B8%D1%81%D1%82"}),
 "EXPENDITUS":("pend","n17005","ex-","prefix:out:ex",{"8819":"expenditure"},
           {"8819":"https://www.merriam-webster.com/dictionary/expenditure"}),
 "RETENTIVUS":("ten","n41493","re-","prefix:back:re",{"11764":"retentive"},
           {"11764":"https://www.merriam-webster.com/dictionary/retentive"}),
 "REVIVERE":("viv","n41607","re-","prefix:again:re",{"12609":"revive"},
           {"12609":"https://www.merriam-webster.com/dictionary/revive"}),
 "DISPENSARE":("pend","n14312","dis-","prefix:apart:dis",{"8856":"dispensar"},
           {"8856":"https://dle.rae.es/dispensar"}),
 "RENEGATUS":("neg","n30681","re-","prefix:back:re",{"8066":"renegade"},
           {"8066":"https://www.merriam-webster.com/dictionary/renegade"}),
 "TRACTIO":("trah","n48709","-tio","latin-pivot:tractio",{"12138":"traction"},
           {"12138":"https://www.merriam-webster.com/dictionary/traction"}),
 "MIRABILIA1":("mir","n29213","-bilis","latin-pivot:mirabilis",{"7460":"marvel","7481":"maravilla"},
           {"7460":"https://www.cnrtl.fr/etymologie/merveille","7481":"https://dle.rae.es/maravilla"}),
 "ELABORARE":("labor","n15374","ex-","prefix:out:ex",{"5833":"élaborer"},
           {"5833":"https://www.cnrtl.fr/etymologie/%C3%A9laborer"}),
}
MARKS={"RETRACTIO":"Abrogatio","COORDINARE":"Simul ordinare","EXCESSIVUS":"Immodicus","AUDIBILIS1":"audiri potest",
       "IURISTA":"Juri Civili","EXPENDITUS":"Expensus","RETENTIVUS":"Retentivæ","REVIVERE":"Iterum vivere","DISPENSARE":"expendere",
       "RENEGATUS":"religionem suam ejuravit","TRACTIO":"Tractus","MIRABILIA1":"Magna Mirabilia sunt","ELABORARE":"Vide Labor"}
HELD={
 "AFFECTARE1":"Medieval attestation in desirability rather than the exact archived pretence sense.",
 "ALTERATIO":"Medieval disputation/conflict sense not direct proof for the broad change reading.",
 "QUAESTA":"The named attestation is a tribute or compulsory tax; do not infer the provenance of the English mission verb.",
 "CURATIVUS":"Italian publisher gives local curare formation; do not merge it into the late-Latin name from a glossary without reciprocally checking the historical donor.",
}
def run(w,directory,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("classical edition pin differs")
    allowed={t[1] for t in COHORTS.values()}
    classical={}
    for m in OLD.finditer(lewis.read_bytes()):
        i=m[1].decode()
        if i in allowed:classical[i]=[i,H.search(m[0])[1].decode(),sha256(m[0]).hexdigest()]
    receipt=json.loads((w/"stage643-ducange-exact-alternative-medieval-coverage-receipt.json").read_text())
    current={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    modern=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    locs={a["scoped_archive"]:a for a in load(w,"stage643-ducange-exact-alternative-medieval-coverage","local_private_named_source_locators_sha256")}
    parsed={};out=[]
    for entry,(f,anc,first,model,scopes,sources) in COHORTS.items():
        for n,word in scopes.items():
            i="et11:membership:"+n;o=current[i];q=modern[i];record=locs[i]
            k=f"stage643:model:{f}:{o['language']}:{model}"
            if o["word"]!=word or o["family"]!="et11:family:"+f or o["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or o["documented_model"] not in (None,k) or o.get("owner_derivative_rank_exclusion"):
                raise ValueError(("binding would cross an exact archival or owner scope",i))
            if (q["word"],q["lexeme"],q["sense"])!=(word,o["lexeme"],o["sense"]) or q["native_locus"]!=record["scoped_current_native_source"]:
                raise ValueError(("archived source no longer binds to correct current exact reading",i))
            classic_ids=record["entrant_article_candidates"];a,=[v for v in classic_ids if v["entry_id"]==entry]
            e=a["original_letter_source"]
            if e not in parsed:
                p=directory/e
                if digest(p)!=receipt["medieval_source_files"][e]["publisher_file_sha256"]:raise ValueError("pinned medieval XML file no longer identical")
                docs={}
                for _,z in E.iterparse(str(p),events=("end",),tag=TEI+"entry",resolve_entities=False,no_network=True):
                    key=z.get(ID)
                    if key in COHORTS:
                        raw=E.tostring(z,encoding="UTF-8",with_tail=False)
                        docs[key]=[sha256(raw).hexdigest()," ".join("".join(z.itertext()).split())]
                    z.clear()
                    while z.getprevious() is not None:del z.getparent()[0]
                parsed[e]=docs
            source_sha,text=parsed[e][entry]
            if source_sha!=a["entry_tei_encoding_sha256"] or MARKS[entry] not in text:
                raise ValueError(("medieval publisher's exact item or local marker differs",entry))
            # Exact links for current dictionaries recorded separately from
            # the medieval article that corroborates the historical node.
            why="Publisher attests the same older lexical node; the independently checked current sense and classical parent establish its first substantive model."
            if entry=="EXCESSIVUS" and n=="2528":
                why="Treccani attests independent local eccessivo from eccesso and the noun from Latin excessus. The medieval parallel differs in immediate donor role, but both paths keep earlier excedere."
            if entry=="TRACTIO":
                why="The modern editor documents the exact medical pull sense and its named Medieval Latin antecedent; the older bare pull does not establish any old technical IPM."
            if entry=="MIRABILIA1":
                why="The independently documented nonbotanical wonder reading goes back to lexicalized neuter mirabilia of mirabilis; the inflection is not a second first root model."
            if entry=="RETRACTIO":
                why="The historical term exists; modern RAE/Treccani confirm the exact withdrawal or shrinking branch and identify retrahere as the formative anchor, without assigning the older legal definition to modern frequency."
            ref=[[ATTRIBUTION,EDITION,entry,SRC+e,source_sha,LICENSE],sources[n],[LS_URL,*classical[anc]],["pinned_exact_current_scope",q["native_locus"]]]
            out.append(dict(archive_id=i,word=word,family=o["family"],language=o["language"],lexeme=o["lexeme"],sense=o["sense"],
                exact_archive_POS=q["archived_pos"],first_component=first,stable_model=k,reference=ref,decision_reason=why,
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    name="medieval-independent-grouped-branch-recoveries"
    x=dict(verified_recipient_scope_count=len(out),reviewed_independent_medieval_source_cohorts=len(COHORTS),
           by_language=dict(Counter(x["language"] for x in out)),source_edition_not_redistributed=True,source_credit=EDITION,
           deliberate_source_role_holds=HELD,production_changed=False,output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
    print(x)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","directory","lewis"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work,a.directory,a.lewis)
