"""Rebind exact current-blocker French development readings to reviewed original dictionaries."""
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
ROUTES="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
FR="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
ACA="https://www.dictionnaire-academie.fr/article/"
TLFI="https://www.cnrtl.fr/etymologie/"
USITO="https://usito.usherbrooke.ca/d%C3%A9finitions/"
LATIN={
 "n10877":("con-trăho",b"together"),
 "n42285":("sal",b"salt"),
 "n40667":("rectus",b"from rego"),
 "n16182":("erro",b"<etym>1. erro</etym>"),
 "n16183":("errōnĕus",b"<etym>id.</etym>"),
 "n29380":("mŏdĭfĭco",b"modusfacio"),
 "n19801":("grădus",b"gradior"),
 "n24446":("inter-rumpo",b"rumpere"),
 "n44223":("signĭfĭco",b"signum"),
 "n19903":("grātĭfĭcor",b"gratus"),
 "n32806":("oppōno",b"obp-"),
 "n9325":("com-mĕmŏro",b"call to mind"),
}
# Scope -> exact article, publication-backed first formative, no frequency.
CASES={
 "12172":("contrat","trah","noun",23262,"af87a9abd25f0329aae831ce97839fb0f2f753151488389a8b8a9a1d111760e3","contract","prefix:together:con","con-","n10877",[TLFI+"contrat",TLFI+"contracter"],"TLFi links the legal noun through Late Latin contractus to contrahere. Classical con-traho already combines the joint-direction prefix with trahere; the legal French noun ending is later."),
 "12181":("contractuel","trah","adj",239400,"233fafdecbdf4af340d1005d05e6be8cb4456c7d34091b5ba71bd8d5125a6b2e","contractual","prefix:together:con","con-","n10877",[ACA+"A9C3872",TLFI+"contrat"],"The Academy identifies the learned adjective as a derivative of legal Latin contractus; TLFi confirms the earlier con-trahere branch. This does not classify the substantivised employment sense."),
 "10140":("salin","sal","adj",25608,"a2397898d82f3b96af542e92002c2d8108f5568bd0f51cf4b175dfb3ddd3129b","saline","native-suffix:quality:-in","-in","n42285",[USITO+"salin",ACA+"A9S0251"],"Usito identifies the salt adjective as a formation from Latin sal, salis and -in. The Academy distinguishes it from the homographic saltworks noun. Classify the exact adjective without extending the decision to either noun or a production frequency."),
 "10141":("salinité","sal","noun",261181,"5317653c1fb7a7f025523ff191c44e097fedbb0ebedc9509f8c28c9a9a0f0b12","salinity, saltiness","native-suffix:quality:-in","-in","n42285",[TLFI+"salinit%C3%A9",USITO+"salin"],"TLFi gives salin plus -ité. The exact salt-concentration noun therefore belongs to the earlier -in adjectival branch; -ité is later."),
 "9968":("rectifier","reg","verb",10204,"273b9f326b7b67af7ba033910b1be87843561545718d9888c4ef13c73aebdd46","to rectify","latin-pivot:rectifico","-fic-:lexical_compound","n40667",[TLFI+"rectifier"],"TLFi documents the correcting verb via Latin rectificare from rectus. The pinned Latin rectus is the inherited participle of rego; the separate lexical compound rectificare is the first derivational model, not the French slang homonym."),
 "9969":("rectification","reg","noun",17784,"8eaddc91188bfd72c44cca55ac1598b6ccc70732c87b9ff051beed7634aa9109","rectification","latin-pivot:rectifico","-fic-:lexical_compound","n40667",[TLFI+"rectification",TLFI+"rectifier"],"TLFi has Late Latin rectificatio from rectificare. The action noun keeps the earlier rectificare model; the action nominal ending occurs on the existing compound."),
 "3947":("erroné","err","adj",140780,"06df52b1ff547431d772180c1e14a837495bc73060b99312d7003e296bc5dc37","wrong; erroneous","latin-pivot:erron","-on-:agent_noun","n16182",[TLFI+"erron%C3%A9",ACA+"A9E2510"],"TLFi traces the French false adjective to Latin erroneus. The neighbouring Latin entries trace erroneus to erro, erronis (wanderer), separately derived from errare. The earliest family branch is the agent noun in -on-, not the later adjectival ending."),
 "3950":("erronément","err","adv",140779,"fe3c9fb138d97e5e756751a2c66654cba5a50e428b0aaa1a4eccb6ac3a8d80ef","wrongly; incorrectly; erroneously","latin-pivot:erron","-on-:agent_noun","n16182",[USITO+"erron%C3%A9ment",TLFI+"erron%C3%A9"],"Usito records the adverb from erroné plus -ment. The earlier Latin agent noun erro, erronis is retained as first formation via erroneus; no merged part of speech or frequency."),
 "7651":("modifier","mod","verb",6817,"51efd67166108de4151c31375c68b381de170cbd7433126a51969089ac14b74c","to change, modify","latin-pivot:modifico","-fic-:lexical_compound","n29380",[TLFI+"modifier"],"TLFi documents borrowing of modificare with subsequent French -fier spelling. Lewis–Short explicitly separates modus and facio in the earlier compound."),
 "4964":("graduel","grad","adj",164416,"a79e27e9ee14bedb44b9cf0689f77adcdf9f7e5cfdb1030e7c076fc4449d8c71","gradual","latin-pivot:gradalis","-alis","n19801",[TLFI+"graduel"],"The exact adjective, not the liturgical book noun, is from Medieval Latin gradualis, an alteration of the earlier adjective gradalis from gradus. Its adjective-forming suffix predates later transparent analogies."),
 "400":("interrompre","inter","verb",16185,"655b48be84a91cb935b93d10d0484c32973a1b9b69415f51b70dc8a6ae453941","to interrupt","latin-pivot:interrumpo","rumpere:lexical_compound","n24446",[TLFI+"interrompre"],"TLFi documents the French normalization/reborrowing to Latin interrumpere after historical entre- spellings. Relative to inter, rumpere is the compound partner; this is not the independent rumpere-family rule or an intra/intro reassignment."),
 "10658":("signifier","sign","verb",9668,"7f88849f51446fd3d3190e1aa410074acc6dff96cc90c2026edaa01e16c296aa","to signify, mean","latin-pivot:significo","-fic-:lexical_compound","n44223",[TLFI+"signifier"],"TLFi confirms the exact meaning/indication sense and Latin signum plus facere before French borrowing. The older legal notification sense is not added to the packet."),
 "5209":("gratifier","grat","verb",100378,"ea8f4540393a6862e4c6e420ea7b75cef6fec17382b0b2b9efcaa01ff80bceaa","to gratify","latin-pivot:gratifico","-fic-:lexical_compound","n19903",[ACA+"A9G1297"],"The Academy identifies Latin gratificari from gratus plus facere. Lewis–Short attests the Latin compound, before the French -fier adaptation."),
 "9173":("opposer","pon","verb",26811,"315eb8ebacb9a0b3c46e1497316330e74ac67eb25c94f75920822a63480f8ec5","to oppose","prefix:against:ob","ob-","n32806",[TLFI+"opposer"],"The specific oppose reading is a French adaptation of Latin opponere; the documented historical obp- variant confirms the prior ob- against branch. This is a formation decision on existing admitted membership only."),
 "6962":("commémorer","memor","verb",87598,"027bc38a958ba41913f2971cddf8c4e70a16eab08b0e6bdb616bf623db3db20d","to commemorate","latin-pivot:memoro","-are:denominal_verb","n9325",[ACA+"A9C3103"],"The Academy records the precise French remembrance/commemoration borrowing from commemorare. The documented Latin compound's independent memoro verb predates doubled com-."),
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
    for name in ("stage643-french-editorial-models-01.json","stage643-french-editorial-models-02.json","stage643-french-editorial-models-03.json"):
        if targets & {r["scope"] for r in json.loads((w/name).read_bytes())["records"]}:
            raise ValueError("already documented scope")
    pools={}
    for b in read_gz(blockers,BLOCKERS):
        p=b["scopes_awaiting_current_formative_proof"]
        if b["first_actual_blocker"]=="earliest_model_documentation_needed":
            pools.update({i:b["old_model"] for i in p if i in targets})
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
