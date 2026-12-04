"""Reproduce the exact recipient scopes from publisher-reviewed German route candidates."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="18be5ec8b6e82ef3373a5e3e05b86b6c4bb0a2ba"
BLOCKERS="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
MED_PIN="dd3adf622ec4da64cf5fcfd282e971c13ddb1a982c11a48a38527363ba466d74"
NATIVE="3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe"
LATIN={
 "n46244":("suc-cēdo",b"[sub]"),"n46257":("successĭo",b"succedo, II."),
 "n40530":("rĕ-cēdo",b"to go back"),"n40558":("rĕcessĭo",b"a going back"),
 "n16644":("ex-cēdo",b"to go out"),"n16668":("excessus",b"excedo, I. A."),
 "n38676":("prō-grĕdĭor",b"progrediri"),"n38677":("prōgressĭo",b"<etym>progredior</etym>"),
}
CASES={
 "2474":("ced","Sukzession",56971,1,"Abfolge","Abfolge","4f38d5447b17916c1a6136c3ce074201d79db8171088896691e9e0b61598b2d3",
  ("n46244","n46257"),"prefix:under:sub","sub-","https://www.duden.de/rechtschreibung/Sukzession",
  "The exact sequence reading, not only legal succession, is attested in the German entry. Duden gives Latin successio via the participle of succedere. Lewis–Short separately marks assimilated suc- from sub, so reuse the sub- branch already carried by sukzessiv."),
 "2472":("ced","Rezession",27272,0,"экон. (экономический) спад, свёртывание (производства); рецессия","Phase negativen Wirtschaftswachstums oder schrumpfenden Bruttoinlandsprodukts","a90ebabe1c1721ed2788adbc6cede14fc7142dd2324c49880157cb09468d170c",
  ("n40530","n40558"),"prefix:back:re","re-","https://www.duden.de/rechtschreibung/Rezession",
  "The Russian archive gloss specifically names the economic downturn; the German definition specifically says negative growth or shrinking GDP. Do not select the dental reading. Duden identifies the economic borrowing from English recession through Latin recessio and recedere. Latin re- is earlier than the noun."),
 "2475":("ced","Exzess",50759,0,"излишество","maßlose Übertreibung","1ce6d41e280c3af4bfcdc095b072d1f20cfdd96e5df77d1b013d907d1a063a64",
  ("n16644","n16668"),"prefix:out:ex","ex-","https://www.duden.de/rechtschreibung/Exzess",
  "The Russian nontechnical excess reading corresponds to the German ordinary immoderation noun, not the statistics entry. Duden gives Latin excessus from excedere; the original ex- branch is explicit and already documented for exzessiv."),
 "4957":("grad","Progression",1240837,0,"Zunahme, Steigerung, Fortschreiten","Zunahme, Steigerung, Fortschreiten","bf0f05eccb85f52266bcea76a9ba0a8e269f01bfb15ea71edd9a08aabf7c500d",
  ("n38676","n38677"),"prefix:forward:pro","pro-","https://www.duden.de/rechtschreibung/Progression",
  "The exact growth or forward progression noun is the ordinary reading, not the mathematical sequence, disease, tax, or musical meanings. Duden gives Latin progressio; Lewis–Short explicitly traces it to pro-gredi. The pro- branch is earlier than the noun."),
}

def run(base,blockers,source,de,exclusion_dir,out):
    if (digest(base),digest(source),digest(de))!=(DB_PIN,LS_PIN,NATIVE):
        raise ValueError("archive or original dictionary lock changed")
    blocked=set()
    for filename in EXCLUSIONS:
        with gzip.open(exclusion_dir/filename,"rt",encoding="utf-8") as fh:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,fh))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={}
    for r in read_gz(blockers,BLOCKERS):
        pending=r["scopes_awaiting_current_formative_proof"]
        if r["first_actual_blocker"]=="earliest_model_documentation_needed" and len(pending)==1 and pending[0] in targets:
            pools[pending[0]]=r["old_model"]
    need={q[2] for q in CASES.values()}
    found={}
    with gzip.open(de,"rb") as f:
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
            fa,word,line,slot,gloss,native_gloss,d,ancestors,suffix,component,url,why=q
            i=f"et11:membership:{ident}";f=f"et11:family:{fa}"
            if i not in pools or ("de",word.casefold()) in blocked:
                raise ValueError("not a pending exact non-excluded German route")
            row=found[line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,"de","noun") or native_gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):
                raise ValueError("German recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,"de",word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:
                raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language="de",word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{fa}:de:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=[dict(node=n,head=LATIN[n][0],hash=sha256(latin[n]).hexdigest()) for n in ancestors],
                native_edition_sha256=NATIVE,line=line,slot=slot,raw_sha256=d,native_gloss=native_gloss,
                recipient_bridge="literal" if gloss==native_gloss else "reviewed_russian_to_native_lexical_reading"),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","source","de","exclusion-dir","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
