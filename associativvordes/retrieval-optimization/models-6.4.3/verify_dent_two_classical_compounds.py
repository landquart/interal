"""Attest two distinct ancient dent compounds at six exact recipient readings."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import tarfile
from audit_english_gcide_historical_cues import ARCH, ENT, ETY, POS, URL, text
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK, digest, dump, sql
from reopen_classical_model_chains import E, LS_PIN, LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL = "dent-two-classical-compound-recipient-branches"
TRI = "tridens"
FRIC = "dentifricium"
CASES = {
    "3543": ("en", "trident", "noun", "A three-pronged spear somewhat resembling a pitchfork.", TRI, None),
    "3559": ("fr", "trident", "noun", "трезубец", TRI, (
        "fr-trident-nom.html", "8d5e7d9089f505d86984b876389d399e887f1fffec2ae2de773446e89b909175",
        "https://www.cnrtl.fr/etymologie/trident/nom", ("Empr. au lat. tridens", "adj. subst.", "et de dens « dent, pointe »"))),
    "3562": ("fr", "dentifrice", "noun", "средство для чистки зубов", FRIC, (
        "fr-dentifrice.html", "9c16cba7e44d0a295408de14527b3303b4bf517007f1c7e8156ecd028ffe2342",
        "https://www.cnrtl.fr/etymologie/dentifrice", ("1495 subst.", "Empr. au lat. impérial dentifricum", "dentis; fricare"))),
    "3568": ("es", "tridente", "adj", "having three teeth", TRI, (
        "es-tridente.html", "35c82bd0a7b90cd5df63c5de8e05e062f27845dc59cb95baaef30a4a122bed51",
        "https://lalengua.es/d/academia-1884/tridente", ("Del lat. tridens", "adj. De tres dientes", "m. Cetro de tres puntas"))),
    "3576": ("it", "tridente", "noun", "grossa forca con tre rebbi", TRI, (
        "it-tridente.html", "7627b7fba2d47789eeec01463ac823c6a8bd25f11d569688a057618254e0c02e",
        "https://www.treccani.it/vocabolario/tridente/", ("tridens -entis, comp. di tri-", "Forcone a tre denti o rebbî"))),
    "3579": ("it", "dentifricio", "adj", "di pasta finalizzata alla pulizia, alla manutenzione dell'estetica ed alla salute dei denti", FRIC, (
        "it-dentifricio.html", "1bb3e7e5dfd612eb90dc232e3ecdda997e15a3f53be09959ec73e6941de1f51e",
        "https://www.treccani.it/vocabolario/dentifricio/", ("s. m. e agg.", "dentifricium, comp. di dens dentis", "fricare «strofinare»", "pasta d."))),
}
def run(work, member, lewis, editors, gcide):
    if (digest(member), digest(lewis), digest(gcide)) != (MEMBER_LOCK, LS_PIN, ARCH):
        raise ValueError("fixed archive or dictionary changed")
    tar_name = "gcide-0.54/CIDE.T"
    offset = 2421787
    with tarfile.open(gcide, "r:xz") as t:
        eng = t.extractfile(tar_name).read()
    first = ENT.match(eng, offset)
    nxt = ENT.search(eng, first.end()) if first else None
    d = eng[offset:nxt.start()] if nxt else b""
    pin = "9916879a4e5495c151ebe90e682c50264d5b84fa1a82a418a570ec8e8712251d"
    if (sha256(d).hexdigest() != pin or text(first[1]) != "Trident" or text(POS.search(d)[1]) != "n."
        or "L. tridens" not in text(ETY.search(d)[1]) or "spear with three prongs" not in text(d)):
        raise ValueError("English noun, not adjective or geometry sense, is required")
    exp = {b"n13122": b"<etym>dens - frico</etym>", b"n49054": b"<etym>tres</etym>"}
    latin = {m[1]: m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in exp}
    if set(latin) != set(exp) or any(v not in latin[k] for k, v in exp.items()):
        raise ValueError("classical component evidence changed")
    if b"tooth-powder, dentifrice" not in latin[b"n13122"] or b"having three teeth" not in latin[b"n49054"]:
        raise ValueError("classical readings changed")
    arc = locked(work,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old = locked(work,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out = []
    with sql(member) as conn:
        for i,(l,word,pos,gloss,pivot,source) in CASES.items():
            n = "et11:membership:"+i
            a = arc[n]
            data, = conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos=? AND archive_status='confirmed'",(i,pos)).fetchall()
            d = json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"]) != (l,word,gloss,"et11:family:dent",gloss)
                or pivot not in d["formal_chain"] or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model = f"stage643:model:dent:{l}:latin-pivot:{pivot}"
            if a["documented_model"] not in (None, model):
                raise ValueError("would displace verified model")
            group, = (r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                      and r["scopes_awaiting_current_formative_proof"]==[n])
            k = b"n49054" if pivot==TRI else b"n13122"
            comment = ("Classical tridens explicitly contains the numeral and the tooth root; the archived "
                       "Spanish adjective is distinct from its noun. Later geometry readings supply no evidence."
                       if pivot==TRI else "The published formation is dens + fricare, not a transparent modern suffix; "
                       "the Latin imperial form dentifricum documented for French shares this compound.")
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS=pos,
                first_component="tri-:numeral_compound" if pivot==TRI else "fricare:lexical_compound",
                stable_model=model,reference=[editorial(*source,editors) if source else [URL,tar_name,offset,pin],
                    [LS_URL,k.decode(),sha256(latin[k]).hexdigest()]],
                decision_reason=comment,previous_single_formative_blocker_group=group["old_model"],
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len({a["previous_single_formative_blocker_group"] for a in out})!=6:
        raise ValueError("expected six distinct prior archive groups")
    rec=dict(exact_recipient_formations=6,formerly_single_blocker_groups=6, not_independent_validation_or_final_group_closure=True,
        held_es_dentifrico="Archival adjective tag versus noun-like gloss; no adjudication of that mismatch.",
        production_changed=False,output_sha256=dump(work/(LABEL+".jsonl.gz"),out))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","gcide"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.gcide)
