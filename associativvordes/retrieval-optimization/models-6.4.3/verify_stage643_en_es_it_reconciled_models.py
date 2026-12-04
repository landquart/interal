"""Reconcile pinned national readings and first formations; do not allocate frequencies."""
import argparse, gzip, hashlib, json, sqlite3
from pathlib import Path

BASE_PIN="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
LANE_PIN="8ccbdedfd0ba4180698ee0313d412c898ea01bdd089155733cba454f95527c60"
HEAD="22f6ca9f42f0aa767d9aa996abe39d841bfc007f"
PINS={2:"1772e60a67b38091d3edbe51dae0fa09bbcd328a40cac013d1525b997fec8d1d",
      4:"5a2fd916dc687e7dfe3551bbf151ca809bee2871c7ef75ad3fce187a1baccf77"}
# First formative retained in each recipient; later participles, nouns and verbs do not outrank it.
RULES={
 "9133":("con-","prefix:together:con","n9647","componere antedates componentem; participial formation follows the inherited compound."),
 "9134":("con-","prefix:together:con","n9647","The add-together reading continues Latin componere through French rather than a new English prefixed verb."),
 "9137":("ex-","prefix:out:ex","n17092","French exposer continues the out/in-view branch of the prefixed Latin exponere."),
 "9142":("pro-","prefix:forward:pro","n38930","The put-forward reading continues Latin proponere through French."),
 "9149":("ob-","prefix:against:ob","n32806","The opposed party noun continues a participial formation already based on opponere."),
 "2706":("civilis (-ilis)","latin-pivot:civilis","n8460","Nominal -azione belongs to the later civilizzare branch; civilis is already a derivative of civis."),
 "2707":("civilis (-ilis)","latin-pivot:civilis","n8460","The later -izzare verb inherits the already derived civilis branch."),
 "7731":("ad-","prefix:direction:ad","n913","Treccani derives ammonire from admonere, ad + monere directed to the recipient of the warning."),
 "7737":("ad-","prefix:direction:ad","n913","Treccani derives the action noun from ammonire; nominal -mento follows the historical ad- branch."),
 "10565":("sequela (-ela)","latin-pivot:sequela","n43811","RAE's generic consequence reading comes from Latin sequela, independently formed from sequi."),
}

def sha(x):return hashlib.sha256(x).hexdigest()

def verify(root,base,blocked,out):
    with base.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=BASE_PIN: raise ValueError("archive changed")
    raw=gzip.decompress(blocked.read_bytes())
    if sha(raw)!=LANE_PIN:raise ValueError("archival blocker snapshot changed")
    pending={i:g["old_model"] for g in map(json.loads,raw.splitlines()) for i in g["scopes_awaiting_current_formative_proof"]}
    result=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for stream,pin in PINS.items():
            raw=(root/f"eight-stream-{stream}-source-pinned-model-packet.json").read_bytes()
            if sha(raw)!=pin:raise ValueError("documentary digest changed")
            packet=json.loads(raw)
            if packet["parent_sha"]!=HEAD or packet["production_changed"]:raise ValueError("packet base changed")
            for r in packet["records"]:
                i=r["scope"];rule=RULES.get(i.split(":")[-1])
                if rule is None:continue
                first,suffix,node,why=rule
                if r["first_component_lead"]!=first or r["classical_locus"][0]!=node or not r["development_only"]:
                    raise ValueError("earliest formative drift")
                q=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
                if not q or q[:5]!=tuple(r[k] for k in ("family","language","word","lexeme","sense")) or q[5]=="base" or q[6]!=pending.get(i) or q[7]!="derivative_working_only":
                    raise ValueError("not a pending exact lexical identity")
                a=json.loads(q[8])
                if a["source_status"]!="confirmed" or a["gloss"]!=r["archived_gloss"]:
                    raise ValueError("archive gloss drift")
                key="stage643:model:"+r["family"].split(":")[-1]+":"+r["language"]+":"+suffix
                result.append({**r,"old_model":q[6],"documented_model":key,"documented_first_component":
                    {"civilis (-ilis)":"-ilis","sequela (-ela)":"-ela"}.get(first,first),"decision_reason":why,"frequency_F":None})
    if len({r["scope"] for r in result})!=len(RULES):raise ValueError("scope loss")
    receipt=dict(head=HEAD,base_sha256=BASE_PIN,archival_blocker_input_sha256=LANE_PIN,packet_pins=PINS,
        bindings=len(result),records=sorted(result,key=lambda r:r["scope"]),frequency_changed=False,membership_changed=False,
        production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False,
        intentionally_unbound=["et11:membership:2570","et11:membership:9136","et11:membership:9139"])
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(result))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("root","base","blocked","out"):p.add_argument("--"+n,type=Path,required=True)
    verify(**vars(p.parse_args()))
