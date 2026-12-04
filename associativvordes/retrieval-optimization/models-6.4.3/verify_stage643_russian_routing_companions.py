"""Reproduce the exact Russian companion scopes from scholarly editorial evidence."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import gzip, json, sqlite3, subprocess, re
from inventory_model_frequency_scopes import digest
from reopen_classical_model_chains import E,H,LS_URL
from load_stage643_reviewed_model_batches import EXCLUSIONS
from verify_stage643_short_russian_first_models import HEAD,BASE,BLOCKERS,LS,RU,read_gz

P={
"12558":("vert","диверсификация","noun","n14551","prefix:away:dis","https://imwerden.de/pdf/novye_slova_i_znacheniya_slovar_1984__ocr.pdf#page=199",
     ("https://www.cnrtl.fr/etymologie/diversifier","https://www.cnrtl.fr/definition/divers"), 
     "The Academy dictionary confirms the economic diversification noun, not the verb, and traces it to Late Latin diversificatio. The same formed diversus is traced by TLFi to divertere; its dī- (dis-) on verto precedes further compounding and nominalization."),
"12293":("tribu","дистрибутивный","adj","n14486","prefix:separation:dis","https://gramota.ru/spravka/vopros/294171",
     ("https://old.bigenc.ru/linguistics/text/1959364","https://rus-yaz.niv.ru/doc/dictionary/linguistic-encyclopedic/articles/406/distributivnyj-analiz.htm"),
     "Gramota identifies the exact Russian linguistic adjective and its French lineage, not the newer English commercial noun. The linguistic encyclopedia defines the precise distribution-based method and traces the expression to Latin distribuere. Earlier dīs- on tribuere predates the French and Russian adjectival morphology."),
}
GRAMOTA="2b0d1b747110610fba155ab5f18a87892c898bc0672eae81635588a771ea85d3"
NSZ="e559fa2eef5243926e78a68d7e41bd97b8d63efd9437cd6434ce11b251346d09"
HEAD12558="da497d3900000242b38dd6c3881cb6a51bbb90b7cd55635cfd153c2a2d122d3f"
GLOSS12293="лингв. основывающийся на исследовании дистрибуции языковых единиц"
GLOSS12558="экон. увеличение ассортимента производимых товаров, типов производства, направлений инвестиций и других видов деятельности"
def run(work,base,blockers,native,source,gramota,nsz,out):
    inputs=tuple(map(digest,(base,native,source,gramota,nsz)))
    if inputs!=(BASE,RU,LS,GRAMOTA,NSZ):raise ValueError("archive or documentary input pin mismatch")
    s=gramota.read_text()
    if not all(t in s for t in ("Дистрибуция, дистрибутивный","лингвистические термины","Их источник – французский язык.")):
        raise ValueError("linguistic borrowing evidence not preserved")
    excerpt=subprocess.check_output(["pdftotext","-f","199","-l","199",str(nsz),"-"]).decode()
    flat=re.sub(r"\s+","",excerpt.casefold())
    if not all(t in flat for t in ("диверсификация,и,ж.","многоотраслевогохарактера","позднелат.","изменение,разнообразие")):
        raise ValueError("the economic academic head and explanatory source were lost")
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if i==234126:break
    j=json.loads(b)
    if (sha256(b).hexdigest(),j["word"],j["lang_code"],j["pos"],j["senses"][0]["glosses"])!=(HEAD12558,"диверсификация","ru","noun",["diversification (act of diversifying)"]):
        raise ValueError("native source identity drift")
    need={f"et11:membership:{k}" for k in P}
    pending={s:g["old_model"] for g in read_gz(blockers,BLOCKERS) if g["language"]=="ru"
       and g["first_actual_blocker"]=="earliest_model_documentation_needed" for s in g["scopes_awaiting_current_formative_proof"] if s in need}
    excluded=set()
    for n in EXCLUSIONS:
        with gzip.open(work/n,"rt") as f:
            excluded.update((q["language"],q["word"].casefold()) for q in map(json.loads,f))
    nodes={b[1].decode():b[0] for b in E.finditer(source.read_bytes()) if b[1] in (b"n14551",b"n14486")}
    if b'key="diverto"' not in nodes["n14551"] or b'key="distribuo"' not in nodes["n14486"]:
        raise ValueError("Latin formation identity drift")
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i in sorted(need):
            k=i.rsplit(":",1)[1]
            fa,w,pos,node,model,url,related,why=P[k];family=f"et11:family:{fa}"
            q=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not q or q[:3]!=(family,"ru",w) or q[5]=="base" or q[6:8]!=(pending[i],"derivative_working_only") or ("ru",w.casefold()) in excluded:
                raise ValueError("not a current admitted development scope")
            exp=GLOSS12293 if k=="12293" else GLOSS12558
            meta=json.loads(q[8])
            if meta["source_status"]!="confirmed" or meta["gloss"]!=exp:
                raise ValueError("archival scope drift")
            l=nodes[node]
            source_row=dict(publisher=url,part_of_speech=pos,related_publishers=list(related),edition_sha256=GRAMOTA if k=="12293" else NSZ,
                Latin_edition=LS_URL,Latin_sha256=LS,entry=dict(node=node,head=H.search(l)[1].decode(),sha256=sha256(l).hexdigest()),
                exact_sense_link="editorial Russian linguistic definition and Gramota's lexical identification" if k=="12293" else "academy dictionary disambiguates the economic readings while the pinned native article supplies the head")
            if k=="12558":source_row.update(native_edition_sha256=RU,line=234126,slot=0,raw_sha256=HEAD12558)
            rows.append(dict(scope=i,family=family,language="ru",word=w,lexeme=q[3],sense=q[4],role=q[5],old_model=q[6],
                base_status=q[7],gloss=exp,documented_model=f"stage643:model:{fa}:ru:{model}",documented_first_component="dis-",
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,decision_reason=why,source=source_row))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,records=rows,bindings=len(rows),production_changed=False,
        global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False,protected_scores_accessed=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(rows))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","blockers","native","source","gramota","nsz","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
