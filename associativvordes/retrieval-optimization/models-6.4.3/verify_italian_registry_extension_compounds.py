"""Rebind existing Italian archival readings using exact dated input slots and a separate publisher."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from prepare_development_registry_extension_rebinds import ARCHIVE
from inventory_model_frequency_scopes import BASE_LOCK, MEMBER_LOCK, digest, dump, sql
from verify_manufactura_recipient_cohort import editorial

LABEL="italian-registry-extension-treccani-working-bridges"
IT="edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63"
CASES={
 "13070":("pancarrè","pancarre","формовой хлеб для тостов",146533,
    "44523566ade97b7573994bf78d03039f05329e02ea0c991be0f3a081d6a39624",
    "0a3b3407fd0017589a9b103c087859c81975c9230ade1314e58fe09898119574",
    ("comp. di pan(e)","carré","pane in cassetta"),"affix",("pan","carré"),
    "sandwich bread, especially used for making tramezzini","carré"),
 "13068":("pangrattato","pangrattato","панировочные сухари",206874,
    "ef285f3493474cfd5424dc30eae7a9e7aceab5381d547489f5a6556163763394",
    "ef422a3a263412debc7907f359e9444e0b3b66050ba17e7a458bdda5669e5d86",
    ("comp. di pane","part. pass. di grattare","ridotto in briciole"),"compound",("pane","grattato"),
    "breadcrumb","grattato"),
}
def run(work, registry, base, member,it, editors):
    if (digest(base),digest(member),digest(it))!=(BASE_LOCK,MEMBER_LOCK,IT):
        raise ValueError("fixed archive or dictionary changed")
    if digest(registry)!=ARCHIVE:raise ValueError("signed original registry changed")
    with ZipFile(registry) as archive:
        source=archive.read("database/source_rows.jsonl")
        source_pin=json.loads(archive.read("database/SHA256SUMS.json"))["source_rows.jsonl"]
        if sha256(source).hexdigest()!=source_pin:raise ValueError("signed source table changed")
        pointers={"13068":8607,"13070":8609}
        rows=source.splitlines()
        notices={i:(line,rows[line-1]) for i,line in pointers.items()}
    del source, rows
    idx={v[3]:i for i,v in CASES.items()}
    captured={}
    with gzip.open(it,"rb") as stream:
        for j,raw in enumerate(stream,1):
            if j in idx: captured[idx.pop(j)]=raw
            if not idx:break
    out=[]
    with sql(base) as b,sql(member) as m:
        for i,(word,slug,gloss,line,pin,editor_pin,cues,kind,parts,native_gloss,component) in sorted(CASES.items()):
            n="et11:membership:"+i
            j,row=notices[i]
            r=json.loads(row); a=r["raw"]
            f,l,x,s,old,doc=b.execute("""SELECT family,language,lexeme_id,sense_id,model_id,payload
                 FROM archival_diagnostic WHERE id=? AND word=? AND split='development'""",(n,word)).fetchone()
            d=json.loads(doc)
            if (r["membership_id"],a["id"],a["language"],a["family"],a["word"],a["sense"],a["current_status"])!=(
                n,i,"it","pan",word,gloss,"confirmed") or (f,l)!=("et11:family:pan","it"):
                raise ValueError("different working scope")
            if m.execute("SELECT COUNT(*) FROM archive_evidence WHERE CAST(id AS INTEGER)>=?",(int(i),)).fetchone()[0]:
                raise ValueError("existing export did not miss the registry extension")
            if (d["gloss"],d["source_status"],d["status"],d["role_route"],d["scientific_label"])!=(
                gloss,"confirmed","working_included","derivative_candidate",None):
                raise ValueError("protected or unconfirmed old scope")
            if m.execute("SELECT COUNT(*) FROM development_archive_crosswalk WHERE archive_id=?",(i,)).fetchone()[0]:
                raise ValueError("already signed current linkage; this lane is for missing archive key only")
            raw=captured[i]
            e=json.loads(raw)
            if (sha256(raw).hexdigest(),e["word"],e["pos"],e["lang_code"],len(e["senses"]))!=(pin,word,"noun","it",1):
                raise ValueError("wrong pinned lexical reading")
            if e["senses"][0]["glosses"]!=[native_gloss]:raise ValueError("wrong exact definition")
            (t,)=e["etymology_templates"]
            if (t["name"],t["args"]["2"],t["args"]["3"])!=(kind,*parts):raise ValueError("wrong native composition chain")
            tr=editorial(slug+".html",editor_pin,"https://www.treccani.it/vocabolario/"+slug+"/",cues,editors)
            out.append(dict(archive_id=n,family=f,language=l,word=word,lexeme=x,sense=s,old_model=old,archive_gloss=gloss,
                exact_archive_POS="noun",partition="development",old_archive_working_membership_recovered=True,
                first_component=component+":lexical_compound",stable_model="stage643:model:pan:it:native-compound:"+component,
                reference=[tr,[IT,line,0,pin]],original_registry_row=[source_pin,j,sha256(row).hexdigest()],
                independent_publisher_exact_sense_and_native_chain=True,
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rc=dict(exact_previous_development_links_restored=len(out),validated_old_archive_links_only=True,
        no_new_memberships=True,no_validation_partition_access=True,production_changed=False,registry_sha256=ARCHIVE,
        output_sha256=dump(work/(LABEL+".jsonl.gz"),out))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","registry","base","member","it","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.registry,a.base,a.member,a.it,a.editors)
