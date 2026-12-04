"""Reproduce only three Russian exact recipient formation bindings, no membership or frequencies."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="3f711b2b306e15bb7f70239ea5852f677307f133"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
BLOCKERS="92dc3855cdc1ceb52fbef01bd8fe484e5d18330c5760b6112729b21d54110371"
RU="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
LS="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
CASES={
"10451":("sec","сектор","n43250",("n43232",),"latin-pivot:sector","-tor:deverbal_agent_noun",
    ("https://gufo.me/dict/vasmer/%D1%81%D0%B5%D0%BA%D1%82%D0%BE%D1%80","https://www.goroh.pp.ua/%D0%95%D1%82%D0%B8%D0%BC%D0%BE%D0%BB%D0%BE%D0%B3%D1%96%D1%8F/%D1%81%D0%B5%D0%BA%D1%82%D0%BE%D1%80%D0%B8"),
    ("la","secō"),
    "Vasmer's Russian sector continues the cutting noun Latin sector from secare; the possible intermediate languages do not change that earliest derivation. Lewis–Short sector1 specifically denotes the cutter, not the distinct verb sector2; the geometrical meaning is later."),
"12294":("tribu","дистрибьютор","n14486",("n14489",),"prefix:separation:dis","dis-",
    ("https://gramota.ru/spravka/vopros/294171","https://www.merriam-webster.com/dictionary/distribute","https://logeion.org/distributor"),
    ("en","distributor"),
    "The Russian commercial intermediary is an English borrowing, independently identified by Gramota. The donor branch has Latin dis-tribuere, earlier than agent nominalization. The Russian spelling is accepted only for the already admitted recipient, not inferred from a French word."),
"12555":("vert","диверсия","n14551",(),"prefix:away:dis","dis-",
    ("https://ruslang.ru/doc/anikin/Anikin-RES-XIII.pdf#page=358",),
    ("la","dīversiō"),
    "Anikin records the exact Russian sabotage sense and the route through Late Latin diversio from diversus, divertere. The candidate intermediaries all converge on the first prefix dī- (dis-) on verto; the later action noun is not the first formation."),
}
def read_gz(path,pin):
    b=gzip.decompress(path.read_bytes())
    if sha256(b).hexdigest()!=pin:raise ValueError(f"{path.name}: pin mismatch")
    return map(json.loads,b.splitlines())
def run(work,base,triage,blockers,native,source,out):
    if (digest(base),digest(native),digest(source))!=(BASE,RU,LS):raise ValueError("archive or dictionary edition drift")
    known={f"et11:membership:{k}" for k in CASES}
    a={r["scope"]: (g,r) for g in read_gz(triage,TRIAGE) if g["language"]=="ru"
       for r in g["pending_development_readings"] if r["scope"] in known}
    b={s:g for g in read_gz(blockers,BLOCKERS) if g["language"]=="ru"
        and g["first_actual_blocker"]=="earliest_model_documentation_needed"
        for s in g["scopes_awaiting_current_formative_proof"] if s in known}
    if set(a)!=known or set(b)!=known:raise ValueError("selected development scope not pending")
    excluded=set()
    for n in EXCLUSIONS:
        with gzip.open(work/n,"rt") as f:excluded.update((x["language"],x["word"].casefold()) for x in map(json.loads,f))
    need={p[1] for _,r in a.values() for p in r["exact_literal_slots"]}
    lines={}
    with gzip.open(native,"rb") as f:
        for i,line in enumerate(f,1):
            if i in need:lines[i]=line
            if len(lines)==len(need):break
    needls={node for q in CASES.values() for node in (q[2],*q[3])}
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in needls}
    for node,needle in {"n43250":b'key="sector1"', "n43232":b'key="seco"', "n14486":b'key="distribuo"', "n14489":b'key="distributor"', "n14551":b'key="diverto"'}.items():
        if needle not in latin[node]:raise ValueError("classical microsource drift")
    def record_node(node):
        q=latin[node]
        return dict(node=node,head=H.search(q)[1].decode(),sha256=sha256(q).hexdigest())
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i in sorted(known):
            fac,word,head,before,key,component,urls,hint,why=CASES[i.rsplit(":",1)[1]]
            f=f"et11:family:{fac}";g,r=a[i];old=b[i]["old_model"]
            if ((g["archival_group"],g["family"],r["word"],r["archival_POS"])!=(old,f,word,"noun")
                or (("ru",word.casefold()) in excluded) or list(hint) not in r["explicit_donor_lookup_hints"]):
                raise ValueError("wrong family, archived reading or excluded recipient")
            (pin,li,hash0,slot),=r["exact_literal_slots"]
            line=lines[li];n=json.loads(line);s=n["senses"][slot]
            if ((pin,sha256(line).hexdigest(),n["word"],n["lang_code"],n["pos"])!=(RU,hash0,word,"ru","noun")
                or s.get("form_of") or s.get("alt_of")):raise ValueError("exact dictionary row drift")
            q=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not q or q[:3]!=(f,"ru",word) or q[5]=="base" or q[6:8]!=(old,"derivative_working_only"):
                raise ValueError("not a development derivative in the exact archive")
            meta=json.loads(q[8]);gloss=meta["gloss"]
            if meta["source_status"]!="confirmed" or gloss not in s["glosses"]:raise ValueError("archival gloss drift")
            rows.append(dict(scope=i,family=f,language="ru",word=word,lexeme=q[3],sense=q[4],role=q[5],old_model=old,base_status=q[7],gloss=gloss,
                documented_model=f"stage643:model:{fac}:ru:{key}",documented_first_component=component,development_only=True,
                authority="exact_confirmed_archive_scope",frequency_F=None,decision_reason=why,
                source=dict(publisher=urls[0],related_publishers=list(urls[1:]),donor_lookup_hint=list(hint),Latin_edition=LS_URL,
                    Latin_sha256=LS,entry=record_node(head),earlier=[record_node(t) for t in before],
                    native_edition_sha256=RU,line=li,slot=slot,raw_sha256=hash0)))
    proof=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,triage_input_sha256=TRIAGE,records=rows,bindings=len(rows),
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,
        applied_to_experimental_registry=False,protected_scores_accessed=False)
    out.write_text(json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(len(rows))
if __name__=="__main__":
    arg=ArgumentParser(description=__doc__)
    for n in ("work","base","triage","blockers","native","source","out"):arg.add_argument("--"+n,type=Path,required=True)
    run(**vars(arg.parse_args()))
