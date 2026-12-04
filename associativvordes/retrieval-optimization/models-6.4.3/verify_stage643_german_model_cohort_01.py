"""Reproduce the exact recipient scopes from publisher-reviewed German route candidates."""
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
MED_PIN="dd3adf622ec4da64cf5fcfd282e971c13ddb1a982c11a48a38527363ba466d74"
NATIVE={"de":"e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520"}
LATIN={
 "n40592":("rē^-clāmo",b"to cry out against"), 
 "n44639":("sōlĭtārĭus",b"<etym>solus</etym>"),
 "n27193":("lūmen",b"from the root luc"),
}
CASES={
 "2736":("clam","reklamieren","verb",203764,0,"to complain (about something purchased)","bfcab518f2d29d07226bfbe04d7209f02f8234879e189d117dc3c880c9f4d0f2",
  ("la","reclāmō","no_exact_head"),("n40592",),"prefix:back:re","re-","https://www.duden.de/rechtschreibung/reklamieren",
  "Duden confirms the complaint about a defective purchase and gives re- + clamare. The supplement has French mediation, but both routes preserve the same earlier Latin re- branch. The Lewis–Short source spells the entry re-clamo, pinned independently by node ID rather than treating the old unresolved lookup as negative evidence."),
 "10776":("sol","solitär","adj",255045,0,"solitary","a9d761f31785e71b769687b58751ab26f1a2003435e53480de2801d63ad6915e",
  ("fr","solitaire","not_latin_source"),("n44639",),"latin-pivot:solitarius","solitarius_adjective_of_solus","https://www.duden.de/rechtschreibung/solitaer",
  "The lowercase adjective expressing living individually has the French solitaire donor; Duden and Lewis–Short independently specify Latin solitarius from solus. The capitalized Solitär nouns are outside this scope."),
 "6726":("lumin","Lumineszenz","noun",112207,0,"luminescence","2844c41e523e9127827de51580decad5b05d06dd4119ba7aa4c27f386f95cfa9",
  ("la","lumen","unique_documentary_head"),("n27193",),"technical-suffix:state:-escenz","-escenz","https://www.merriam-webster.com/dictionary/luminescence",
  "Merriam-Webster directly specifies German Luminescenz from Latin lumin- plus German -escenz and cites Wiedemann 1888 p. 447. That German primary coinage predates the 1889 English first attestation and corrects the reversed borrowing suggested by the supplement. Duden confirms the scientific term in German."),
}
def run(base,blockers,routes,source,de,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:
        raise ValueError("archive or Latin source changed")
    blocked=set()
    for filename in EXCLUSIONS:
        with gzip.open(routes.with_name(filename),"rt",encoding="utf-8") as fh:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,fh))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={}
    for r in read_gz(blockers,BLOCKERS):
        pending=r["scopes_awaiting_current_formative_proof"]
        if r["first_actual_blocker"]=="earliest_model_documentation_needed" and len(pending)==1 and pending[0] in targets:
            pools[pending[0]]=r["old_model"]
    rts={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in targets}
    if digest(de)!=NATIVE["de"]:
        raise ValueError("recipient edition changed")
    need={q[3] for q in CASES.values()}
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
            fa,word,pos,line,slot,gloss,d,donor,ancestors,suffix,component,url,why=q
            i=f"et11:membership:{ident}";f=f"et11:family:{fa}";g=rts[i]
            expected_lane=donor[2]
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"],g["route"])!=(expected_lane,"de",f,pools[i],list(donor[:2]))
                or ("de",word.casefold()) in blocked):
                raise ValueError("not a pending exact non-excluded German route")
            row=found[line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,"de",pos) or gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):
                raise ValueError("recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,"de",word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:
                raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language="de",word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{fa}:de:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,additional_publisher="https://www.duden.de/rechtschreibung/Lumineszenz" if ident=="6726" else None,
                primary_coinage="https://doi.org/10.1002/andp.18882700703" if ident=="6726" else None,
                route=g["route"],Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=[dict(node=n,head=LATIN[n][0],hash=sha256(latin[n]).hexdigest()) for n in ancestors],
                native_edition_sha256=NATIVE["de"],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,
        bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False,
        withheld={"841":"Sensation etymological authorities do not uniformly specify the ancestry of late Latin sensatio; Pfeifer supplies sensatus/sensus while TLFi gives direct formation on the ordinary supine of sentire. Exact first derivational point is not bound."})
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","de","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
