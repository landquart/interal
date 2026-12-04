"""Rebind exact sole-blocker French development readings to reviewed original dictionaries."""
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
ROUTES="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
FR="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
ACA="https://www.dictionnaire-academie.fr/article/"
TLFI="https://www.cnrtl.fr/etymologie/"
USITO="https://usito.usherbrooke.ca/d%C3%A9finitions/"
LATIN={
 "n24154":("inter",b"in the midst"),
 "n4453":("audĭo",b"to hear"),
 "n29348":("mōbĭlis",b"<etym>for movibilis, from moveo</etym>"),
 "n32239":("ŏcŭlus",b"eye"),
 "n23620":("ĭn-ŏcŭlo",b"to ingraft an eye"),
 "n26487":("lībertus",b"<etym>= liberatus, from libero</etym>"),
 "n37762":("prae-mŏnĕo",b"to forewarn"),
 "n47459":("tangĭbĭlis",b"<etym>tango</etym>"),
}
# Exact archive ID -> lemma / family / POS / literal line / article hash /
# gloss / key / component / historical witness / editorial sources / analysis.
CASES={
 "778":("automobile","mov","adj",2528,"4cbdc117b03780599dc9a1ca3917a4cbf91a4b9fddf9c9346341677a831c08b6","automotive","latin-pivot:movibilis","-bilis","n29348",[TLFI+"automobile",TLFI+"mobile"],
        "The French adjectival reading is auto- plus preexisting mobile. The first inherited branch of mov- is Latin mobilis for movibilis from moveo; auto- was applied only to the subsequent French adjective."),
 "11454":("intangible","tag","adj",7003,"ed090c174e34bf919c67e92ce7aec78477137134e818000d987b58015348c721","intangible","latin-pivot:tangibilis","-bilis","n47459",[TLFI+"intangible",TLFI+"tangible/adjectif"],
        "TLFi records French in- on tangible and the earlier Latin tangibilis on tangere. The first surviving formation is -bilis; this is not the independent Latin in- branch documented for intact."),
 "7720":("prémonitoire","mon","adj",166233,"ce1da82524da2ec25cd3134f7ce040a1e4bbfd0b2d7d686aa9392eb6bad9ec90","prophetic, premonitory","prefix:before:prae","prae-","n37762",[ACA+"A9P4061",ACA+"A9P4060"],
        "The Academy derives the adjective from Latin praemonitorius; its related warning noun locates the prae + monere branch, with the earlier forewarning verb attested by Lewis–Short. The earliest formative is prae-, not the later adjectival ending."),
 "687":("audiométrie","aud","noun",324674,"3170934dfc0c822e59ddba87f221daa78dc0f1351809f93bccd49942ddb60075","audiometry","native-compound:audiometre","metron:lexical_compound","n4453",[ACA+"A9A3126",ACA+"A9A3125"],
        "The Academy derives the assessment noun from audiomètre, itself audio- plus the Greek measure element. The hearing-related compound precedes French nominal variation; do not treat the terminal spelling metri(e) as a simple inherited Latin suffix."),
 "5341":("hétéronyme","hetero","adj",98126,"ff1999e8dd335f6fb9ccaa2e2ac7dc45c42c233fd7bbb4583ffbad51299ce98e","heteronymous","native-compound:onym","onoma:lexical_compound",None,[ACA+"A9_0176",ACA+"A9H0595"],
        "The Academy identifies the linguistic adjective as a nineteenth-century compound of Greek-derived hétéro- and -onyme. The archive's adjective does not refer to the distinct literary substantive denoting a pen name."),
 "153":("oculomoteur","ocul","adj",387978,"486053c0b3109b296a4753e97726aa2a2f6d069ceeb5391124e8981b78fc2503","oculomotor","native-compound:moteur","moteur:lexical_compound","n32239",["https://www.cnrtl.fr/definition/academie9/oculomoteur"],
        "The Academy separates the adjective about eye movement from its substantivised nerve name and gives oculo- from oculus plus moteur. The linking -o- is not a standalone lexical formative."),
 "146":("inoculer","ocul","verb",206564,"7054dbaf832d286897cef0a6d4d6df384b09aea740c9d82f3fa6545d6f4a54cf","to inoculate","prefix:direction:in","in-","n23620",[TLFI+"inoculer","https://www.cnrtl.fr/definition/inoculer"],
        "ATILF documents the French sense via English inoculate from Latin inoculare, associated with budding/grafting and oculus. The documented Latin in- plus ocular branch predates either recipient borrowing."),
 "384":("interligne","inter","noun",244413,"0abf16f5ac61a872442f8f0a97be36474019bf467322ef6a95c2e8e7ea272b2d","spacing","native-compound:ligne","ligne:lexical_compound","n24154",[USITO+"interligne",ACA+"A9I1705",ACA+"A9I1637"],
        "Usito identifies French inter- plus ligne; the Academy identifies the spacing reading and distinguishes the later typographic device. Relative to root inter, ligne is the lexical formative, not an alternative inter-/intra- rule."),
 "5401":("homophone","homo","adj",591,"10fde6362b06750eb8e3f680608fa676ef7d14e4a804ed38476ca7f824d0e04b","homophonous","greek-pivot:homophonos","φωνή:lexical_compound",None,[TLFI+"homophone","https://www.cnrtl.fr/definition/homophone"],
        "ATILF dates the linguistic adjective separately from the later noun and derives it from Ancient Greek homophonos. Its inherited sound-member was already present in Greek; this is the same historical first-formation pattern as the separately reviewed Russian companion, not a transfer of an archive sense."),
 "6034":("libertin","liber","noun",202085,"fb57eb7e61d15dd16fd222e12b7cd21d20fa3f2ca84a5b5b4039b2bde98b2266","libertine","latin-pivot:libero","-are:denominal_verb","n26487",[TLFI+"libertin","https://www.cnrtl.fr/definition/libertin"],
        "TLFi records the modern semantic development inside the old liberty branch and the recipient route through libertinus and libertus. Lewis–Short explicitly associates libertus with liberatus from libero, so the first branch from liber is the denominal verb, not the later -tin sequence."),
 "382":("interculturel","inter","adj",101043,"c8ef55f73524f6efd4e16fac960dd178bce9e4b3533ba86c6ed51a8720a63763","intercultural","native-compound:culturel","culturel:lexical_compound","n24154",[USITO+"interculturel",ACA+"A9I1637"],
        "Usito documents the compound of inter- with culturel and the interaction-between-cultures reading. Relative to the archived family inter, culturel is the lexical formative; ligne and the old Latin ced-/vall- compounds are distinct."),
 "5342":("hétérozygote","hetero","noun",94314,"5a5808b4673e2c0968a28b71448304cdb27389dc1f4f16a8d41dd43de45773a7","heterozygote (a diploid individual that has different alleles at one or more genetic loci)","native-compound:zygote","zygote:lexical_compound",None,[ACA+"A9H0623",ACA+"A9H0595"],
        "The Academy identifies hétéro- plus zygote and explicitly gives the substantivised organism reading. Its separate twin reading is not selected. Substantivisation follows the genetic compound and does not erase its first formative."),
}

def run(base,blockers,routes,source,fr,out):
    if (digest(base),digest(source),digest(fr))!=(DB_PIN,LS_PIN,FR):
        raise ValueError("fixed evidence editions changed")
    targets={f"et11:membership:{k}" for k in CASES}
    w=routes.parent
    blocked=set()
    for name in EXCLUSIONS:
        with gzip.open(w/name,"rt",encoding="utf-8") as f:
            blocked.update((a["language"],a["word"].casefold()) for a in map(json.loads,f))
    for name in ("stage643-french-editorial-models-01.json","stage643-french-editorial-models-02.json"):
        if targets & {r["scope"] for r in json.loads((w/name).read_bytes())["records"]}:
            raise ValueError("already documented scope")
    pools={}
    for b in read_gz(blockers,BLOCKERS):
        p=b["scopes_awaiting_current_formative_proof"]
        if b["first_actual_blocker"]=="earliest_model_documentation_needed" and len(p)==1 and p[0] in targets:
            pools[p[0]]=b["old_model"]
    rts={t["scope"]:(r,t) for r in read_gz(routes,ROUTES) if not r["contains_uninspected_non_development_scope"]
         for t in r["pending_development_readings"] if t["scope"] in targets}
    if set(pools)!=targets or set(rts)!=targets:raise ValueError("scope no longer best eligible development work")
    numbers={q[3] for q in CASES.values()}
    native={}
    with gzip.open(fr,"rb") as f:
        for i,b in enumerate(f,1):
            if i in numbers:native[i]=b
            if len(native)==len(numbers):break
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,(head,needle) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or needle not in b:raise ValueError("Latin documentary anchor changed: "+node)
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for ident,q in sorted(CASES.items(),key=lambda x:int(x[0])):
            word,short,pos,line,h,gloss,key,comp,node,urls,why=q
            family=f"et11:family:{short}"; i=f"et11:membership:{ident}"; g,t=rts[i]
            exact=[FR,line,h,0]
            if ((g["language"],g["family"],g["archival_group"],t["word"],t["archival_POS"])!=("fr",family,pools[i],word,pos)
                or t["exact_literal_slots"]!=[exact] or ("fr",word.casefold()) in blocked):
                raise ValueError("not a pending exact non-excluded French route")
            raw=native[line];n=json.loads(raw);s=n["senses"][0]
            if sha256(raw).hexdigest()!=h or (n["word"],n["lang_code"],n["pos"])!=(word,"fr",pos) or s.get("glosses")!=[gloss] or s.get("form_of") or s.get("alt_of"):
                raise ValueError("recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(family,"fr",word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:raise ValueError("archive sense drift")
            source_rec=dict(publisher=urls[0],editorial_witnesses=urls,historical_search_locators=t["explicit_donor_lookup_hints"],
                native_edition_sha256=FR,line=line,slot=0,raw_sha256=h)
            if node: source_rec.update(Latin_edition=LS_URL,Latin_sha256=LS_PIN,earlier=dict(node=node,head=LATIN[node][0],hash=sha256(latin[node]).hexdigest()))
            output.append(dict(scope=i,family=family,language="fr",word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{short}:fr:{key}",documented_first_component=comp,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,source=source_rec,decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTES,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","fr","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
