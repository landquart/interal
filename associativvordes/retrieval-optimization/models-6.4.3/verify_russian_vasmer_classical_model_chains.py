"""Reconcile exact admitted Russian readings and classical early components."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile
import csv,gzip,io,json
from lxml import html
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL,latin
from audit_russian_vasmer_native_model_routes import PIN,norm

# The later Western intermediary need not be unique if the exact Russian
# meaning and inherited first component agree across its documented routes.
RULES={
 "2534":("ced","процесс","pro-","prefix:forward:pro",11022,"prōcēssus","n38435","The current process noun continues German Prozess from the Latin action noun processus, after procedere."),
 "4483":("form","информация","in-","prefix:direction:in",4677,"informātiō","n23273","Informatio presupposes Latin informare, with an independent formative in- prior to the nominalization."),
 "5658":("jac","проект","pro-","prefix:forward:pro",10921,"prōiect","n38690","Both Latin possibilities explicitly retained by Vasmer come from the earlier proicere formation."),
 "7687":("mod","модель","-ulus","latin-pivot:modulus",8231,"modulus","n29399","The German, Polish and French intermediate routes converge on Latin modulus, independently described as diminutive of modus."),
 "1390":("fac","факт","factum_nominalization","latin-pivot:factum-nominalization",15216,"factum","n17533","The lexical fact noun continues Latin factum, not the unrelated grammatical inflection of a Russian verb."),
 "8005":("nasc","национальный","-tio","latin-pivot:natio",8747,"nātiōnālis","n30462","Vasmer's two later borrowing routes both descend from the adjective on the earlier lexical noun natio."),
 "1660":("ag","агент","agens:lexicalized_agent","latin-pivot:agens",65,"agens","n1533","The two historically accented forms connect via Western donors to Latin agens from ago; this is not the earlier separate agent noun actor."),
 "12751":("voc","адвокат","ad-","prefix:direction:ad",81,"advocātus","n1105","The lexical lawyer noun comes via German from Latin advocatus, the substantivized form of earlier advocare."),
 "11354":("struct","конструкция","con-","prefix:together:con",6059,"constrūctiō","n10654","The object/arrangement noun shares the older constructive prefix of construere; subsequent Latin action noun ending is not an earlier root model."),
 "8004":("nasc","нация","-tio","latin-pivot:natio",8748,"nātiō","n30462","The ordinary nation noun comes via Polish from the separate first substantive Latin derivation natio.")
}
def run(w,base,src,lewis):
    if (digest(base),digest(src),digest(lewis))!=(BASE_LOCK,PIN,LS_PIN):raise ValueError("wrong original evidence")
    receipt=json.loads((w/"russian-vasmer-exact-head-formation-routes-receipt.json").read_text())
    raw=gzip.decompress((w/"russian-vasmer-exact-head-formation-routes.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=receipt["output_sha256"]:raise ValueError("wrong current etymological scope linkage")
    routes={x["archive_id"].split(":")[-1]:x for x in map(json.loads,raw.splitlines())}
    ir=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=ir["scope_sha256"]:raise ValueError("scope snapshot mismatch")
    scopes={x["scope"].split(":")[-1]:x for x in map(json.loads,b.splitlines())}
    with ZipFile(src) as z:
        available={i:x for i,x in enumerate(csv.DictReader(io.StringIO(z.read("vasmer-master/articles.csv").decode()),delimiter="\t"),2) if i in {q[4] for q in RULES.values()}}
    lex={m[1].decode():sha256(m[0]).hexdigest() for m in E.finditer(lewis.read_bytes()) if m[1].decode() in {q[6] for q in RULES.values()}}
    out=[]
    with sql(base) as db:
        for i,(fam,word,comp,key,article,donor,n,why) in sorted(RULES.items()):
            a=scopes[i]; x=routes[i]; art=available[article]
            match=[v for v in x["evidence"] if v["source_record"]==article]
            donor_names=latin(html.fragment_fromstring(" ".join(art[k] for k in ("general","origin","trubachev")),create_parent="div").text_content())
            model=f"stage643:model:{fam}:ru:{key}"
            original=(a["scope"],a["lexeme"],a["sense"])
            if (x["archive_id"],x["lexeme"],x["sense"])!=original or len(match)!=1 or norm(art["word"])!=word or latin(donor) not in donor_names or a["documented_model"] not in (None,model):
                raise ValueError(("exact native reading and donor not reproduced",word))
            if (a["word"],a["language"],a["family"],a["authority"])!=(word,"ru",f"et11:family:{fam}","exact_confirmed_archive_scope") or db.execute(
                "SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{fam}",)).fetchone()!=("root",):
                raise ValueError("scope proof cannot cross another lexical reading or kind")
            out.append(dict(archive_id=a["scope"],family=a["family"],language="ru",word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=comp,stable_model=model,
                reference=["https://lexicography.online/etymology/vasmer/"+quote(word[0])+"/"+quote(word),LS_URL],
                decision_reason=why,exact_vasmer_locus=[article,art["pages"],match[0]["exact_article_content_sha256"]],
                classical_locus=[n,lex[n]],historical_forms_do_not_allocate_corpus_frequency=True,model_pool_closed=False,
                new_normative_membership=False,production_changed=False))
    r=dict(exact_russian_documentary_model_scopes=len(out),distinct_russian_models=len({x["stable_model"] for x in out}),
      source_words_redistributed=False,known_homographic_ranges_not_pooled=True,production_changed=False,
      output_sha256=dump(w/"russian-vasmer-classical-formation-chains.jsonl.gz",out))
    (w/"russian-vasmer-classical-formation-chains-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.source,t.lewis)
