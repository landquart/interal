"""Reproduce the exact recipient scopes from publisher-reviewed English route candidates."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="3f711b2b306e15bb7f70239ea5852f677307f133"
BLOCKERS="92dc3855cdc1ceb52fbef01bd8fe484e5d18330c5760b6112729b21d54110371"
MED_PIN="dd3adf622ec4da64cf5fcfd282e971c13ddb1a982c11a48a38527363ba466d74"
NATIVE={"en":"4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"}
LATIN={
 "n41536":("rē^trō-grădĭor",b"to go back"),
 "n41539":("rē^trōgrădus",b"retrogradior"),
 "n27707":("mălĕfăcĭo",b"<etym>male-facio</etym>"),
 "n27709":("mălĕfactor",b"an evildoer, malefactor"),
 "n40929":("rē-ĭcĭo",b"<etym>jacio</etym>"),
 "n16998":("ex-pĕdĭo",b"<etym>pes</etym>"),
 "n17002":("expĕdītus",b"from expedio."),
 "n17991":("ferrum",b">iron."),
}
CASES={
 "4942":("grad","retrograde","adj",24007,0,"Directed or moving backwards in relation to the normal or previous direction of travel; retreating.","6fd7be49dce969e260695e7a23a6462cbafb6c48b8babb3d4fd6db686d308a44",
  ("enm","retrograd","MED37258"),("n41536","n41539"),"prefix:back:retro","retro-","https://www.merriam-webster.com/dictionary/retrograde",
  "The exact direction adjective continues Middle English retrograd and Latin retrogradus. The earlier retrogradi already combines retro- with gradi, so the first derivation is the backwards prefix, not later adjectival conversion."),
 "1132":("fac","malefactor","noun",38326,0,"A criminal or felon.","78333a0ac56cc3f79410f3b969c3f0b1f5bd3970059c6d93d35151aeefa8eeef",
  ("enm","malefactour","MED26637"),("n27707","n27709"),"latin-pivot:malefacio","male-:lexical_compound","https://www.merriam-webster.com/dictionary/malefactor",
  "The attested evildoer noun runs from the English head through Middle English malefactour and Latin malefactor to malefacere, made with adverb male and facere. The compound precedes the agent noun."),
 "5581":("jac","reject","verb",51261,0,"To refuse to accept; to forswear.","26c81a95736df2603b0d1acbcc47bca1a520cba49f7430d2110680edd7e51d70",
  ("enm","rejecten","MED36584"),("n40929",),"prefix:back:re","re-","https://www.merriam-webster.com/dictionary/reject",
  "The archived refusal verb continues the Latin reiectus participle via Middle English rejecten. Latin reicere uses re- with jacere, first forming the throwing-back branch; the participle is not a new first model."),
 "259":("ped","expedite","verb",83348,0,"To accelerate the progress of.","c963dba3800cdf4a3ac73abdb03dd8e07361fd5529c1314f17b515a4955eb8ea",
  ("la","expedītus",None),("n16998","n17002"),"prefix:out:ex","ex-","https://www.merriam-webster.com/dictionary/expedite",
  "The exact speed-up phrase and Latin source are both attested by Merriam-Webster. Lewis–Short explicitly associates ex-pedio with pes, literally freeing feet, preceding the participle expeditus and the English recipient."),
 "4111":("ferr","ferrite","noun",84724,0,"The interstitial solid solution of carbon in body-centered cubic iron.","fc12e44613f7584e8079be692e3062bd1db18c9fc5fb3a3a762bcb7da7227ae1",
  ("la","ferrum",None),("n17991",),"technical-suffix:mineral:-ite","-ite","https://www.oxfordlearnersdictionaries.com/definition/english/ferrite",
  "Oxford expressly distinguishes the iron-in-low-carbon-steel noun and ferrum plus -ite. The formation belongs to technical mineral/material nomenclature. The specialized solid-solution reading is independently attested by the Grand dictionnaire terminologique."),
}


def run(base,blockers,routes,med,source,en,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:
        raise ValueError("archive or Latin source changed")
    blocked=set()
    for filename in EXCLUSIONS:
        with gzip.open(routes.with_name(filename),"rt",encoding="utf-8") as fh:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,fh))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={}
    for r in read_gz(blockers,BLOCKERS):
        pending=r["scopes_awaiting_current_formative_proof"]
        if r["first_actual_blocker"]=="earliest_model_documentation_needed" and len(pending)==1 and pending[0] in targets:
            pools[pending[0]]=r["old_model"]
    rts={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in targets}
    mids={r["scope"]:r for r in read_gz(med,MED_PIN) if r["scope"] in targets}
    if digest(en)!=NATIVE["en"]:
        raise ValueError("recipient edition changed")
    need={q[3] for q in CASES.values()}
    found={}
    with gzip.open(en,"rb") as f:
        for i,b in enumerate(f,1):
            if i in need:found[i]=b
            if len(found)==len(need):break
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,(head,needle) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or needle not in b:
            raise ValueError("Latin documentary anchor changed: "+node)
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for ident,q in sorted(CASES.items()):
            fa,word,pos,line,slot,gloss,d,donor,ancestors,suffix,component,url,why=q
            i=f"et11:membership:{ident}";f=f"et11:family:{fa}";g=rts[i]
            expected_lane="not_latin_source" if donor[0]=="enm" else "unique_documentary_head"
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"],g["route"])!=(expected_lane,"en",f,pools[i],list(donor[:2]))
                or ("en",word.casefold()) in blocked):
                raise ValueError("not a pending exact non-excluded English route")
            entry=None
            if donor[0]=="enm":
                md=mids[i];entry,=md["entries"]
                if (md["old_model"],md["lookup_status"],md["donor"],entry["entry"],entry["flags"],entry["pos"])!=(pools[i],"unique_clean_head_locator",donor[1],donor[2],[],[{"adj":"adjective","noun":"noun","verb":"verb"}[pos]]):
                    raise ValueError("MED locator changed")
            row=found[line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,"en",pos) or gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):
                raise ValueError("recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,"en",word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:
                raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language="en",word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{fa}:en:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,additional_publisher="https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/17028922/ferrite" if ident=="4111" else None,
                route=g["route"],MED_locator=entry,Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=[dict(node=n,head=LATIN[n][0],hash=sha256(latin[n]).hexdigest()) for n in ancestors],
                native_edition_sha256=NATIVE["en"],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,med_locator_sha256=MED_PIN,
        bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False,
        withheld={"2727":"Claimant is confirmed a member, but the English productive -ant analysis vs direct Anglo-Norman substantivization needs an independent English historical source. Do not bind a first model yet."})
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","med","source","en","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
