"""Attest the one-lens nouns through the French semantic extension."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="monoculus-optical-recipient-nouns"
CASES={
 "126":("en","monocle","A single lens, usually in a wire frame, and used to correct vision for only one eye.",
    "376f66ba6131d2e076f359dc3b252aaf462f7072ad50c067f69c51a864a0a26a",
    "https://www.ahdictionary.com/word/search.html?q=monocle",("An eyeglass for one eye","French, from Late Latin monoculus")),
 "141":("de","Monokel","heute eher unübliche Sehhilfe, die aus einem Glas besteht und die am Auge eingeklemmt wird",
    "f88167300192b68ea9384684c3dc3a66c4e74010b37634e0b5bf5fcb57b79407",
    "https://www.duden.de/rechtschreibung/Monokel",("rundes optisches Glas","französisch monocle, zu spätlateinisch monoculus")),
 "147":("fr","monocle","monocle",
    "0b2e89c081d5d0d6db688f45ae0bd4435936508edc0b4880645070b2a36bcec2",
    "https://www.cnrtl.fr/etymologie/monocle",("verre correcteur unique","Empr. au b. lat. monoculus","ext. du sens de 1")),
 "176":("ru","монокль","опт. оптический прибор в виде круглого стекла в оправе, вставляемого в глазную впадину и удерживаемого мышцами лица; применялся для коррекции зрения одного глаза",
    "43f986f1d161262fd201e3211196dfaeb41bec8bd30136bd3c86d4c71563bf75",
    "https://lexicography.online/etymology/vasmer/%D0%BC/%D0%BC%D0%BE%D0%BD%D0%BE%D0%BA%D0%BB%D1%8C",("моно́кль","от позднелат. monoculus")),
}
def run(w,member,lewis,editors):
    if (digest(member),digest(lewis))!=(MEMBER_LOCK,LS_PIN):
        raise ValueError("fixed archive or dictionary changed")
    lat,=(m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n29572")
    if H.search(lat)[1].decode()!="mŏnŏcŭlus" or b"one-eyed, a one-eyed man" not in lat or b"and oculus</etym>" not in lat:
        raise ValueError("the historical hybrid lexical head changed")
    latinref=[LS_URL,"n29572",sha256(lat).hexdigest()]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    prior=[a for a in arc.values() if a["word"]=="monoculaire" and a["language"]=="fr" and a["documented_model"]=="stage643:model:ocul:fr:prefix:one:mono"]
    if len(prior)!=1 or prior[0]["documented_first_component"]!="mono-":
        raise ValueError("shared documented mono 'one' model not present")
    f=editorial("fr.html",*CASES["147"][3:],editors)
    out=[]; seen={}
    with sql(member) as conn:
        for i,(l,word,gloss,*src) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:ocul",gloss)
                or "monoculus" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:ocul:{l}:prefix:one:mono"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and r["scopes_awaiting_current_formative_proof"]==[n])
            seen[group["old_model"]]=group["scopes_awaiting_current_formative_proof"]
            rr=editorial(l+".html",*src,editors)
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="mono-",stable_model=model,reference=[rr,f,latinref],
                decision_reason="The French single-lens noun continues the older one-eyed compound; its equipment sense is directly attested and not a Latin equipment meaning. The same prefixed 'one' function is already documented in this family, but the lexical readings and sources remain separate.",
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len(seen)!=4:raise ValueError("expected four entire prior formation blockers")
    rec=dict(exact_recipient_formations=4,formerly_first_blocker_groups=4,not_independent_validation_or_final_group_closure=True,
        held_es_monoculo="The archived one-eyed adjective is not the optical noun documented in the frozen source.",
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","member","lewis","editors"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors)
