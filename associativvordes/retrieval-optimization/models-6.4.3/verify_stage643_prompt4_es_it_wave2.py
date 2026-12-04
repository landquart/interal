"""Reproduce the exact recipient scopes from publisher-reviewed Spanish and Italian archive scopes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="18be5ec8b6e82ef3373a5e3e05b86b6c4bb0a2ba"
BLOCKERS="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
NATIVE={"it":"edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"}
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
CASES = {'10093': ['prefix:between:inter',
           'inter-',
           'n24446,n24447',
           'https://dle.rae.es/interrupci%C3%B3n',
           '-',
           'RAE attests the action of interrupting and Latin interruptio. Lewis–Short explicitly derives it '
           'from inter-rumpo, the already bound interrumpir prefix model.'],
 '10098': ['prefix:direction:in',
           'in-',
           'n25020,n25022',
           'https://dle.rae.es/irrupci%C3%B3n',
           '-',
           'RAE attests the break-in noun from Latin irruptio. Lewis–Short gives irrumpo and its inr- '
           'variant from in-rumpo; the prefix precedes the action noun.'],
 '10437': ['prefix:direction:in',
           'in-',
           'n23761,n23770',
           'https://dle.rae.es/insecto',
           '-',
           'RAE attests the arthropod noun and Latin insectum; the Latin insectum entry explicitly refers '
           'to the earlier cut-into verb in-seco. The Greek calque is not a different first formation on '
           'the Latin root.'],
 '12538': ['prefix:back:re',
           're-',
           'n41583',
           'https://www.treccani.it/vocabolario/reversibile/',
           '-',
           'Treccani identifies reversus, the participial form of reverti; the earlier re-vertor supplies '
           'the first backward derivation, not Italian -ibile.'],
 '12724': ['prefix:back:re',
           're-',
           'n41613',
           'https://dle.rae.es/revocar',
           '-',
           'RAE gives the exact cancel-or-revoke verb from Latin re-vocare; the backward lexical prefix '
           'precedes adoption into Spanish.'],
 '1365': ['latin-pivot:gratifico',
          'grati-:lexical_compound',
          'n19903',
          'https://www.treccani.it/vocabolario/gratificare/',
          '-',
          'The reward verb belongs to the gratus plus facere compound; later sense development does not '
          'produce a different first derivation. The same Italian fac model already exists.'],
 '3717': ['prefix:against:contra',
          'contra-',
          'n10870,n10873',
          'https://dle.rae.es/contradictorio',
          '-',
          'RAE attests the contradictory adjective from Late Latin contradictorius. Latin contra-dico '
          'precedes the nominal then adjectival formation, the same Spanish historical prefix model as '
          'existing contradict material.'],
 '4392': ['prefix:back:re',
          're-',
          'n40818',
          'https://www.treccani.it/vocabolario/reflusso/',
          '-',
          'Treccani gives reflusso from the recoil-flow branch of Latin refluere and illustrates the '
          'direction of flow. The pre-existing Latin verb supplies re- before the Italian nominal stage.'],
 '7738': ['prefix:before:prae',
          'prae-',
          'n37762',
          'https://www.treccani.it/vocabolario/premonitorio/',
          'https://www.treccani.it/vocabolario/premonire/',
          'Treccani binds the warning adjective through Late Latin praemonitorius to praemonere, prae plus '
          'monere; the warning-before verb predates adjectivization.'],
 '8086': ['prefix:intensive:de',
          'de-',
          'n13086',
          'https://dle.rae.es/denegar',
          '-',
          'RAE records refusal of a request and Latin denegare. The prefixed Latin denial verb is attested '
          'before borrowing, matching the established intensive de- branch in the Italian family.'],
 '9304': ['prefix:under:sub',
          'sub-',
          'n46983',
          'https://www.treccani.it/vocabolario/sopportare/',
          '-',
          'Treccani attests physical load-bearing and explicitly Latin sub plus portare, with assimilated '
          'sup-. The figurative endurance uses of the same verb are not newly bound.'],
 '9577': ['prefix:against:in',
          'in-',
          'n22082',
          'https://dle.rae.es/impugnar',
          '-',
          'RAE gives the opposing or contesting verb from Latin impugnare, attested in Lewis–Short as '
          'in-pugno. The opposing value and assimilated im- follow the same historical model as English '
          'impugn, not the re- branch.']}
LATIN = {'n10870': 'contrā-dīco',
 'n10873': 'contrādictōrĭus',
 'n13086': 'dē-nĕgo',
 'n19903': 'grātĭfĭcor',
 'n22082': 'impugno',
 'n23761': 'in-sĕco',
 'n23770': 'insectum',
 'n24446': 'inter-rumpo',
 'n24447': 'interruptĭo',
 'n25020': 'irrumpo',
 'n25022': 'irruptĭo',
 'n37762': 'prae-mŏnĕo',
 'n40818': 'rĕ-flŭo',
 'n41583': 'rĕ-verto',
 'n41613': 'rĕ-vŏco',
 'n46983': 'sup-porto'}

def run(base,blockers,triage,source,it,es,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:
        raise ValueError("archive or Latin source changed")
    work=Path(__file__).parent
    blocked=set()
    for file in EXCLUSIONS:
        with gzip.open(work/file,"rt",encoding="utf-8") as incoming:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,incoming))
    prefix="et11:membership:"
    targets={prefix+k for k in CASES}
    pools={}
    for b in read_gz(blockers,BLOCKERS):
        pending=b["scopes_awaiting_current_formative_proof"]
        if b["first_actual_blocker"]=="earliest_model_documentation_needed" and len(pending)==1 and pending[0] in targets:
            pools[pending[0]]=b
    if set(pools)!=targets:
        raise ValueError("requested scopes are not current sole formation blockers")
    loc={}
    for t in read_gz(triage,TRIAGE):
        if t["language"] not in NATIVE or t["contains_uninspected_non_development_scope"]:continue
        for r in t["pending_development_readings"]:
            i=r["scope"]
            if i not in targets:continue
            if (i in loc or t["archival_group"]!=pools[i]["old_model"] or t["family"]!=pools[i]["family"]
                or (t["language"],r["word"].casefold()) in blocked):
                raise ValueError("triage record not uniquely matched to current non-excluded family")
            pin,line,raw,slot=r["exact_literal_slots"][0]
            if len(r["exact_literal_slots"])!=1 or pin!=NATIVE[t["language"]]:
                raise ValueError("non-unique lexical locus or dictionary edition drift")
            loc[i]=(t,r,pin,line,raw,slot)
    if set(loc)!=targets:
        raise ValueError("exact lexical locators missing")
    by_l={}
    for l,path in (("it",it),("es",es)):
        if digest(path)!=NATIVE[l]:raise ValueError("recipient edition changed")
        lines={v[3] for v in loc.values() if v[0]["language"]==l}
        with gzip.open(path,"rb") as s:
            found={}
            for i,b in enumerate(s,1):
                if i in lines:found[i]=b
                if len(found)==len(lines):break
        by_l[l]=found
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,head in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head:
            raise ValueError("Latin documentary anchor changed: "+node)
    if not (b"<etym>contradictio</etym>" in latin["n10873"] and b"1. inseco" in latin["n23770"]
            and b"<etym>interrumpo</etym>" in latin["n24447"] and b"<etym>irrumpo</etym>" in latin["n25022"]
            and b"<etym>in-pugno</etym>" in latin["n22082"]):
        raise ValueError("Latin linkage evidence changed")
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for id,case in sorted(CASES.items()):
            suffix,component,nodes,url,other,why=case
            i=prefix+id;t,r,pin,line,d,slot=loc[i]
            la=t["language"];f=t["family"];word=r["word"];pos=r["archival_POS"]
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,la,word) or a[5]=="base" or a[6:8]!=(t["archival_group"],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8]);gloss=af["gloss"]
            row=by_l[la][line];n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,la,pos) or gloss not in s["glosses"]
                or af["source_status"]!="confirmed" or s.get("form_of") or s.get("alt_of")):
                raise ValueError("exact confirmed recipient drift")
            output.append(dict(scope=i,family=f,language=la,word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{f.split(':')[-1]}:{la}:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,donor_publisher=None if other=="-" else other,Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=[dict(node=n,head=LATIN[n],hash=sha256(latin[n]).hexdigest()) for n in nodes.split(",")],
                native_edition_sha256=pin,line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,triage_sha256=TRIAGE,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","triage","source","it","es","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
