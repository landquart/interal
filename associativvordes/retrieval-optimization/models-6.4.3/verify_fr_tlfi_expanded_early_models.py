"""Resolve documentarily explicit French early model routes without reusing surface suffixes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL,latin

RULES={
 "11882":("tend","attention","ad-","prefix:direction:ad","attentio","n4329","The Latin attention noun took shape on attendere; it shares the earlier directional ad- with attendre."),
 "9182":("pon","disposition","dis-","prefix:apart:dis","dispositio","n14341","Latin dispositio is from disponere, on dis- plus ponere. The noun ending is later."),
 "11302":("struct","structure","-ura","latin-pivot:structura","structura","n45624","Lexical noun from Latin structura, distinct from the construere con- branch."),
 "9176":("pon","proposition","pro-","prefix:forward:pro","propositio","n38930","The action noun follows the independently prefixed Latin proponere."),
 "9165":("pon","position","-tio","latin-pivot:positio","positio","n37175","The unprefixed first lexical noun derives from ponere on posit-; this is not exposition/proposition."),
 "11170":("st","station","-tio","latin-pivot:statio","statio","n45275","The lexical noun from Latin statio is the first place/action formation based on stare."),
 "506":("scrib","inscription","in-","prefix:direction:in","inscriptio","n23748","Inscription continues the independent earlier Latin in- + scribere formation."),
 "9171":("pon","exposition","ex-","prefix:out:ex","expositio","n17092","Expositio comes after exponere, so ex- precedes the later noun of setting out."),
 "1033":("ven","convention","con-","prefix:together:con","conuentio","n10977","The ordinary agreement noun continues conventio from convenire, retaining the joining prefix."),
 "1585":("ag","actif","-iv","latin-pivot:activus","actiuus","n620","The exact adjective continues the same earliest Latin adjectival formation as later activité."),
 "7946":("nasc","nation","-tio","latin-pivot:natio","natio","n30462","The lexical birth/group noun natio from nascor is earlier than its established adjective national."),
 "10550":("sequ","conséquence","con-","prefix:continuous_following:con","consequentia","n10479","The ordinary consequence noun continues an earlier independent prefix in consequi."),
 "9174":("pon","opposition","ob-","prefix:against:ob","oppositio","n32806","Latin oppono is independently ob- plus pono; this prefix predates the ordinary opposition noun."),
 "12258":("tribu","distribution","dis-","prefix:apart:dis","distributio","n14486","The ordinary distribution noun has the earlier independent prefix of distribuere."),
 "8599":("pat","passion","-sio","latin-pivot:passio","passio","n34038","The ordinary French passion noun is from the lexicalized Latin action/suffering noun passio; the Germanic-style surface endings are irrelevant."),
 "3429":("da","tradition","trans-","prefix:across:trans","traditio","n48671","The accountable French lexical noun form comes from Latin traditio, whose earlier hand-over verb trado is explicitly trans-do."),
 "1260":("fac","efficace","ex-","prefix:out:ex","efficax","n15232","Latin efficax goes back to the assimilated earlier prefix in efficere; nominal or adjectival ending is later."),
 "12436":("ver","vérité","-itas","latin-pivot:ueritas","ueritas","n50557","The lexical noun continues the earlier Latin veritas on verus."),
 "12440":("ver","véritable","-itas","latin-pivot:ueritas","vérité","n50557","TLFi explicitly derives the adjective from the existing noun vérité; this earlier Latin -itas is first, and French -able follows it."),
}
def run(w,base,lewis):
    if (digest(base),digest(lewis))!=(BASE_LOCK,LS_PIN):raise ValueError("locked documentary evidence changed")
    r=json.loads((w/"fr-tlfi-audited-exact-formation-cues.expanded-receipt.json").read_text())
    raw=gzip.decompress((w/"fr-tlfi-audited-exact-formation-cues.expanded.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=r["output_sha256"]:raise ValueError("exact expanded documentation changed")
    docs={x["word"]:x for x in map(json.loads,raw.splitlines())}
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=p["scope_sha256"]:raise ValueError("locked archive scope altered")
    loc={x["scope"].split(":")[-1]:x for x in map(json.loads,b.splitlines())}
    classical={m[1].decode():sha256(m[0]).hexdigest() for m in E.finditer(lewis.read_bytes()) if m[1].decode() in {x[5] for x in RULES.values()}}
    out=[]
    with sql(base) as d:
        for id,(f,word,form,key,donor,n,why) in sorted(RULES.items()):
            q=loc[id];a=docs[word];model=f"stage643:model:{f}:fr:{key}"
            if (q["word"],q["language"],q["family"],q["authority"])!=(word,"fr",f"et11:family:{f}","exact_confirmed_archive_scope") or q["documented_model"] not in (None,model) or q["role"] not in {"member","representative"} or [q["scope"],q["family"]] not in a["scope_loci"]:
                raise ValueError("documentary candidate does not match accepted exact current archive scope")
            if d.execute("SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{f}",)).fetchone()!=("root",) or not any(
                (z.get("donor")==latin(donor) or z.get("base")==donor) and not z["local_alternative_hypothesis"] for z in a["reviewed_clues"]):
                raise ValueError(("documented historical route not in exact reference",word))
            out.append(dict(archive_id=q["scope"],word=word,family=q["family"],language="fr",lexeme=q["lexeme"],sense=q["sense"],
               first_component=form,stable_model=model,reference=[a["exact_article"],LS_URL],decision_reason=why,
               named_classical_locus=[n,classical[n]],archived_membership_changed=False,
               exact_lexical_frequency_granted_by_model=False,complete_model_inventory=False,production_changed=False))
    r=dict(exact_historically_proven_scope_count=len(out),new_roots_or_memberships=0,production_changed=False,
           output_sha256=dump(w/"fr-tlfi-expanded-early-models.jsonl.gz",out))
    (w/"fr-tlfi-expanded-early-models-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.lewis)
