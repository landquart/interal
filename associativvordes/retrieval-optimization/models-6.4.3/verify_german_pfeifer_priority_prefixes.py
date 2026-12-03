"""Independently bind frequent German derivative branches to early root prefix evidence."""
from argparse import ArgumentParser
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from audit_pfeifer_headword_scope_horizon import PIN,SOURCE

DW="https://www.dwds.de/wb/etymwb/"
DU="https://www.duden.de/rechtschreibung/"
RULES={
 "3210":("cresc","konkret","con","together","concresco","n9917",DU+"konkret",
         "French comparison does not change that the German adjective's classical donor was a participle of concrescere. The agglutinated Latin prefix was earlier."),
 "1217":("fac","perfekt","per","completion","perficio","n34910",DU+"perfekt",
         "The lexical adjective comes from the participle of perficere. Latin facere as an unprefixed independent base and per- are explicitly documented."),
 "12164":("trah","attraktiv","ad","direction","attraho","n4383",DU+"attraktiv",
         "The exact appealing adjective continues attractivus via French and shares attrahere with the separate action noun; later -iv does not split the independent ad- root model."),
 "10544":("sequ","konsequent","con","continuous_following","consequor","n10479",DU+"konsequent",
         "The exact consistent adjective continues the Latin lexicalized participle of consequi, with an explicit earlier prefix rather than a new -ent model."),
 "9960":("reg","korrekt","con","intensive","corrigo","n11292",DU+"korrekt",
         "Perfect participle is subsequent to corrigere. The classical article records conr- alongside cor- and names rego."),
 "9253":("port","transportieren","trans","across","transporto","n48870",DU+"transportieren",
         "French verbal borrowing retains transportare, transparently formed with the independently documented trans- on the carrying root."),
 "11867":("tend","intensiv","in","direction","intendo","n24136",DW+"intensiv",
         "Pfeifer traces the intense-strength meaning through French intense, itself from intensus. The classical participial branch of intendere preserves the earlier independent in- component.")
}
def run(w,base,lewis,headfile):
    if (digest(base),digest(lewis),digest(headfile))!=(BASE_LOCK,LS_PIN,PIN):raise ValueError("model inputs altered")
    h=json.loads(headfile.read_text())
    aa=json.loads((w/"pfeifer-exact-head-priority-articles-receipt.json").read_text())
    d=gzip.decompress((w/"pfeifer-exact-head-priority-articles.jsonl.gz").read_bytes())
    if sha256(d).hexdigest()!=aa["output_sha256"] or aa["headword_catalogue_sha256"]!=PIN:
        raise ValueError("wrong official headword/article checkpoint")
    indexed={r["word"]:r for r in map(json.loads,d.splitlines())}
    intake=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    inline=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(inline).hexdigest()!=intake["scope_sha256"]:raise ValueError("exact lexical scope binding failed")
    archived={x["scope"].split(":")[-1]:x for x in map(json.loads,inline.splitlines())}
    donor={e[1].decode():e[0] for e in E.finditer(lewis.read_bytes()) if e[1].decode() in {r[5] for r in RULES.values()}}
    results=[]
    with sql(base) as db:
        for k,(family,wrd,aff,fun,expected,entry,current,reason) in sorted(RULES.items()):
            a=archived[k]; key=f"stage643:model:{family}:de:prefix:{fun}:{aff}"
            kind=db.execute("SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{family}",)).fetchone()
            if kind!=("root",) or (a["word"],a["family"],a["language"],a["authority"])!=(wrd,"et11:family:"+family,"de","exact_confirmed_archive_scope") or a["documented_model"] not in (None,key) or a["role"] not in {"member","representative"}:
                raise ValueError("first-prefix precedence used outside approved exact root scope")
            raw=donor[entry]; word=unescape(H.search(raw)[1].decode())
            pref,sep,stem=latin(word).partition("-")
            if not sep or not stem or re.sub("[^a-z]","",latin(word))!=expected:raise ValueError("morphologically independent donor not pinned")
            x=indexed.get(wrd)
            if x is None or x["status"]!="article_names_exact_head" or h.get(wrd)!=x["url"]:
                raise ValueError(("exact modern head article missing",wrd))
            results.append(dict(archive_id=a["scope"],family=a["family"],word=wrd,language="de",lexeme=a["lexeme"],sense=a["sense"],
              first_component=aff+"-",stable_model=key,reference=list(dict.fromkeys([x["url"],current,LS_URL])),
              decision_reason=reason,printed_latin_allomorph=pref+"-",documentary_source_head=word,
              latin_source_locus=[entry,sha256(raw).hexdigest()],pfeifer_article_sha256=x["public_article_byte_sha256"],
              canonical_function=fun,admitted_by_root_precedence_without_member_edit=True,
              lexical_frequency_from_history=False,model_pool_closed=False,production_changed=False))
    r=dict(scopes=len(results),separate_root_families=len({x["family"] for x in results}),headwords_source=SOURCE,
        original_routes_reproducible=True,known_homographs_not_combined=True,global_representatives=0,
        output_sha256=dump(w/"german-pfeifer-priority-prefix-proofs.jsonl.gz",results),production_changed=False)
    (w/"german-pfeifer-priority-prefix-proofs-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","lewis","headfile"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.lewis,a.headfile)
