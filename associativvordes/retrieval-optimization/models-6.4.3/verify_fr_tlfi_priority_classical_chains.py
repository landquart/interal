"""Rebind exact French TLFi readings to independently sourced earliest historical events."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL
BASE="https://www.cnrtl.fr/etymologie/"
RULES={
 "1258":("fac","fait","nom","factum_nominalization","latin-pivot:factum-nominalization","n17533","The exact action noun is a lexicalized form that continues factum from facere, rather than a French inflection."),
 "11883":("tend","attendre","verbe","ad-","prefix:direction:ad","n4329","The waiting sense is historically extended from Latin attendere, where the printed adt- variant and direction to something document the earliest independent prefix."),
 "7947":("nasc","national","adjectif","-tio","latin-pivot:natio","n30462","The adjective is directly formed on nation in French. The already lexicalized national base descends from the independent Latin natio branch, before the later adjectival ending."),
 "1588":("ag","activité","nom","-iv","latin-pivot:activus","n620","The ordinary activity noun from learned activitas follows activus. An independently used grammatical Latin term is not imported into the frequency result."),
 "11788":("ten","obtenir","verbe","ob-","prefix:retention:ob","n31972","The Latin donor is obtinere, tied to teneo. The attested separate ob- precedes later French semantic changes."),
 "11304":("struct","construire","verbe","con-","prefix:together:con","n10654","The primary French sense preserves classical construere, first formed with the prefix of aggregation."),
 "11305":("struct","construction","nom","con-","prefix:together:con","n10652","The action noun constructio is derived from construere. Relative to the root, the cumulative con- precedes the subsequent nominal suffix."),
 "2488":("ced","accès","nom","ad-","prefix:direction:ad","n318","The lexical noun Latin accessus is from accedere. Its suffix/participle does not displace the earlier independent direction prefix."),
 "770":("mov","mouvement","nom","-ment","native-suffix:process:-ment",None,"TLFi explicitly identifies the ordinary motion noun as mouvoir plus -(e)ment, not a terminal-substring inference."),
 "3097":("cre","création","nom","-tio","latin-pivot:creatio","n11505","The ordinary creation noun descends from the attested Latin nominal formation, and the base creare is separate.")
}
def run(w,base,lewis):
    if (digest(base),digest(lewis))!=(BASE_LOCK,LS_PIN):raise ValueError("archive or classical source changed")
    pre=json.loads((w/"fr-tlfi-priority-documentary-routes-receipt.json").read_text())
    b=gzip.decompress((w/"fr-tlfi-priority-documentary-routes.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=pre["output_sha256"]:raise ValueError("source reading snapshot changed")
    fr={(x["word"],x["requested_pos"]):x for x in map(json.loads,b.splitlines())}
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=p["scope_sha256"]:raise ValueError("archive identities changed")
    scopes={x["scope"].split(":")[-1]:x for x in map(json.loads,b.splitlines())}
    classic={e[1].decode():sha256(e[0]).hexdigest() for e in E.finditer(lewis.read_bytes()) if e[1].decode() in {q[5] for q in RULES.values()}}
    out=[]
    with sql(base) as d:
        for i,(f,wrd,pos,comp,key,entry,why) in sorted(RULES.items()):
            q=scopes[i]; a=fr[wrd,pos]; stable=f"stage643:model:{f}:fr:{key}"
            exact=[q["scope"],q["family"]]
            if (q["word"],q["family"],q["language"],q["authority"])!=(wrd,"et11:family:"+f,"fr","exact_confirmed_archive_scope") or q["documented_model"] not in (None,stable) or q["role"] not in {"member","representative"}:
                raise ValueError("no exact positively admitted reading")
            if d.execute("SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{f}",)).fetchone()!=("root",) or a["status"]!="exact_head_and_POS_one_history" or exact not in a["exact_archive_scopes"]:
                raise ValueError("early model proof detached from its root and exact TLFi reading")
            stable_sources=[a["canonical"]]+([LS_URL] if entry else [])
            if wrd=="national":stable_sources.append(BASE+"nation")
            out.append(dict(archive_id=q["scope"],family=q["family"],language="fr",word=wrd,lexeme=q["lexeme"],sense=q["sense"],
               first_component=comp,stable_model=stable,reference=stable_sources,decision_reason=why,
               TLFi_article_sha256=a["article_sha256"],TLFi_exact_pos=pos,first_historical_locus=[entry,classic[entry]] if entry else None,
               lexical_frequency_not_inferred_from_history=True,normative_eligibility_unchanged=True,model_pool_closed=False,production_changed=False))
    g=dict(documentary_history_scopes=len(out),distinct_current_models=len({x["stable_model"] for x in out}),
       model_pools_closed=0,new_normative_memberships=0,
       output_sha256=dump(w/"fr-tlfi-priority-classical-chains.jsonl.gz",out),production_changed=False)
    (w/"fr-tlfi-priority-classical-chains-receipt.json").write_text(json.dumps(g,indent=2,sort_keys=True)+"\n")
    print(g,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","lewis"):p.add_argument("--"+x,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.lewis)
