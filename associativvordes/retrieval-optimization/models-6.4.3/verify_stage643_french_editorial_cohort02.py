"""Reproduce the exact recipient scopes from publisher-reviewed French recipient routes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import DB_PIN,LS_PIN,read_gz
ROUTE_PIN="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="18be5ec8b6e82ef3373a5e3e05b86b6c4bb0a2ba"
BLOCKERS="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
NATIVE={"fr":"224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"}
LATIN={'n31512': ('nūtrĭo', b'to nourish'),
 'n395': ('ac-cresco', b'to become larger by growth'),
 'n41493': ('rĕ-tĭnĕo', b'<etym>teneo</etym>'),
 'n9005': ('col-lăbōro', b'to labor with')}
CASES={'11781': ('fr',
           'et11:family:ten',
           'retenir',
           'verb',
           20673,
           0,
           'to retain, hold',
           '76642bdb1c1964b068707314d79e40cca2648c83c59a4fdb94f7b20eb89460be',
           'n41493',
           'prefix:back:re',
           're-',
           'https://www.cnrtl.fr/definition/retenir',
           'https://www.cnrtl.fr/etymologie/retenir',
           'TLFi derives the verb from Latin retinere. Both literal native slots are compatible with the general '
           'retain/hold gloss and attest the same earlier Latin re- + tenere formation; neither requires a distinct '
           'model.'),
 '3217': ('fr',
          'et11:family:cresc',
          'accroissement',
          'noun',
          200005,
          0,
          'growth',
          'd5837ff682db2cca66f52e7291f8cb6c1a3afce1dd786ee4f08c7c2d0479d243',
          'n395',
          'prefix:direction:ad',
          'ad-',
          'https://www.cnrtl.fr/definition/accroissement',
          'https://www.cnrtl.fr/etymologie/accroissement',
          'TLFi gives -ment on the present-participial stem of accroître, independently traced to Latin accrescere '
          '(with the adc- spelling variant preserved by Lewis–Short). Thus ad- precedes the French nominal suffix.'),
 '5837': ('fr',
          'et11:family:labor',
          'collaborateur',
          'noun',
          25073,
          0,
          'collaborator',
          '49377d2fd670b91de5dd7301280b114a6047df3e8f64e178e71f8f85fbfd7aa6',
          'n9005',
          'prefix:together:con',
          'con-',
          'https://www.cnrtl.fr/definition/collaborateur',
          'https://www.cnrtl.fr/etymologie/collaborateur',
          'TLFi gives Late Latin collaborare plus the French agent suffix. The earlier Lewis–Short col-laboro is '
          'already the con- together branch with assimilation; later political collaborator is not the selected '
          'gloss.'),
 '8368': ('fr',
          'et11:family:nutr',
          'nutritif',
          'adj',
          255539,
          1,
          'nutritious; nourishing',
          '36f2e6433300f106f560602968568818b43b7552a3b2700f2fb4674b3904036b',
          'n31512',
          'latin-pivot:nutritivus',
          '-ivus',
          'https://www.cnrtl.fr/definition/nutritif',
          'https://www.cnrtl.fr/etymologie/nutritif',
          'TLFi explicitly derives the nourishing adjective from Medieval Latin nutritivus on nutrire. This attests '
          'the Latin adjectival model for the French nourishing reading; it does not resolve any independent Italian '
          'route.')}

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
    rts={t["scope"]:(r,t) for r in read_gz(routes,ROUTE_PIN) if not r["contains_uninspected_non_development_scope"]
         for t in r["pending_development_readings"] if t["scope"] in targets}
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
            la,f,word,pos,line,slot,gloss,d,ancestor,suffix,component,url,other,why=q
            i=f"et11:membership:{id}";g,t=rts[i]
            if ((g["language"],g["family"],g["archival_group"],t["word"],t["archival_POS"])!=(la,f,pools[i],word,pos)
                or [NATIVE[la],line,d,slot] not in t["exact_literal_slots"] or (la,word.casefold()) in blocked):
                raise ValueError("not a pending exact non-excluded French route")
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
                source=dict(publisher=url,donor_publisher=other or None,historical_search_locators=t["explicit_donor_lookup_hints"],Latin_edition=LS_URL,Latin_sha256=LS_PIN,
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
