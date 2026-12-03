"""Bind early substantive suffixes independently of later German endings."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from audit_pfeifer_headword_scope_horizon import PIN,SOURCE

PLAN={
 "504":("scrib","schriftlich","schriftlich","-t","german-pivot:schrift","n43092","Pfeifer explicitly records the ancestral t-abstraction Schrift from the earlier Germanic continuation of scribere. The modern adjective's -lich is subsequent."),
 "4290":("flex","flexibel","flexibel","-ibil(is)","latin-pivot:flexibilis","n18362","The lexical adjective continues Latin flexibilis. The flexible/flexibility type is not separated by later vernacular endings."),
 "4219":("fin","final","final","-alis","latin-pivot:finalis","n18195","Pfeifer traces the ordinary adjective to finalis from finis and distinguishes the earlier neuter noun; corpus tags apply only to the adjective."),
 "6137":("loc","lokal","lokal","-alis","latin-pivot:localis","n26878","The local adjective is from French local, from localis on locus, not the later noun Lokal."),
 "2677":("civ","zivil","zivil","-ilis","latin-pivot:civilis","n8460","The ordinary civilian adjective traces to civilis from civis, distinct from the later nominalizations."),
 "754":("mov","mobil","mobil","-ibil(is)","latin-pivot:movibilis","n29348","Lewis and Short and Pfeifer explicitly identify mobilis as the development of movibilis from movere; neither the surface contraction nor later meaning forms a distinct model."),
 "6016":("liber","liberal","liberal","-alis","latin-pivot:liberalis","n26471","Pfeifer connects liberalis to liber for the adjective. The subsequent political usage does not justify a new formative branch."),
 "1728":("alter","alternativ","alternativ","-n(us)","latin-pivot:alternus","n2028","Pfeifer documents alternus earlier than the adjective's Latin mediated alternative form; German adjectival lexicalization is subsequent."),
 "1729":("alter","Alternative","alternativ","-n(us)","latin-pivot:alternus","n2028","The noun shares the independently documented alternus branch with alternativ, regardless of the precise later French influence."),
 "7925":("nasc","national","national","-tio","latin-pivot:natio","n30462","Nation and its derivative national retain the natio action-noun ancestry. The separate natus/nativus branch is not merged by similar spelling.")
}
def run(w,base,lewis,headfile):
    if (digest(base),digest(lewis),digest(headfile))!=(BASE_LOCK,LS_PIN,PIN):raise ValueError("locked model inputs changed")
    rec=json.loads((w/"pfeifer-exact-head-priority-articles-receipt.json").read_text())
    b=gzip.decompress((w/"pfeifer-exact-head-priority-articles.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=rec["output_sha256"]:raise ValueError("incorrect first batch")
    articles={x["word"]:x for x in map(json.loads,b.splitlines())}
    inp=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=inp["scope_sha256"]:raise ValueError("archival scope draft changed")
    archived={x["scope"].split(":")[-1]:x for x in map(json.loads,b.splitlines())}
    lookup=json.loads(headfile.read_text()); selected={q[5] for q in PLAN.values()}
    classic={e[1].decode():sha256(e[0]).hexdigest() for e in E.finditer(lewis.read_bytes()) if e[1].decode() in selected}
    results=[]
    with sql(base) as d:
        for i,(f,word,doc,component,key,classic_locus,reason) in sorted(PLAN.items()):
            a=archived[i]; q=articles[doc]
            t=d.execute("SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{f}",)).fetchone()
            model=f"stage643:model:{f}:de:{key}"
            if t!=("root",) or (a["word"],a["language"],a["family"],a["authority"])!=(word,"de",f"et11:family:{f}","exact_confirmed_archive_scope") or a["documented_model"] not in (None,model):
                raise ValueError("historically cited adjective or noun is not the exact archived language/root scope")
            if q["url"]!=lookup[doc] or q["status"]!="article_names_exact_head" or len(q["exact_head_sections"])!=1 or word not in q["exact_head_sections"][0]["heads"]:
                raise ValueError("current head cannot be identified in the earlier current article")
            results.append(dict(archive_id=a["scope"],family=a["family"],word=word,language="de",lexeme=a["lexeme"],sense=a["sense"],
              first_component=component,stable_model=model,reference=[q["url"],LS_URL],decision_reason=reason,
              modern_exact_head_article_sha256=q["public_article_byte_sha256"],
              classical_route_anchor=[classic_locus,classic[classic_locus]],later_suffix_confers_no_new_model=True,
              normative_membership_changed=False,model_pool_closed=False,production_changed=False))
    r=dict(scoped_formations=len(results),independent_model_keys=len({x["stable_model"] for x in results}),
           catalogue=SOURCE,archival_model_memberships_changed=0,representatives_certified=0,
           output_sha256=dump(w/"german-pfeifer-priority-suffix-proofs.jsonl.gz",results),production_changed=False)
    (w/"german-pfeifer-priority-suffix-proofs-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","lewis","headfile"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.lewis,a.headfile)
