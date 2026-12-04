"""Reproduce the exact recipient scopes from publisher-reviewed Spanish and Italian archive scopes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="5bafc6f1c58305fb02422745d5fc686a0123f89f"
BLOCKERS="7eda2522cff72a6b4d1f7b11b15b2bedd84a8d8ce42200a22cb7670855ff1efc"
NATIVE={"it":"edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"}
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
CASES = {'10051': ['latin-pivot:risibilis',
           '-bilis:deverbal_adjective',
           'n41740,n41783',
           'https://www.treccani.it/vocabolario/risibile/',
           '-',
           'Treccani binds the modern derisive adjective to late Latin risibilis and explicitly identifies ridere and '
           'its participle risus. Lewis–Short directly names rideo in the risibilis entry; morphology precedes the '
           'shift in meaning. Same pivot as Spanish risible.'],
 '10097': ['prefix:out:ex',
           'ex-',
           'n16205,n16208,n42012',
           'https://dle.rae.es/erupci%C3%B3n',
           '-',
           'RAE and ASALE explicitly take Latin eruptio from erumpere. Lewis–Short has the earlier e-/ex- plus rumpo '
           'verb and makes the action noun depend on that verb. No frequency is assigned to individual eruption '
           'senses.'],
 '10674': ['prefix:direction:ad',
           'ad-',
           'n4067,n44226',
           'https://dle.rae.es/asignar',
           '-',
           'RAE and ASALE identify Latin assignare for designating something to someone. Lewis–Short explicitly lists '
           'the ads- variant alongside assigno, and binds signo to signum. Directed ad- is earlier than the borrowing '
           'and matches the English, French and Italian branches.'],
 '1071': ['prefix:before:prae',
          'prae-',
          'n38166,n50442',
          'https://www.treccani.it/vocabolario/preventivo/',
          '-',
          'Treccani derives the preventive adjective from Latin praeventus, the participle of praevenire. The earlier '
          'prae- plus venire branch already exists in Italian; later -ivo does not make the first model.'],
 '12023': ['prefix:before:prae',
           'prae-',
           'n38110,n38115,n48055',
           'https://dle.rae.es/pretexto',
           '-',
           'RAE and ASALE identify the apparent justification noun from Latin praetextus. Lewis–Short separates the '
           'noun from the participle but derives both from prae-texo; the earlier prefix comes before the noun.'],
 '12719': ['prefix:direction:in',
           'in-',
           'n24808,n24804,n51266',
           'https://dle.rae.es/invocaci%C3%B3n',
           '-',
           'RAE and ASALE identify Latin invocatio and the action of invoking. Lewis–Short makes invoco its source; '
           'the existing directional in- plus voco model precedes nominalization.'],
 '3301': ['prefix:out:ex',
          'ex-',
          'n16750,n16753,n12030',
          'https://dle.rae.es/excursi%C3%B3n',
          '-',
          'RAE and ASALE give classical excursio for the excursion/trip noun. Lewis–Short links excursio to the '
          'earlier ex-curro, so the first operation is the outward prefix, not nominalization.'],
 '4315': ['prefix:direction:in',
          'in-',
          'n23244,n23247,n18352',
          'https://dle.rae.es/inflexi%C3%B3n',
          '-',
          'RAE and ASALE identify Latin inflexio and the turning/bending noun. Lewis–Short explicitly derives the noun '
          'from in-flecto, also attested as a physical bending verb. Same earlier directional in- as Italian '
          'inflessione.'],
 '4449': ['prefix:away:de',
          'de-',
          'n12733,n18596',
          'https://dle.rae.es/deformar',
          'https://dle.rae.es/formar',
          'RAE and ASALE identify Latin deformare for the exact verb. The out-of-shape Latin de-formo entry relates it '
          'to forma, the same base as formo. This is the away/reversal prefix branch, not the homographic Latin '
          'bring-into-form verb.'],
 '528': ['prefix:again:re',
         're-',
         'n43092',
         'https://dle.rae.es/reescribir',
         'https://dle.rae.es/re-',
         'RAE and ASALE distinguish the exact rewrite meaning and the repetition value of re-. The pinned Spanish '
         'native entry explicitly segments re- plus escribir; the latter is the Spanish continuation of scribere.'],
 '5624': ['prefix:direction:in',
          'in-',
          'n23465,n23497,n25153',
          'https://dle.rae.es/inyecci%C3%B3n',
          '-',
          'RAE and ASALE tie inyección to iniectio and the act of injecting. Lewis–Short links injectio to inicio, '
          'with in- plus jacio; this prefixes the root before the action noun, matching the existing Spanish direction '
          'model.'],
 '8518': ['prefix:under:sub',
          'sub-',
          'n32944',
          'https://dle.rae.es/subordinar',
          'https://www.treccani.it/vocabolario/subordinare/',
          'RAE and ASALE identify the dependency verb from Medieval Latin subordinare; Treccani independently spells '
          'out Medieval Latin sub- plus ordinare, and Lewis–Short establishes ordino as related to ordo. The earlier '
          'under branch is retained.'],
 '978': ['prefix:again:re',
         're-',
         'n2980',
         'https://dle.rae.es/reabrir',
         'https://dle.rae.es/re-',
         'RAE and ASALE define the exact reopen action, and give repetition as the corresponding re- prefix. The '
         'pinned Spanish native entry explicitly segments re- plus abrir; Latin aperire is the earlier base, not an '
         'earlier Latin repeat-prefix model.'],
 '983': ['prefix:again:re',
         're-',
         'n2980',
         'https://www.treccani.it/vocabolario/riaprire/',
         'https://www.treccani.it/vocabolario/aprire/',
         'Treccani identifies Italian ri- plus aprire for reopening, and independently derives aprire from aperire. '
         'The Italian repetitive ri- is the first operation on the scoped root after the base word.']}
LATIN = {'n12030': 'curro',
 'n12733': 'dē-formo',
 'n16205': 'ē-rumpo',
 'n16208': 'ēruptĭo',
 'n16750': 'ex-curro',
 'n16753': 'excursĭo',
 'n18352': 'flecto',
 'n18596': 'formo',
 'n23244': 'in-flecto',
 'n23247': 'inflexĭo',
 'n23465': 'īnĭcĭo',
 'n23497': 'injectĭo',
 'n24804': 'invŏcātĭo',
 'n24808': 'in-vŏco',
 'n25153': 'jăcĭo',
 'n2980': 'ăpĕrĭo',
 'n32944': 'ordĭno',
 'n38110': 'prae-texo',
 'n38115': 'praetextus',
 'n38166': 'prae-vĕnĭo',
 'n4067': 'assigno',
 'n41740': 'rīdĕo',
 'n41783': 'rīsĭbĭlis',
 'n42012': 'rumpo',
 'n43092': 'scrībo',
 'n44226': 'signo',
 'n48055': 'texo',
 'n50442': 'vĕnĭo',
 'n51266': 'vŏco'}
def run(base,blockers,triage,source,it,es,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:
        raise ValueError("archive or Latin source changed")
    work=Path(__file__).parent
    if not (work/EXCLUSIONS[0]).exists(): work=Path.cwd()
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
    links={"n24804":b"<etym>invoco</etym>", "n38115":b"<etym>praetexo</etym>",
           "n12733":b"forma; cf. deformis", "n4067":b">ads-<", "n23247":b"<etym>inflecto</etym>",
           "n41783":b"<etym>rideo</etym>", "n16208":b"<etym>erumpo, II.</etym>",
           "n23497":b"<etym>inicio</etym>", "n16753":b"<etym>excurro</etym>", "n32944":b"<etym>ordo</etym>"}
    if any(link not in latin[node] for node,link in links.items()):
        raise ValueError("pinned early formation linkage drift")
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
