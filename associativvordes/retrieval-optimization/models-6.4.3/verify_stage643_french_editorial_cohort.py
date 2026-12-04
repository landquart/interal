"""Reproduce the exact recipient scopes from publisher-reviewed French recipient routes."""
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
NATIVE={"fr":"224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"}
LATIN={'n19801': ('grădus', b'a step'),
 'n24083': ('in-tactus', b'untouched'),
 'n24182': ('inter-cēdo', b'to intervene'),
 'n31413': ('nŭmĕro', b'<etym>numerus</etym>'),
 'n31928': ('ob-strŭo', b'block'),
 'n35562': ('perspĭcĭo', b'see through'),
 'n39636': ('pūrĭtas', b'<etym>purus</etym>'),
 'n43250': ('sector', b'one who cuts'),
 'n47126': ('suspĭcĭo', b'<etym>sub-specio</etym>'),
 'n51234': ('vīvĭfĭcus', b'<etym>vivus-facio</etym>')}
CASES={'10415': ('fr',
           'et11:family:sec',
           'secteur',
           'noun',
           30274,
           0,
           'circular sector (part of a circle, extending to the center)',
           '0c56206bda63f66bf369a4ac3d522c1ad54d0ff4a946fa63e1c68d933b9ab7c4',
           'la',
           'sector',
           'n43250',
           'latin-pivot:sector',
           '-tor',
           'https://www.cnrtl.fr/definition/secteur',
           'https://www.cnrtl.fr/etymologie/secteur',
           'TLFi explicitly derives the geometric sector from the Latin sense documented by Boethius, developed from the cutter noun on '
           'seco. It is not the homographic deponent for following.',
           'multiple_documentary_heads'),
 '11001': ('fr',
           'et11:family:spec',
           'suspect',
           'adj',
           6553,
           0,
           'suspicious; suspect',
           'fd08fa3a4ffc4a6e1f6d820c90a61f80692f6928c22820a9231ef8f9e68a4ba0',
           'la',
           'suspectus',
           'n47126',
           'prefix:under:sub',
           'sub-',
           'https://www.cnrtl.fr/definition/suspect',
           'https://www.cnrtl.fr/etymologie/suspect',
           'TLFi derives the French adjective from participial suspectus of suspicere. The earlier Lewis–Short verb is explicitly '
           'sub-specio; do not bind the homographic Latin noun.',
           'multiple_documentary_heads'),
 '11006': ('fr',
           'et11:family:spec',
           'perspective',
           'noun',
           2256,
           0,
           'perspective',
           '5d059cd394ae2ebae981e154671b93cfa57fd9ff2685b45f0f65fe015442a395',
           'la',
           'perspectīvus',
           'n35562',
           'prefix:through:per',
           'per-',
           'https://www.cnrtl.fr/definition/perspective',
           'https://www.cnrtl.fr/etymologie/perspective',
           'TLFi traces the noun to Medieval Latin perspectiva, substantivized from perspectivus. The visual branch already exists in '
           'per-spicio; the possible Italian influence in painterly use does not change this first component.',
           'no_exact_head'),
 '11309': ('fr',
           'et11:family:struct',
           'obstruction',
           'noun',
           3796,
           1,
           'obstruction',
           '9a63d9356639c011b01ae968fd515e25727ef93efa1fe2a707e343979cfd524f',
           'la',
           'obstrūctiō',
           'n31928',
           'prefix:against:ob',
           'ob-',
           'https://www.cnrtl.fr/definition/obstruction',
           'https://www.cnrtl.fr/etymologie/obstruction',
           'TLFi derives the direct French hindrance noun from obstructio, specifically on obstruere; the earliest formation in the struct '
           'family is the earlier ob- barrier verb. The political or sporting English-mediated routes are not asserted here.',
           'no_exact_head'),
 '11458': ('fr',
           'et11:family:tag',
           'intact',
           'adj',
           5300,
           0,
           'intact',
           '9cb0f04e3a498e5a8e977d303ab00667160d36f6d201f8f2799ecd6f537f9840',
           'la',
           'intāctus',
           'n24083',
           'prefix:negative:in',
           'in-',
           'https://www.cnrtl.fr/definition/intact',
           'https://www.cnrtl.fr/etymologie/intact',
           'TLFi gives the borrowed negative adjective intactus, formed on the participial base of tangere through tactus. Choose the '
           'negative adjective rather than the homographic Latin abstraction.',
           'no_exact_head'),
 '12627': ('fr',
           'et11:family:viv',
           'vivifier',
           'verb',
           178285,
           0,
           'to vivify',
           '1cab46f9d8d235ad86ec8ccfd48caf16611c27d5d86fb5f0c2110f089892b617',
           'la-ecc',
           'vīvificō',
           'n51234',
           'latin-pivot:vivifico',
           '-fic-:lexical_compound',
           'https://www.cnrtl.fr/definition/vivifier',
           'https://www.cnrtl.fr/etymologie/vivifier',
           'TLFi assigns the verb to Late Latin vivificare. Lewis–Short resolves its prior vivificus compound as vivus + facio; for the '
           'viv family the second component -fic- distinguishes this from the separately documented vivarius and bear/life compound '
           'branches.',
           'not_latin_source'),
 '399': ('fr',
         'et11:family:inter',
         'intercéder',
         'verb',
         224911,
         0,
         'to intercede',
         'deb023efd18edabb1170425fdc589fca55c5cc0bf563061a8b36087003438c4f',
         'la',
         'intercēdō',
         'n24182',
         'latin-pivot:intercedo',
         'cedere:lexical_compound',
         'https://www.cnrtl.fr/definition/interc%C3%A9der',
         'https://www.cnrtl.fr/etymologie/interc%C3%A9der',
         'The French verb is borrowed from Latin inter-cedere in the intervention or intercession reading. From the family inter, the '
         'joining with cedo is the first distinct creation.',
         'no_exact_head'),
 '4967': ('fr',
          'et11:family:grad',
          'dégrader',
          'verb',
          83063,
          0,
          "to demote (lower someone's position in an organisation)",
          '1c16d092e4db533c2e5d42e67b3559bddf7264ca35d25d2c681300c74438fed8',
          'la-ecc',
          'dēgradō',
          'n19801',
          'prefix:down:de',
          'de-',
          'https://www.cnrtl.fr/definition/d%C3%A9grader',
          'https://www.cnrtl.fr/etymologie/d%C3%A9grader',
          'TLFi assigns the demotion verb to Christian Latin degradare, originally removal from rank. The gradus grade/rank member, not '
          'the similarly spelled color-gradient reading, supplies the formation.',
          'not_latin_source'),
 '8326': ('fr',
          'et11:family:numer',
          'numérateur',
          'noun',
          87726,
          0,
          'numerator (number or expression written above the line in a fraction)',
          'ec75d0d3178dcf4eae411f309ecff70fd85fc07a0abc2060630198f464dfd3f4',
          'frm',
          'numerateur',
          'n31413',
          'latin-pivot:numero',
          'numero_denominal_counting_verb',
          'https://www.cnrtl.fr/definition/num%C3%A9rateur',
          'https://www.cnrtl.fr/etymologie/num%C3%A9rateur',
          'The French mathematical noun is borrowed from Latin numerator, a counting agent based on numero. Lewis–Short explicitly derives '
          'that verb from numerus, so the denominal verb already establishes the branch before the agent suffix.',
          'not_latin_source'),
 '9662': ('fr',
          'et11:family:pur',
          'pureté',
          'noun',
          26847,
          0,
          'purity',
          '91c6a281c757fe4662908c61b57bad9131d4b03b3f12a2623a5471eafa5a8318',
          'fro',
          'purté',
          'n39636',
          'latin-pivot:puritas',
          '-itas',
          'https://www.cnrtl.fr/definition/puret%C3%A9',
          'https://www.cnrtl.fr/etymologie/puret%C3%A9',
          'TLFi traces modern pureté through Old French purté to Latin puritas meaning purity. Lewis–Short distinguishes that purus '
          'derivative from the separately homographic noun for purulence.',
          'not_latin_source')}

def run(base,blockers,routes,source,fr,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:raise ValueError("archive or Latin source changed")
    w=routes.parent
    blocked=set()
    for file in EXCLUSIONS:
        with gzip.open(w/file,"rt",encoding="utf-8") as s:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,s))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={}
    for r in read_gz(blockers,BLOCKERS):
        pending=r["scopes_awaiting_current_formative_proof"]
        if r["first_actual_blocker"]=="earliest_model_documentation_needed" and len(pending)==1 and pending[0] in targets:
            pools[pending[0]]=r["old_model"]
    rts={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in targets}
    by_l={}
    for l,path in (("fr",fr),):
        if digest(path)!=NATIVE[l]:raise ValueError("recipient edition changed")
        lines={q[4] for q in CASES.values() if q[0]==l}
        with gzip.open(path,"rb") as s:
            found={}
            for i,b in enumerate(s,1):
                if i in lines:found[i]=b
                if len(found)==len(lines):break
        by_l[l]=found
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,(head,needle) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or needle not in b:raise ValueError("Latin documentary anchor changed: "+node)
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for id,q in sorted(CASES.items()):
            la,f,word,pos,line,slot,gloss,d,donor,term,ancestor,suffix,component,url,other,why,route_status=q
            i=f"et11:membership:{id}";g=rts[i]
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"],g["route"])!=(route_status,la,f,pools[i],[donor,term])
                or (la,word.casefold()) in blocked):raise ValueError("not a pending exact non-excluded French route")
            row=by_l[la][line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,la,pos) or gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):raise ValueError("recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,la,word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language=la,word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{f.split(':')[-1]}:{la}:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,donor_publisher=other or None,historical_search_locator=g["route"],Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=dict(node=ancestor,head=LATIN[ancestor][0],hash=sha256(latin[ancestor]).hexdigest()),
                native_edition_sha256=NATIVE[la],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","fr","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
