"""Attest exact Romance recipients sharing two independently checked classical formations."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="facilis-magnificus-donum-romance-recipients"
TRECCANI="https://www.treccani.it/vocabolario/"
MAGNO=("magnifico-treccani.html","c2c91c3959744e59006797f174a0efaee0debcddecf6876ddf1c4b9f1674e15d",TRECCANI+"magnifico/",
       ("magnifĭcus, comp. di magnus","tema di facĕre"))
CASES={
 "1256":("fac","fr","facilité","noun",0,"ease, easiness",
  ("facilite-larousse.html","a940b849f1df4534aff1ea7df6f017adcff0b12f2af96971dffc1506d2a68675",
   "https://www.larousse.fr/dictionnaires/francais/facilit%C3%A9/32585",("latin facilitas","sans peine, sans difficulté")),
  ("n17512","n17511"),"-ilis:deverbal_ability_adjective","latin-pivot:facilis",
  "The singular ease noun continues Latin facilitas from facilis, explicitly formed from facio. Separate plural concessions and financial senses do not inherit this scope."),
 "1301":("fac","es","facilidad","noun",0,"ease (skill, facility)",
  ("facilidad-dicca.html","4a3d856013cf0930d520b1582b3eed105f614bb0445ed4d96e7477b569df3ea8",
   "https://ghcl.ub.edu/diccaxv/dictionary/ViewLema/9285",("latín facilitatem, derivado de facilis","derivado de facere","se puede aprender o hacer con poco esfuerzo")),
  ("n17512","n17511"),"-ilis:deverbal_ability_adjective","latin-pivot:facilis",
  "The ease in learning or doing that the original Castilian records attest continues facilitatem from facilis, earlier from facere; no frequency is carried over from French or Latin."),
 "1367":("fac","it","magnificare","verb",0,"to glorify, extol",
  ("magnificare-treccani.html","155c0e15e51d4d1461ee26c96c9c7b311ae31955e207589a047eeb3d0f9b30c5",
   TRECCANI+"magnificare/",("magnificare, comp. di magnus","tema di facĕre","Esaltare con parole di alta lode")),
  ("n27636","n27637"),"magni-:lexical_compound","latin-pivot:magnificus",
  "The extolling verb descends via magnifico, historically based on the prior magnus-facio compound magnificus; it is not the reflexive sense."),
 "1369":("fac","it","magnificenza","noun",0,"magnificence, splendour",
  ("magnificenza-treccani.html","bda7b70d4193ffefc0f8389ed69059b182f497c9c805b80c78c85c9789493515",
   TRECCANI+"magnificenza/",("magnificentia, der. di magnificus","grandiosità e bellezza singolare")),
  ("n27634","n27637"),"magni-:lexical_compound","latin-pivot:magnificus",
  "Classical magnificentia and the modern splendour noun share the first magnus-facio compound with the extolling verb, not the later verb or noun extension. The honorific title is not the archived sense."),
 "3456":("da","it","donare","verb",1,"to donate",
  ("donare-treccani.html","b4573be084c6656dc6b398a561728699ef72bdb3909c7b5d66d9668502c4df8f",
   TRECCANI+"donare/",("dōnare, der. di donum","senza compenso cosa utile o gradita")),
  ("n14735","n14736"),"donum_deverbal_gift_noun","latin-pivot:donum",
  "The specific giving-as-a-gift verb continues Latin dono, clearly derived from donum from do. This retains the older lexical gift noun, not the later verbal ending, as the first formation."),
}
LAT={
 b"n17512":("facilitas",b'<etym>facilis</etym>',b'>easiness</hi>'),
 b"n17511":("facilis",b'[facio, properly, that may be done or made'),
 b"n27636":("magnifico",b'<etym>magnificus</etym>'),
 b"n27637":("magnificus",b'[magnus-facio]'),
 b"n27634":("magnificentia",b'<etym>magnificus</etym>',b'grandeur, magnificence, splendor'),
 b"n14735":("dono",b'<etym>donum</etym>',b'as a present'),
 b"n14736":("donum",b'<etym>do</etym>',b'a gift'),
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
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(
              "et11:family:"+family,language,word,gloss,"exact_confirmed_archive_scope") or r["role"]=="base" or r.get("owner"):
            raise ValueError("exact archived recipient changed")
        if (a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(r["lexeme"],r["sense"],pos,slot):
            raise ValueError("exact native recipient changed")
        if tuple(z["entry"] for z in a["classical_chain"])!=ancestry or any(
              z["byte_sha256"]!=sha256(nodes[z["entry"].encode()]).hexdigest() for z in a["classical_chain"]):
            raise ValueError("classical identity or route changed")
        model=f"stage643:model:{family}:{language}:{tail}"
        if r["documented_model"] not in (None,model):raise ValueError("cannot displace documented model")
        extra=[editorial(*MAGNO,ed)] if i in {"1367","1369"} else []
        out.append(dict(archive_id=k,language=language,word=word,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=model,
           reference=[editorial(*pub,ed),*extra,a["native_locus"],[LS_URL,[[p,sha256(nodes[p.encode()]).hexdigest()] for p in ancestry]]],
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
