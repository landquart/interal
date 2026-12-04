"""Reproduce the exact recipient scopes from publisher-reviewed Spanish and Italian route candidates."""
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
NATIVE={"it":"edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"}
LATIN = {'n29739': ('mortĭfer', b'<etym>mors-fero</etym>'),
 'n34486': ('pendŭlus', b'<etym>pendeo</etym>'),
 'n38523': ('prō-cūro', b'pr'),
 'n41607': ('rĕ-vīvo', b'to live again'),
 'n42430': ('salvāmentum', b'<etym>salvo</etym>'),
 'n42432': ('salvātor', b'a saviour'),
 'n49836': ('ūnĭ-formis', b'<etym>unus-forma</etym>'),
 'n50496': ('vērax', b'<etym>verus</etym>')}
CASES = {'10201': ('es',
           'et11:family:salv',
           'salvamento',
           'noun',
           273768,
           0,
           'rescuing, saving',
           'c2aa0376b2c1f4c8d98ef29cffec839aed29c58b4e645e915d62a42d7787164e',
           'la-lat',
           'salvāmentum',
           'not_latin_source',
           'n42430',
           'latin-pivot:salvamentum',
           '-mentum',
           'https://dle.rae.es/salvamento',
           'https://www.treccani.it/vocabolario/salvamento/',
           'RAE attests the saving-action noun, not the refuge meaning. Lewis–Short and Treccani document '
           'Latin salvamentum from the saving verb; this -mentum branch is distinct from the salvator agent '
           'noun. No claim is made about an Italian historical route into Spanish.'),
 '10202': ('es',
           'et11:family:salv',
           'salvador',
           'noun',
           8207,
           0,
           'savior',
           '79135fa39c2c53ddbdb60f4513d321051f325285a697e10f737ce0b23f8c19dd',
           'osp',
           'salvador',
           'not_latin_source',
           'n42432',
           'latin-pivot:salvator',
           '-tor',
           'https://dle.rae.es/salvador',
           'https://dle.rae.es/salvar',
           'RAE and Lewis–Short expressly attest Latin salvator and the exact common person noun. The -tor '
           'agent formation on the archived saving verb base is distinct from the saving-action noun. The '
           'proper name is not included.'),
 '12456': ('it',
           'et11:family:ver',
           'veracità',
           'noun',
           287244,
           0,
           'truthfulness',
           'c5f4906db4d1a3b11202acc2fa361fcb2219ce220eef10d29251dd305b524823',
           'la-med',
           'vērācitās',
           'not_latin_source',
           'n50496',
           'latin-pivot:verax',
           '-ax',
           'https://www.treccani.it/vocabolario/veracita/',
           'https://www.treccani.it/vocabolario/verace/',
           'Treccani derives the truthful-quality noun from verace, from Latin verax derived from verus. The '
           'frozen native source instead routes through medieval veracitas; both paths inherit the same '
           'earlier stem verac- of verax. The noun’s immediate chronology does not change this first lexical '
           'adjective.'),
 '12642': ('es',
           'et11:family:viv',
           'revivir',
           'verb',
           78319,
           0,
           'to revive',
           '30923453b75d1fba428e6dae122ebce516e517c9ffff799caea957434441e4ff',
           'la',
           'revīvō',
           'no_exact_head',
           'n41607',
           'prefix:again:re',
           're-',
           'https://dle.rae.es/revivir',
           None,
           'RAE records Latin revivere and the return-to-life sense. The exact ancient verb is segmented '
           're-vivo in Lewis–Short despite the literal accent-sensitive lookup miss.'),
 '3370': ('es',
          'et11:family:cur',
          'procurar',
          'verb',
          18730,
          0,
          'to try, to attempt, to endeavor',
          'e3c447985338299bfda2a0f0d00c711a42aec8fb6a3f0f9ffbbba72cb5b92d93',
          'la',
          'prō',
          'multiple_documentary_heads',
          'n38523',
          'prefix:forward:pro',
          'pro-',
          'https://dle.rae.es/procurar',
          None,
          'RAE records the endeavor sense and Latin procurare; Lewis–Short has prō-cūro. The source route prō '
          'is only a locator, not evidence by itself.'),
 '4452': ('es',
          'et11:family:form',
          'uniforme',
          'noun',
          115243,
          0,
          'uniform, dress uniform',
          '20c07093b45bd7ba76f14ae102f0da934d8d8fc451545af586ff1116039c2ebe',
          'la',
          'ūnifōrmis',
          'no_exact_head',
          'n49836',
          'latin-pivot:uniformis',
          'uni-:lexical_compound',
          'https://dle.rae.es/uniforme',
          None,
          'RAE explicitly attests the dress-uniform noun and Latin donor uniformis. The earlier Lewis–Short '
          'formation is unus plus forma; the Spanish noun lexicalization follows the first compound.'),
 '8844': ('es',
          'et11:family:pend',
          'péndulo',
          'adj',
          232721,
          0,
          'hanging; dangling',
          '02e88af611797634f9751eeb8cef74d70ee01e5e687cf4f7bdccb73171facc7f',
          'la',
          'pendulum',
          'no_exact_head',
          'n34486',
          'latin-pivot:pendulus',
          '-ulus',
          'https://dle.rae.es/p%C3%A9ndulo',
          None,
          "The dated adjective 'hanging' is explicitly documented by RAE, from Latin pendulus on pendeo. The "
          'separate pendulum-device noun is not this scope.'),
 '936': ('es',
         'et11:family:mor',
         'mortífero',
         'adj',
         309155,
         0,
         'deadly, lethal, mortiferous',
         'a9cad913d3399dbb9162f3ea6f090df8f58681af727c4b7ded6b6609a6a4bc66',
         'grc',
         'θᾰνᾰτηφόροσ',
         'not_latin_source',
         'n29739',
         'latin-pivot:mortifer',
         '-fer:lexical_compound',
         'https://dle.rae.es/mort%C3%ADfero',
         None,
         'RAE documents the deadly adjective from Latin mortiferus. Lewis–Short gives mortifer and the '
         'mortiferus variant as mors plus fero. The Greek calque locator is not the source of the '
         'Latin/Spanish root mor.')}
def run(base,blockers,routes,source,it,es,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:raise ValueError("archive or Latin source changed")
    w=Path(__file__).parent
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
    for l,path in (("it",it),("es",es)):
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
            la,f,word,pos,line,slot,gloss,d,donor,term,lookup_state,ancestor,suffix,component,url,other,why=q
            i=f"et11:membership:{id}";g=rts[i]
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"],g["route"])!=(lookup_state,la,f,pools[i],[donor,term])
                or (la,word.casefold()) in blocked):raise ValueError("not a pending exact non-excluded Romance route")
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
                source=dict(publisher=url,donor_publisher=other or None,retrieval_locator=g["route"],Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=dict(node=ancestor,head=LATIN[ancestor][0],hash=sha256(latin[ancestor]).hexdigest()),
                native_edition_sha256=NATIVE[la],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","it","es","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
