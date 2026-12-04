"""Reproduce the exact recipient scopes from publisher-reviewed Spanish and Italian archive scopes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="7611080b6fab777279ef50d2a0cf7c06d3723864"
BLOCKERS="dba2dd12c1ed5270b598348831141f0e6763fb44c6d123c920c1e0a5f9e04a2a"
NATIVE={"it":"edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"}
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
CASES = {'10200': ['latin-pivot:salvo',
           'salvare_deadjectival_verb',
           'n42431,n42441',
           'https://dle.rae.es/salvaci%C3%B3n',
           'https://dle.rae.es/salvar',
           'RAE and ASALE identify Latin salvatio, with the established salvare verb behind the corresponding action; '
           'Lewis–Short attests salvatio and explicitly derives salvo from salvus. No Spanish native -ción origin or '
           'separate count by sense is inferred.'],
 '11804': ['prefix:under:sub',
           'sub-',
           'n47146,n47770',
           'https://dle.rae.es/sostener',
           '-',
           'The physical support verb is from Latin sustinere in RAE and ASALE; Lewis–Short explicitly identifies subs '
           'for sub plus teneo and attests physical upholding. Same under branch as Italian sostenere material.'],
 '11818': ['prefix:together:con',
           'con-',
           'n10823,n47770',
           'https://www.treccani.it/vocabolario/contenuto2/',
           'https://www.treccani.it/vocabolario/contenere/',
           'Treccani separately documents the noun referring to what is inside a container and derives it from '
           'contenere by substantivizing its participle; the verb preserves Latin contineo (con- plus teneo in '
           'Lewis–Short). Thus earliest lexical prefix is con-, not the participial ending.'],
 '12271': ['prefix:back:re',
           're-',
           'n41520,n41521,n49002',
           'https://dle.rae.es/retribuci%C3%B3n',
           '-',
           'RAE and ASALE identify Latin retributio for the payment/recompense noun. Lewis–Short explicitly derives '
           'that noun from retribuo and gives returning or repaying; re- plus tribuo precedes the noun.'],
 '12653': ['latin-pivot:vivifico',
           '-fic-:lexical_compound',
           'n51233,n51234,n51239',
           'https://www.treccani.it/vocabolario/vivificare/',
           '-',
           'Treccani identifies Late Latin vivificare and explicates vivus plus facere for the exact making-alive '
           'verb; Lewis–Short supplies the earlier vivificus compound and its derivative verb. The second component '
           '-fic- matches the French vivifico verb branch.'],
 '12735': ['prefix:direction:ad',
           'ad-',
           'n1104,n1105,n51266',
           'https://www.treccani.it/vocabolario/avvocato/',
           '-',
           'Treccani distinguishes the lawyer profession from the figurative defender and derives avvocato from '
           'advocatus and advocare; Lewis–Short attests both the preceding ad-voco and the legal noun. The consonant '
           'assimilation does not introduce another formative component. This is the archived Russian lawyer gloss, '
           'not the figurative definition.'],
 '158': ['native-suffix:iste:agent',
         '-iste:agent',
         'n32239',
         'https://dle.rae.es/oculista',
         'https://www.cnrtl.fr/etymologie/oculiste',
         'RAE and ASALE attribute Spanish oculista to French oculiste formed on Latin oculus with French -iste; TLFi '
         'confirms the technical derivative and its early specialist attestations. This flags the same French first '
         'suffix, not a separate Italian or Spanish first stage, and makes no narrower professional frequency '
         'assignment.'],
 '1825': ['prefix:privative:des',
          'des-',
          'n2628',
          'https://dle.rae.es/desanimar',
          'https://dle.rae.es/des-',
          'RAE and ASALE explicitly form desanimar from des- plus animar and define taking away the ánimo; their des- '
          'article gives a privative value. The first lexical operation on the animate/encourage base is domestic '
          'des-, not a forced reconstruction of distinct Latin prefixes.'],
 '1826': ['prefix:again:re',
          're-',
          'n40700,n2628',
          'https://dle.rae.es/reanimar',
          'https://dle.rae.es/re-',
          'RAE and ASALE identify Latin redanimare; Lewis–Short explicitly attests red-animo in the restore-to-life '
          'reading of this record. The -d- is the form of the repetitive prefix before the vowel, not another branch.'],
 '423': ['latin-pivot:intercedo',
         'cedere:lexical_compound',
         'n24154,n24182,n7275',
         'https://dle.rae.es/interceder',
         '-',
         "RAE and ASALE identify Latin intercedere for verbally intervening in another's favor; Lewis–Short attests "
         'the earlier inter plus cedere. With inter the indexed root, cedere is the lexical compound component, as in '
         'the aligned French intercedo model.'],
 '428': ['native-compound:continente',
         'continente:lexical_compound',
         'n24154',
         'https://www.treccani.it/vocabolario/intercontinentale/',
         '-',
         'Treccani explicitly gives Italian inter- and continente for the exact involving multiple continents '
         'adjective. The inter member is the index root, so record the continent lexical component with the original '
         'Italian base; do not infer a Latin compound.'],
 '429': ['native-compound:cultura',
         'cultura:lexical_compound',
         'n24154',
         'https://www.treccani.it/vocabolario/interculturale/',
         '-',
         'Treccani explicitly derives the cross-cultural adjective from inter- and cultura. As the indexed element is '
         'inter, the added culture lexeme is the first component, not a prefix applied to an unindexed culture form.'],
 '4324': ['prefix:away:de',
          'de-',
          'n12704,n18352',
          'https://www.treccani.it/vocabolario/deflessione/',
          '-',
          'Treccani identifies deflexio from deflectere for deflection. Classical de-flecto is attested as turning or '
          'bending aside in Lewis–Short: de- precedes the action noun and matches the away/aside branch.'],
 '4520': ['latin-pivot:fractio',
          '-tio',
          'n18680,n18683,n18704',
          'https://dle.rae.es/fracci%C3%B3n',
          '-',
          'RAE and ASALE bind the word to Latin fractio and document both division and part of a whole. Lewis–Short '
          'gives fractio as a breaking on the fract- stem of frango. The resulting part reading retains the same -tio '
          'pivot as the attested Italian branch.'],
 '6972': ['prefix:together:con',
          'con-',
          'n9321,n9325,n28619',
          'https://dle.rae.es/conmemoraci%C3%B3n',
          'https://dle.rae.es/conmemorar',
          'RAE and ASALE identify Latin commemoratio for the act of commemorating and commemorare for its verb; '
          'Lewis–Short records the early com-/con- plus memoro, so the noun remains in the existing con-memor branch.'],
 '7985': ['latin-pivot:natalis',
          '-alis:deverbal_adjective',
          'n30446,n30482,n30423',
          'https://www.treccani.it/vocabolario/natale/',
          '-',
          'Treccani and Lewis–Short explicitly derive the birth/birthday adjective natalis from the natus participial '
          'stem of nasci. This record is the ordinary birth-related adjective, not the proper holiday or a noun.'],
 '8517': ['prefix:together:con',
          'con-',
          'n32944',
          'https://dle.rae.es/coordinaci%C3%B3n',
          'https://dle.rae.es/coordinar',
          'RAE and ASALE give late Latin coordinatio for the action of coordinating and Latin co- plus ordinare for '
          'its sectional base. Lewis–Short supplies classical ordino. The transparent co- member of the con- together '
          'branch precedes -tio, matching the existing Spanish coordinate family model.']}
LATIN = {'n10823': 'con-tĭnĕo',
 'n1104': 'advŏcātus',
 'n1105': 'ad-vŏco',
 'n12704': 'dē-flecto',
 'n18352': 'flecto',
 'n18680': 'fractĭo',
 'n18683': 'fractus',
 'n18704': 'frango',
 'n24154': 'inter',
 'n24182': 'inter-cēdo',
 'n2628': 'ănĭmo',
 'n28619': 'mĕmŏro',
 'n30423': 'nascor',
 'n30446': 'nātālis',
 'n30482': 'nātus',
 'n32239': 'ŏcŭlus',
 'n32944': 'ordĭno',
 'n40700': 'rĕd-ănĭmo',
 'n41520': 'rē^-trĭbŭo',
 'n41521': 'rē^trĭbūtĭo',
 'n42431': 'salvātĭo',
 'n42441': 'salvo',
 'n47146': 'sustĭnĕo',
 'n47770': 'tĕnĕo',
 'n49002': 'trĭbŭo',
 'n51233': 'vīvĭfĭco',
 'n51234': 'vīvĭfĭcus',
 'n51239': 'vīvus',
 'n51266': 'vŏco',
 'n7275': 'cēdo',
 'n9321': 'commĕmŏrātĭo',
 'n9325': 'com-mĕmŏro'}
IT_EDITORIAL_PIN="075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80"
IT_EDITORIAL={
 "7985":(94818,"feefe18c73316f7a638bf3bf68a5f3ff9978729aa1034410217d1b0ef7c3b511",1,"natalizio",None,4),
 "11818":(49648,"f07450d6b7d72a9b1cef9f9fe269b82ec5629b79a55a9a0e59f04df4e164fff6",0,
          "tutto quello che si trova all'interno di un contenitore",None,2),
 "12735":(8556,"17b4b04ec737015b8f76cc34c73cc17235ff66e500ed86c1af59a255b0d62e33",0,"адвокат",
          "professionista laureato in giurisprudenza, abilitato ad assistere e difendere una parte, per iscritto e verbalmente, in un processo civile, penale, amministrativo o tributario, davanti a un giudice oppure in una disputa stragiudiziale, in forza di un mandato e previo pagamento di un onorario",1),
}
def run(base,blockers,triage,source,it,es,it_supplement,out):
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
        if b["first_actual_blocker"]!="earliest_model_documentation_needed":continue
        for i in pending:
            if i not in targets:continue
            local=i.rsplit(":",1)[1]
            if len(pending)!=(IT_EDITORIAL[local][-1] if local in IT_EDITORIAL else 1):
                raise ValueError("unapproved wider pool")
            pools[i]=b
    if set(pools)!=targets:
        raise ValueError("requested scopes are not current scoped formation blockers")
    loc={}
    for t in read_gz(triage,TRIAGE):
        if t["language"] not in NATIVE or t["contains_uninspected_non_development_scope"]:continue
        for r in t["pending_development_readings"]:
            i=r["scope"]
            if i not in targets:continue
            if (i in loc or t["archival_group"]!=pools[i]["old_model"] or t["family"]!=pools[i]["family"]
                or (t["language"],r["word"].casefold()) in blocked):
                raise ValueError("triage record not uniquely matched to current non-excluded family")
            local=i.rsplit(":",1)[1]
            if local in IT_EDITORIAL:
                if t["language"]!="it" or r["exact_literal_slots"]:raise ValueError("alternate slot drift")
                line,raw,slot,*_=IT_EDITORIAL[local];pin=IT_EDITORIAL_PIN
            else:
                if len(r["exact_literal_slots"])!=1:raise ValueError("ambiguous native locus")
                pin,line,raw,slot=r["exact_literal_slots"][0]
                if pin!=NATIVE[t["language"]]:raise ValueError("native edition drift")
            loc[i]=(t,r,pin,line,raw,slot)
    if set(loc)!=targets:
        raise ValueError("exact lexical locators missing")
    by_l={}
    for authority,path in ((NATIVE["it"],it),(NATIVE["es"],es),(IT_EDITORIAL_PIN,it_supplement)):
        if digest(path)!=authority:raise ValueError("recipient edition changed")
        lines={v[3] for v in loc.values() if v[2]==authority}
        with gzip.open(path,"rb") as s:
            found={}
            for i,b in enumerate(s,1):
                if i in lines:found[i]=b
                if len(found)==len(lines):break
        by_l[authority]=found
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,head in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head:
            raise ValueError("Latin documentary anchor changed: "+node)
    links={"n47146":b"subs for sub, and teneo","n42441":b"<etym>salvus</etym>",
           "n41521":b"<etym>retribuo</etym>","n51234":b"<etym>vivus-facio</etym>",
           "n18683":b"from frango","n32944":b"<etym>ordo</etym>","n30446":b"<etym>natus, nascor</etym>",
           "n10823":b"<etym>teneo</etym>","n1104":b"a legal assistant"}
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
            row=by_l[pin][line];n=json.loads(row);s=n["senses"][slot]
            alt=IT_EDITORIAL.get(id); source_gloss=gloss
            if alt:
                if gloss!=alt[3]:raise ValueError("archival editorial scope drift")
                source_gloss=alt[4] or gloss
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,la,pos) or source_gloss not in s["glosses"]
                or af["source_status"]!="confirmed" or s.get("form_of") or s.get("alt_of")):
                raise ValueError("exact confirmed recipient drift")
            output.append(dict(scope=i,family=f,language=la,word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{f.split(':')[-1]}:{la}:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,donor_publisher=None if other=="-" else other,Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=[dict(node=n,head=LATIN[n],hash=sha256(latin[n]).hexdigest()) for n in nodes.split(",")],
                native_edition_sha256=pin,line=line,slot=slot,raw_sha256=d,
                source_pos=pos,source_gloss=source_gloss,recipient_bridge=source_gloss!=gloss,prior_pending_scope_count=len(pools[i]["scopes_awaiting_current_formative_proof"])),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,triage_sha256=TRIAGE,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","triage","source","it","es","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--it-supplement",type=Path,required=True)
    run(**vars(p.parse_args()))
