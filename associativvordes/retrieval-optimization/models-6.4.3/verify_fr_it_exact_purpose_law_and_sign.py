"""Attest distinct French and Italian readings against pinned editorial and Latin sources."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="fr-it-exact-purpose-law-and-sign-readings"
CN="https://www.cnrtl.fr/definition/"
IT="https://www.treccani.it/vocabolario/"
CASES={
 "5790":("jur","it","ingiuria","noun",0,"injury, injustice, wrong",
  ("ingiuria-treccani.html","d468d9e7a302a1f34ff9e315f936e762d06c86a2b203e64d7945a91ce3c4973b",
   IT+"ingiuria/",("iniuria, der. dell’agg. iniurius","ius iuris","violazione delle norme giuridiche")),
  ("n23517","n23522"),"in-","prefix:negative:in",
  "The original Italian wrong or violation of rights follows the earlier negative formation in-jus. That does not select the later separate insult sense."),
 "3355":("cur","fr","curable","adj",0,"curable",
  ("curable-cnrtl.html","3c378f8f0b57486ad935e965298a9667eebd8c152ac78857d255c2aabe9ab327",
   CN+"curable",("curabilis","qui peut être guéri")),
  ("n11979","n12025"),"-are:denominal_verb","latin-pivot:curo",
  "The French adjective 'capable of being cured' continues the matching Latin adjective from curo, itself derived from cura. The fear-related Latin sense is not used."),
 "12777":("vol","fr","volontaire","adj",0,"voluntary, deliberate",
  ("volontaire-cnrtl.html","c822d80130d5e94e0eed88ac560a3523b90be8752266b0a9e182360505b30a27",
   CN+"volontaire",("qui est délibéré","Empr. au lat. voluntarius")),
  ("n51336","n51337"),"voluntas_deverbal_will_noun","latin-pivot:voluntas",
  "The deliberate adjective uses the historical voluntarius branch, which continues voluntas from the verb volo, not the noun for a volunteer."),
 "9721":("quis","fr","question","noun",0,"question (interrogation by torture)",
  ("question-cnrtl.html","73e1eee88c99801085d73d4f98ab0674dbde023ff8f05faa054b909f98180152",
   CN+"question",("Question extraordinaire","Empr. au lat. quaestio","enquête, interrogatoire")),
  ("n39950","n39941"),"-tio","latin-pivot:quaestio",
  "The archived historical judicial noun has its own documented sense in French and Latin. Its first noun formation is quaestio from quaero; this does not bind current frequency for modern ordinary question."),
 "1281":("fac","fr","significatif","adj",0,"significant, important",
  ("significatif-cnrtl.html","c9b64335788ffa2f69d3cfd4ccc73f0c8b1b09fecda7f9153cf22c836c04670b",
   CN+"significatif",("Important, marquant","lat. significativus","tiré de significare")),
  ("n44219","n44223"),"signi-:lexical_compound","latin-pivot:significo",
  "The exact French importance sense remains a separate reading. Viewed from fac, the earlier compound adds the signum constituent, not the later adjectival ending."),
 "10667":("sign","fr","significatif","adj",1,"meaningful, significant",
  ("significatif-cnrtl.html","c9b64335788ffa2f69d3cfd4ccc73f0c8b1b09fecda7f9153cf22c836c04670b",
   CN+"significatif",("Synon. révélateur","lat. significativus","tiré de significare")),
  ("n44219","n44223"),"-fic-:lexical_compound","latin-pivot:significo",
  "The French expressive or revealing sense has separate lexical evidence. Viewed from signum, the earlier compound adds the facio constituent; it does not share the archive identity of the importance sense."),
}
LAT={
 b"n23517":("iniuria",b'<etym>injurius</etym>',b'contrary to justice and equity'),
 b"n23522":("iniurius",b'<etym>2. in-jus</etym>'),
 b"n11979":("curabilis",b'<etym>curo</etym>',b'Curable'),
 b"n12025":("curo",b'<etym>cura</etym>'),
 b"n51336":("uoluntarius",b'<etym>voluntas</etym>',b'free-will'),
 b"n51337":("uoluntas",b'<etym>1. volo</etym>'),
 b"n39950":("quaestio",b'<etym>quaero</etym>',b'examination by torture'),
 b"n39941":("quaero",b'to seek'),
 b"n44219":("significatiuus",b'<etym>significo</etym>'),
 b"n44223":("significo",b'<etym>signum-facio</etym>',b'to show by signs'),
}

def run(w,native,source,ed):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin edition")
    nodes={m[1]:m[0] for m in E.finditer(source.read_bytes()) if m[1] in LAT}
    if set(nodes)!=set(LAT):raise ValueError("historical nodes missing")
    for k,(form,*qs) in LAT.items():
        if latin(H.search(nodes[k])[1].decode())!=form or not all(q in nodes[k] for q in qs):
            raise ValueError(f"unverified original word or role: {k!r}")
    ids={"et11:membership:"+i for i in CASES}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("not exclusively development")
    arc={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    nat={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    out=[]
    for i,(family,language,word,pos,slot,gloss,pub,ancestry,component,tail,reason) in CASES.items():
        k="et11:membership:"+i; a,r=nat[k],arc[k]
        authority="prior_owner_working_scope" if i=="9721" else "exact_confirmed_archive_scope"
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(
              "et11:family:"+family,language,word,gloss,authority) or r["role"]=="base" or r.get("owner"):
            raise ValueError("exact archived recipient changed")
        if (a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(r["lexeme"],r["sense"],pos,slot):
            raise ValueError("exact native recipient changed")
        if tuple(z["entry"] for z in a["classical_chain"])!=ancestry or any(
              z["byte_sha256"]!=sha256(nodes[z["entry"].encode()]).hexdigest() for z in a["classical_chain"]):
            raise ValueError("classical identity or route changed")
        model=f"stage643:model:{family}:{language}:{tail}"
        if r["documented_model"] not in (None,model):raise ValueError("cannot displace documented model")
        out.append(dict(archive_id=k,language=language,word=word,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=model,
           reference=[editorial(*pub,ed),a["native_locus"],[LS_URL,[[p,sha256(nodes[p.encode()]).hexdigest()] for p in ancestry]]],
           decision_reason=reason,no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser()
    for arg in ("work","native","source","editors"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source,a.editors)
