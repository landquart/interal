"""Bind independently documented German ag- branches to exact approved archive scopes."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip,json
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql

KLUGE="https://api.pageplace.de/preview/DT0400.9783110223651_A37185488/preview-9783110223651_A37185488.pdf#page=91"
DUDEN="https://www.duden.de/rechtschreibung/"
AGENTUR="https://shop.duden.de/media/e6/e9/25/1687341795/Leseprobe_9783411040766_Duden_%E2%80%93_Das_Herkunftsw%C3%B6rterbuch.pdf#page=42"
RULES={
 "1561":("Aktion","-tio","latin-pivot:actio",["agere","āctiō","Aktion"],"The ordinary action noun is the lexicalized Latin action nominalization, not the distinct āctīvus adjective branch.",[KLUGE,DUDEN+"Aktion"]),
 "1562":("Akteur","-tor:agent","latin-pivot:actor",["agere","āctor","acteur","Akteur"],"Both works trace the actor noun through French to the independent Latin agent formation.",[KLUGE,DUDEN+"Akteur"]),
 "1566":("Reaktion","re-","prefix:back:re",["agere","re-","Reaktion"],"The history attaches the independent counter-/back prefix; neither donor analysis makes this part of the āctīvus derivation.",[KLUGE,DUDEN+"Reaktion"]),
 "1569":("Agent","agens:lexicalized_agent","latin-pivot:agens",["agere","agens","agente","Agent"],"The Latin active participle is lexicalized as an agent noun on the agentis stem; not the separate āctor suffix.",[KLUGE,DUDEN+"Agent"]),
 "1570":("Agentur","agens:lexicalized_agent","latin-pivot:agens",["agere","agens","agente","Agent","Agentur"],"Duden's historical dictionary explicitly traces the brokerage noun to Agent plus a later suffix.",[DUDEN+"Agent",AGENTUR]),
 "1571":("Agenda","-nd-:lexicalized_gerundive","latin-pivot:agenda",["agere","agenda","Agenda"],"The lexicalized neuter plural gerundive denotes things to do; this is not a bare inflection assigned its own language model.",[KLUGE,DUDEN+"Agenda","https://www.treccani.it/vocabolario/agenda/"]),
 "1576":("Transaktion","trans-","prefix:across:trans",["agere","transigere","transactio","Transaktion"],"The independent historical prefix predates the transaction noun; -tio is later in this separate prefixed chain.",[DUDEN+"Transaktion"]),
}
HOLD={
    "Aktivist":"The archived general reading is not automatically identified with the DDR loan; the broader source calls for independent verification.",
    "Aktivismus":"Current gloss is not proof of the donor or first derivation.",
    "aktuell":"Different from the āctīvus line, but a separate first formation still needs the exact historical tu-stem/lexicalized noun distinction.",
    "interaktiv":"Two current readings are not proof of the precise historical direction of borrowing.",
    "Interaktion":"Documentary order and independent prefix must be resolved rather than inferred from spelling.",
    "Interaktivität":"A frequency source or modern equivalence does not establish the direct donor chronology.",
    "reaktiv":"An apparent native prefix analysis is insufficient when the precise sense and donor have not been documented.",
}
def run(w,base,member):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("scope baseline changed")
    inp=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    r=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(inp).hexdigest()!=r["scope_sha256"]:raise ValueError("scope artifact changed")
    pool={x["scope"].split(":")[-1]:x for x in map(json.loads,inp.splitlines())
          if x["family"]=="et11:family:ag" and x["language"]=="de" and x["authority"]=="exact_confirmed_archive_scope"}
    out=[]
    with sql(base) as db:
        for i,(word,first,key,chain,why,refs) in sorted(RULES.items()):
            a=pool[i]
            row=db.execute("SELECT family,language,word,lexeme_id,sense_id,role FROM archival_diagnostic WHERE id=?",(a["scope"],)).fetchone()
            if row!=(a["family"],a["language"],word,a["lexeme"],a["sense"],a["role"]) or a["role"]=="base" or not a["gloss"]:
                raise ValueError("reviewed route no longer matches immutable exact live lexical scope")
            expected=f"stage643:model:ag:de:{key}"
            if a["documented_model"] not in (None,expected):raise ValueError("contradictory prior formation")
            out.append(dict(archive_id=a["scope"],family=a["family"],language=a["language"],word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=first,stable_model=expected,reference=refs,decision_reason=why,documented_route=chain,
                normative_membership_added=False,source_frequency_assigned=False,model_pool_closed=False))
    held=[dict(word=x["word"],archive_id=x["scope"],reason=HOLD[x["word"]])
          for x in pool.values() if x["word"] in HOLD]
    if len(held)!=len(HOLD):raise ValueError("held examples detached from archive")
    result=dict(reviewed_same_family_scope_count=len(pool),proven_exact_lexical_routes=len(out),
        separate_proven_topologies=len({x["stable_model"] for x in out}),held=held,production_changed=False,
        output_sha256=dump(w/"german-ag-historical-branches.jsonl.gz",out))
    (w/"german-ag-historical-branches-receipt.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(result,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member"):p.add_argument("--"+x,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.member)
