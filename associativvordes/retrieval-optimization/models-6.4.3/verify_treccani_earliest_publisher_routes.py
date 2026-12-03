"""Bind exact admitted Italian lexical readings to reviewed named publisher histories."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load
from reopen_classical_model_chains import LS_URL,latin,read_classical,E,H

# Exact archival sense anchors reviewed against the editorial definition. Do
# not include technical 'exposure' or unresolved native-vs-donor compounds.
ALLOW={
 "7732":("ammonizione","avertissement","admonitio","noun"),
 "11829":("astinenza","воздержание","abstinentia","noun"),
 "2773":("clamore","grido confuso","clamor","noun"),
 "4391":("confluenza","confluence","confluentia","noun"),
 "10944":("consonanza","созвучие","consonantia","noun"),
 "12747":("convocazione","chiamata ad un incontro","convocatio","noun"),
 "4319":("flessione","curvatura","flexio","noun"),
 "8628":("impazienza","agitazione suscitata per un’attesa","impatientia","noun"),
 "9687":("impuro","нечистый","impurus","adj"),
 "3186":("incredulo","non riesce a credere","incredŭlus","adj"),
 "3800":("indegno","недостойный","indĭgnus","adj"),
 "5234":("ingrato","ungrateful","ingratus","adj"),
 "10878":("insolubile","insoluble","insolubĭlis","adj"),
 "7735":("premonizione","premonition","praemonitio","noun"),
 "10011":("rettitudine","condizione meritevole","rectitudo","noun"),
 "10570":("sequenza","serie organica di entità affini","sequentia","noun"),
 "11024":("spettro","спектр","spectrum","noun"),
 "12592":("vestimento","одежда","vestimentum","noun"),
}
HOLD={
 "10419":"French primary editor names an independently introduced inter + sectio formation; the older indexed Latin chain cannot replace this source without reconciliation.",
 "10443":"The technical Italian reading is retained; exact earliest inter + sectio or inherited interseco role needs cross-source reconciliation.",
 "9210":"Photographic exposure requires the editorial semantic route, not a generic exposition/gloss match.",
 "4461":"Training and education uses must be locally verified, not borrowed mechanically from generic formation.",
 "12854":"Regression of an organ is a separate lexical-use check from general rolling up."
}
def run(w,proposals,lewis):
    k="documentary-shared-classical-roles-filtered-candidate-routes"
    a={r["archive_id"]:r for r in load(proposals,k,"output_sha256")}
    known={r["scope"]:r for r in load(w,"integrated-model-scope-evidence","scope_sha256")}
    it={r["word"]:r for r in load(w,"it-treccani-current-pos-formation-cues","output_sha256")}
    classic=read_classical(lewis)
    compound={"incredulus":"n22596","indignus":"n22824","ingratus":"n23387","insolubilis":"n23893"}
    by_entry={k:None for k in compound.values()}
    for b in E.finditer(lewis.read_bytes()):
        pointer=b[1].decode()
        if pointer in by_entry:
            literal=H.search(b[0])[1].decode()
            if not literal.startswith("in-"):raise ValueError("expected exact independently segmented negative prefix")
            by_entry[pointer]=(literal,sha256(b[0]).hexdigest())
    result=[]
    for id,(word,g,donor,p) in ALLOW.items():
        i="et11:membership:"+id;b=a[i];q=known[i];r=it[word]
        if (word,b["language"],b["family"],b["word"],b["lexeme"],b["sense"])!=(q["word"],"it",q["family"],q["word"],q["lexeme"],q["sense"]) or q["authority"]!="exact_confirmed_archive_scope" or g not in q["gloss"] or q["role"]=="base":
            raise ValueError(("exact archived sense changed",id))
        if r["explicitly_alternating_documentary_derivation"] or [i,q["family"],p] not in r["current_archive_exact_PoS_scopes"] or [{"kind":"named_Latin_antecedent","literal":donor}]!=r["leads"] or b["explicit_native_source"]!=r["publisher_article"]:
            raise ValueError(("primary Italian exact publisher identity changed",id))
        first=b["proposed_first_component"];model=b["proposed_model"]
        extra_source=[]
        if id=="11829":
            # The shared search's broad label ab- cannot create an Italian
            # duplicate when the independently documented canonical branch is abs-.
            existing=known["et11:membership:11828"]
            first,model=existing["documented_first_component"],existing["documented_model"]
            if (first,model)!=("abs-","stage643:model:ten:it:prefix:distance:abs"):
                raise ValueError("exact Italian historical prefix alias was not resolved first")
            extra_source=[[LS_URL,classic["abstinens"][0]["entry"],classic["abstinens"][0]["byte_sha256"]]]
        if q["documented_model"] not in (None,model):raise ValueError(("competing current model",id))
        key=latin(donor)
        h=classic[key]
        if not h and key in compound:
            i0=compound[key];head,digest=by_entry[i0]
            if latin(head).replace("-","")!=key or first!="in-":raise ValueError(("not the same exact ancient prefixed head",id))
            h=[dict(entry=i0,byte_sha256=digest)]
        if len(h)!=1:raise ValueError(("same Latin spelling is not a unique earlier head",id))
        e=h[0]
        result.append(dict(archive_id=i,word=word,language="it",family=q["family"],lexeme=q["lexeme"],sense=q["sense"],
             exact_archive_POS=p,first_component=first,stable_model=model,
             reference=[[r["publisher_article"],r["article_byte_sha256"],r["original_etymology_sha256"]],
                [LS_URL,e["entry"],e["byte_sha256"],b["historical_preserved_strict_path"]],*extra_source],
             decision_reason="The exact donor and corresponding lexical use in the original editorial article rejoin a demonstrated earlier formative branch.",
             membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="treccani-exact-earlier-donor-role-recoveries"
    receipt=dict(new_exact_italian_archival_histories=len(result),
         archetype_classes=dict(Counter(r["stable_model"].split(":",4)[-1].split(":")[0] for r in result)),
         maintained_editorial_holds=HOLD,source_derived_scoped_proposal_sha256=json.loads((proposals/(k+"-receipt.json")).read_text())["output_sha256"],
         output_sha256=dump(w/(n+".jsonl.gz"),result),production_changed=False)
    (w/(n+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","proposals","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.proposals,a.lewis)
