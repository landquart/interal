"""Reproduce the exact recipient scopes from publisher-reviewed Romance route candidates."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="76a9ef098f39baed199374014bc641257e1a43b0"
BLOCKERS="0e6ecc1bfda06c96505c2da8fbee5569f768afab25b2f69e11d8a7a6a56558e4"
NATIVE={"en":"4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"}
LATIN={
 "n35702":("per-vĕnĭo",b"per-v"),
 "n39196":("prō-vĕnĭo",b"to come forth"),
 "n8464":("cīvis",b"a citizen"),
 "n14747":("dormĭo","ītum, 4".encode()),
 "n41613":("rĕ-vŏco",b"To call back"),
 "n15257":("ef-flŭo",b"run out"),
 "n14754":("dormītōrĭus",b">subst.</hi>"),
 "n22082":("impugno",b"<etym>in-pugno</etym>"),
}
CASES= {'1005': ('en', 'et11:family:ven', 'parvenu', 'noun', 31279, 0, 'A person who has risen, climbed up, or has been promoted to a higher social class, especially through acquisition of wealth, privileges, or political authority but has not gained social acceptance by those within that new class.', '06f2e54b43cd020d1d177cb1c37d39fce98f59579b6956e8e1b007d3728c4477', 'fr', 'parvenu', 'n35702', 'prefix:through:per', 'per-', 'https://www.merriam-webster.com/dictionary/parvenu', '', 'The social climber noun is borrowed from the French substantivized participle of parvenir. Latin per-venire first creates the lexical arrival branch.'), '1007': ('en', 'et11:family:ven', 'provenance', 'noun', 6331, 0, 'Place or source of origin.', '80c77b6264d905a978acdc990abc8b5038a1c88054ee16172454bd4a945c4352', 'fr', 'provenance', 'n39196', 'prefix:forward:pro', 'pro-', 'https://www.merriam-webster.com/dictionary/provenance', '', 'The exact origin noun derives through French provenir from Latin pro-venire. Its French nominalization is later than the pro- branch.'), '12677': ('en', 'et11:family:voc', 'revoke', 'verb', 51557, 0, 'To cancel or invalidate by withdrawing or reversing.', 'b9bdbb078108ee10d9fa837ecd38c85c719d0ce92ba6c77a0b01576df318b689', 'frm', 'révoquer', 'n41613', 'prefix:back:re', 're-', 'https://www.merriam-webster.com/dictionary/revoke', '', 'The withdrawal or invalidation verb is attested through Anglo-French revocer or revoquer and Latin re-vocare. The back sense of re- precedes the borrowing.'), '2699': ('es', 'et11:family:civ', 'civismo', 'noun', 132822, 0, 'civility', '803e9d751ce0620862b3b33c4ddd12e6b23ce35e49c8dff1f1c0f87e2acf5a5f', 'fr', 'civisme', 'n8464', 'historical-fr-suffix:quality:-isme', '-isme', 'https://dle.rae.es/civismo', 'https://www.cnrtl.fr/etymologie/civisme', 'RAE independently records the civility reading and French borrowing; RAE and TLFi specify French -isme on Latin civis, not a local derivative of cívico.'), '3872': ('en', 'et11:family:dorm', 'dormer', 'noun', 53783, 0, 'A room-like, roofed projection from a sloping roof.', 'dc469195310ff87bef40e820044ad638f1cc2fe0d51672c3906af7cff25d903c', 'frm', 'dormoir', 'n14754', 'latin-pivot:dormitorius', '-torius', 'https://www.merriam-webster.com/dictionary/dormer', 'https://www.cnrtl.fr/definition/dortoir', 'Merriam-Webster distinctly gives the roof projection and Middle French dormeor sleeping room after dormitorium. The Latin sleeping-place noun is the substantivized dormitorius entry, so the existing English dormitory model applies. The TLFi cognate dortoir independently anchors the Latin sleeping-place noun.'), '3873': ('en', 'et11:family:dorm', 'dormitive', 'adj', 364414, 0, 'Causing sleep.', 'fe1ae843d4bee22e83ff2a52d8785e911bd1e1aa015ca2fcb83e8e370bf56c02', 'fr', 'dormitif', 'n14747', 'historical-fr-suffix:adjectival:-if', '-if', 'https://www.merriam-webster.com/dictionary/dormitive', 'https://www.cnrtl.fr/definition/dormitif', 'Merriam-Webster attests the sleep-inducing adjective through French dormitif. TLFi traces -if on the ordinary Latin supine dormitum; the inflectional supine is not a competing first lexical formation.'), '4343': ('en', 'et11:family:flu', 'effluent', 'adj', 75344, 0, 'Flowing out; outflowing.', '294c766aba89d801779022ad1236a23ac77edb129ffdc5cff66152aa1aa2b32e', 'fr', 'effluent', 'n15257', 'prefix:out:ex', 'ex-', 'https://www.merriam-webster.com/dictionary/effluent', '', 'The archived flowing-out adjective, not a waste noun, comes from the participle of effluere. Direct and French-mediated routes both have first Latin ex- (assimilated ef-) on fluere.'), '9560': ('en', 'et11:family:pugn', 'impugn', 'verb', 42215, 0, 'To assault, attack.', 'ee5de555c1c87f957a5354280e046279565c55070d7eacf81dacc17acdbc1bbf', 'frm', 'impugner', 'n22082', 'prefix:against:in', 'in-', 'https://www.merriam-webster.com/dictionary/impugn', '', 'Merriam-Webster expressly documents the obsolete physical-attack reading through Anglo-French empugner and Latin in-pugnare. This is the physical reading, not the current figurative challenge meaning, and the directional prefix is assimilated im-.')}

def run(base,blockers,routes,source,en,es,out):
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
    for l,path in (("en",en),("es",es)):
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
            la,f,word,pos,line,slot,gloss,d,donor,term,ancestor,suffix,component,url,other,why=q
            i=f"et11:membership:{id}";g=rts[i]
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"],g["route"])!=("not_latin_source",la,f,pools[i],[donor,term])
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
                source=dict(publisher=url,donor_publisher=other or None,Romance_locator=g["route"],Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=dict(node=ancestor,head=LATIN[ancestor][0],hash=sha256(latin[ancestor]).hexdigest()),
                native_edition_sha256=NATIVE[la],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","en","es","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
