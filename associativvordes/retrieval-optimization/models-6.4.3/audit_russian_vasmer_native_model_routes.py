"""Restore the owner-provided complete Vasmer edition as scoped Russian model evidence."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv,gzip,io,json,re,unicodedata as U
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from lxml import html
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
PIN="8194a0b81cccf19082db052ddd5290172f30b0acb460b500b30e13f1f36878c6"
CTR="https://starling.rinet.ru/"
THIS_REVIEW=frozenset("2534 4483 5658 7687 1390 8005 1660 12751 11354 8004".split())
DIRECT=re.compile(r"(?:производн(?:ое|ая|ый|ые)\s+от|образован(?:о|а|ный|ная|ное)?\s+от|из\s+того\s+же\s+глагола|от\s+глаг(?:ола|\.)|заимств(?:овано|ование)\s+из)\s*$",re.I)
UNCERTAIN=re.compile(r"\b(?:возможно|вероятно|предположительно|недостоверно|неясно|сомнительно|скорее всего)\b",re.I)
LATE=re.compile(r"\b(?:ср\.|сравни|родственно|словен\.|англ\.|лит\.)",re.I)
RUS=re.compile(r"[а-яё-]+",re.I)
def norm(x):return U.normalize("NFC",x).casefold().replace("\u0301","").replace("\u0341","").strip()
def cps(s):
    par=html.fragment_fromstring(s or " ", create_parent="div");prev=par.text or ""
    for x in par:
        form=norm(x.text_content())
        sentence=re.split(r"[!?;]|\.(?=\s+[А-Я])",prev)[-1]
        if x.tag=="i" and RUS.fullmatch(form) and DIRECT.search(sentence[-100:]) and not (UNCERTAIN.search(sentence) or LATE.search(sentence)):
            yield form
        prev+=x.text_content()+(x.tail or "")
def run(w,source,member,filtered):
    if (digest(source),digest(member))!=(PIN,MEMBER_LOCK):raise ValueError("wrong independent owner snapshot")
    fb=digest(filtered)
    step=json.loads((filtered.parent/"MANIFEST-Interal_6.4_dictionary_evidence.json").read_text())
    if [r["sha256"] for r in step if r["path"].endswith("/vasmer.sqlite")]!=[fb]:raise ValueError("earlier documentary catalogue drift")
    ir=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=ir["scope_sha256"]:raise ValueError("identity manifest changed")
    docs=defaultdict(list); known=defaultdict(set); tab=Counter(); cfg={}
    with sql(member) as d:
        cfg={i:p for i,p in d.execute("SELECT id,pos FROM archive_evidence WHERE archive_status='confirmed'")}
    for x in map(json.loads,a.splitlines()):
        if x["language"]!="ru" or x["authority"]!="exact_confirmed_archive_scope" or not x["family"]:continue
        if x["role"]=="base":known[x["family"]].add(norm(x["word"]));continue
        if x["role"] not in {"representative","member"}:continue
        tab["admitted_derivative_scopes"]+=1
        if x["documented_model"] and x["scope"].rsplit(":",1)[-1] not in THIS_REVIEW:
            tab["already_proven"]+=1;continue
        docs[norm(x["word"])].append(x)
    with sql(filtered) as d: old={i for i, in d.execute("SELECT number FROM article")}
    collection=defaultdict(list); allrows=0; old_kept=set()
    with ZipFile(source) as z:
        a=z.read("vasmer-master/articles.csv")
        csv_sha=sha256(a).hexdigest()
        rows=csv.DictReader(io.StringIO(a.decode()),delimiter="\t")
        for n,row in enumerate(rows,2):
            allrows+=1
            if n in old:old_kept.add(n)
            key=norm(row["word"])
            if key not in docs:continue
            row_digest=sha256(json.dumps(row,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()).hexdigest()
            found=set(cps(row["origin"]))|set(cps(row["trubachev"]))
            datum=dict(source_record=n,last_physical_line=rows.line_num,head_raw=row["word"],pages=row["pages"],
               exact_article_content_sha256=row_digest,earlier_catalogue_carried=n in old,explicit_russian_ancestry_targets=sorted(found),
               competing_wording_in_origin=bool(UNCERTAIN.search(row["origin"])))
            collection[key].append(datum)
    route_rows=[]
    for k,xx in sorted(docs.items()):
        recs=collection.get(k,[])
        if not recs:tab["modern_exact_head_missing"]+=len(xx);continue
        tab["modern_exact_head_found"]+=len(xx)
        for x in xx:
            options=[dict(a,strict_native_base_spelling_hits=sorted(set(a["explicit_russian_ancestry_targets"])&known[x["family"]])) for a in recs]
            state="single_exact_spelling_article_not_yet_reading_proof" if len(options)==1 else "several_exact_spelling_articles_require_reading_resolution"
            tab[state]+=1
            tab["new_exact_head_scope_outside_previous_catalogue"]+=int(not any(a["earlier_catalogue_carried"] for a in options))
            tab["direct_native_ancestry_to_known_base_scope"]+=int(any(a["strict_native_base_spelling_hits"] for a in options))
            route_rows.append(dict(archive_id=x["scope"],family=x["family"],lexeme=x["lexeme"],sense=x["sense"],word=x["word"],
                archive_pos=cfg[x["scope"].rsplit(":",1)[-1]],evidence=options,exact_scope_review_status=state,
                independent_source_route_does_not_confirm_model=True,normative_membership_changed=False))
    if old_kept!=old:raise ValueError("all earlier author article records must remain traceable")
    r=dict(dictionary="Vasmer's Etymological Dictionary (owner-provided digitized Russian edition)",size_all_original_articles=allrows,
        published_source_reference=CTR,csv_sha256=csv_sha,archive_zip_sha256=PIN,
        earlier_catalogue_articles=len(old),all_earlier_catalogue_article_numbers_traceable=True,
        current_scope_census=dict(tab),new_model_assignments=0,actual_frequency_changed=False,source_prose_redistributed=False,production_changed=False,
        output_sha256=dump(w/"russian-vasmer-exact-head-formation-routes.jsonl.gz",route_rows))
    (w/"russian-vasmer-exact-head-formation-routes-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","member","filtered"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.member,a.filtered)
