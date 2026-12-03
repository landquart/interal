"""Checked documentary determinations from the finite reverse base search.

Data-reviewed rules bind one exact archived word/lexeme/sense, not endings.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import gzip,json
from pathlib import Path
from inventory_model_frequency_scopes import dump

# id: language / family / exact heading / POS / donor / first step / dictionary
REV={
 "11873":("fr","tend","tendance","noun","tendre","-ance","native-suffix:inclination:-ance",
           "https://www.cnrtl.fr/etymologie/tendance","TLFi traces the currently archived tendency noun to tendre with -ance."),
 "12373":("fr","val","valable","adj","valoir","-able","native-suffix:worth_capability:-able",
           "https://www.cnrtl.fr/etymologie/valable","TLFi traces the current valid or acceptable adjective back to valoir, not the separate valor branch."),
 "3288":("fr","curr","recourir","verb","courir","re-","prefix:repetition:re",
          "https://www.cnrtl.fr/etymologie/recourir","The archive means run again, specifically the early native repetition reading; returning or resorting is not used as the source witness."),
 "3556":("fr","dent","dentiste","noun","dent","-iste","native-suffix:profession:-iste",
          "https://www.cnrtl.fr/etymologie/dentiste","The medical-person noun is a derivative of dent with the profession suffix."),
 "3558":("fr","dent","dentier","noun","dent","-ier","native-suffix:object:-ier",
          "https://www.cnrtl.fr/etymologie/dentier","TLFi dates the artificial denture reading under the historical dent + -ier noun; not the physician noun."),
 "3573":("it","dent","dentista","noun","dente","-ista","native-suffix:profession:-ista",
          "https://www.treccani.it/vocabolario/dentista/","The current medical-person noun is from dente; the precise -ista continuation is corroborated by the bound exact reverse source."),
 "3804":("it","dign","degnamente","adv","degno","-mente","native-suffix:adverbial:-mente",
          "https://www.treccani.it/vocabolario/degno/","Treccani lists the ordinary adverb under the adjective degno, the base; the reverse source expressly names -mente."),
 "3990":("fr","exist","coexister","verb","exister","co-","prefix:together:co",
          "https://www.dictionnaire-academie.fr/article/A9C2816","The French borrowing comes through Latin coexistere; the first significant independent element is co- in the donor, not a new native French derivation."),
 "4123":("fr","ferr","ferrique","adj","fer","-ique","native-suffix:relation:-ique",
          "https://www.dictionnaire-academie.fr/article/A9F0531","The trivalent-compound chemical adjective is traced to fer I; structured source supports -ique."),
 "863":("fr","sent","pressentir","verb","sentir","pré-","prefix:before:pre",
        "https://www.cnrtl.fr/etymologie/pressentir","The ordinary anticipation verb belongs to Latin praesentire with prae before sentire; no second modern suffix is introduced."),
}
def read(work,data,r,key):
    b=gzip.decompress((work/data).read_bytes())
    if sha256(b).hexdigest()!=r[key]:raise ValueError("changed source scope or reverse evidence")
    return list(map(json.loads,b.splitlines()))
def go(work):
    rev=json.loads((work/"all-accepted-base-dictionary-routes-receipt.json").read_text())
    src=read(work,"all-accepted-base-dictionary-routes.jsonl.gz",rev,"output_sha256")
    joined=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    a={r["scope"]:r for r in read(work,"integrated-model-scope-evidence.jsonl.gz",joined,"scope_sha256")}
    out=[]
    for i,v in sorted(REV.items()):
        l,f,w,pos,s,part,mod,link,why=v
        ar="et11:membership:"+i;x=a[ar];family="et11:family:"+f
        if (x["word"],x["language"],x["family"],x["authority"])!=(w,l,family,"exact_confirmed_archive_scope") or x["role"]=="base":
            raise ValueError("wrong exact archival target scope "+w)
        opts=[r for r in src if (r["word"],r["language"],r["family"],r["pos"])==(w,l,family,pos)]
        if len(opts)!=1:raise ValueError("nonunique documentary route: "+w)
        v=opts[0];states={"prefix","suffix"}
        exact=[r for line,pin,slots,options in v["loci"] for r in options if r[2]==s and r[3] in states and r[4]==part]
        if len(exact)!=1 or len(v["loci"])!=1 or len(v["archive_base_scopes"])!=1:
            raise ValueError("nonunique direct component route: "+w)
        out.append(dict(archive_id=ar,word=w,family=family,language=l,lexeme=x["lexeme"],sense=x["sense"],
            first_component=part,stable_model=f"stage643:model:{f}:{l}:{mod}",reference=link,
            exact_structured_source_loci=v["loci"],accepted_archival_base=v["archive_base_scopes"][0],
            decision_reason=why,new_membership=False,final_representative=None))
    r=dict(documented_exact_archive_models=len(out),by_language=dict(Counter(x["language"] for x in out)),
        independent_prefix_scopes=sum(x["first_component"].endswith("-") for x in out),
        new_memberships=0,model_pools_closed=0,production_changed=False,
        output_sha256=dump(work/"reviewed-reverse-base-formations.jsonl.gz",out))
    (work/"reviewed-reverse-base-formations-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    go(p.parse_args().work)
