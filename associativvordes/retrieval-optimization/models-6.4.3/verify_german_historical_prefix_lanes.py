"""Audit German borrowed root derivations with independent earlier donor prefixes."""
from argparse import ArgumentParser
from hashlib import sha256
from html import unescape
import gzip,json,re
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

D="https://www.duden.de/rechtschreibung/"
RULES={
 "1021":("ven","Advent","ad","direction","advenio","n1066","Advent","The calendrical ordinary noun continues Latin adventus, from advenire; the Christian usage does not determine the formative order."),
 "12687":("voc","Advokat","ad","direction","aduoco","n1105","Advokat","Latin advocatus lexicalizes the earlier verb for summoning; the immediately following participle is not the first substantial element."),
 "2732":("clam","Akklamation","ad","direction","acclamo","n375","Akklamation","The noun continues acclamatio related to acclamare, with assimilated initial ad-."),
 "3208":("cresc","Akkretion","ad","addition","accresco","n395","Akkretion","The growth or accretion sense continues accretio and the established accrescere verb."),
 "4959":("grad","Aggression","ad","direction","aggredior","n1556","Aggression","The conventional action of attacking continues aggressio, from aggredi; the Latin source documents gradior and historical adg-."),
 "12159":("trah","Attraktion","ad","direction","attraho","n4383","Attraktion_Anziehung","The archive is the attraction or pulling sense, not the separately recorded grammatical term."),
 "9715":("quis","Akquisition","ad","addition","acquiro","n554","Akquisition","Latin acquisitio presupposes acquirere; Lewis and Short explicitly connect this to quaero and retain the adqu- spelling variant."),
 "12246":("tribu","Attribut","ad","addition","attribuo","n4390","Attribut","The exact feature noun continues the lexicalized neuter participle of attribuere, with the prefix before the later nominalization."),
 "11773":("ten","Abstinenz","ab","separation","abstineo","n242","Abstinenz","The noun continues abstinentia from abstinere, for holding apart or back; abs- is the attested form of the separation prefix in this chain."),
 "10838":("solu","absolut","ab","separation","absoluo","n223","absolut_Adjektiv","The bound adjective, not the German adverb, continues the participle of absolvere. Original detachment supplies the earlier prefix."),
 "10839":("solu","Absolution","ab","separation","absoluo","n223","Absolution","Latin absolutio from absolvere continues the documentary same ab- line as the adjective; noun formation is later."),
}
def run(w,base,member,lewis):
    if (digest(base),digest(member),digest(lewis))!=(BASE_LOCK,MEMBER_LOCK,LS_PIN):
        raise ValueError("locked archive or historical edition changed")
    raw=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    r=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(raw).hexdigest()!=r["scope_sha256"]:raise ValueError("archive identity transport failed")
    m={x["scope"].split(":")[-1]:x for x in map(json.loads,raw.splitlines())}
    q={e[1].decode():e[0] for e in E.finditer(lewis.read_bytes()) if e[1].decode() in {x[5] for x in RULES.values()}}
    out=[]
    with sql(base) as db:
        for i,(family,word,component,function,donor,entry,duden,reason) in sorted(RULES.items()):
            a=m[i]; witness=q[entry]
            raw_head=unescape(H.search(witness)[1].decode())
            prefix_form,_,tail=latin(raw_head).partition("-")
            if not tail or re.sub("[^a-z]","",latin(raw_head))!=latin(donor) or prefix_form not in {"ad","ac","ag","at","ab","abs"}:
                raise ValueError(("Latin donor locus does not record reviewed morphological separation", word, raw_head, donor))
            old=db.execute("SELECT family,language,word,lexeme_id,sense_id,role FROM archival_diagnostic WHERE id=?",(a["scope"],)).fetchone()
            if old!=(f"et11:family:{family}","de",word,a["lexeme"],a["sense"],a["role"]) or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base":
                raise ValueError("explicit prefix has no exact approved lexical scope")
            key=f"stage643:model:{family}:de:prefix:{function}:{component}"
            if a["documented_model"] not in (None,key):raise ValueError("incompatible prior scope topology")
            out.append(dict(archive_id=a["scope"],family=a["family"],word=word,language="de",lexeme=a["lexeme"],sense=a["sense"],
                first_component=component+"-",stable_model=key,reference=[D+duden,LS_URL],decision_reason=reason,
                documented_latin_head=raw_head,documented_prefix_allomorph=prefix_form+"-",
                independent_prefix_function=function,latin_edition_locus=dict(entry=entry,sha256=sha256(witness).hexdigest()),
                new_normative_membership=False,model_pool_closed=False,production_changed=False))
    rec=dict(documented_scopes=len(out),reviewed_root_families=len({a["family"] for a in out}),
        canonical_first_model_keys=len({a["stable_model"] for a in out}),
        selected_representatives=0,stage48_independently_documented_prefix_precedence=True,
        output_sha256=dump(w/"german-historical-prefix-lanes.jsonl.gz",out),production_changed=False)
    (w/"german-historical-prefix-lanes-receipt.json").write_text(json.dumps(rec,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","lewis"):p.add_argument("--"+x,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.member,t.lewis)
