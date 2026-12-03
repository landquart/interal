"""Rebind exact already-confirmed development lexemes to reopened documentary evidence."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from verify_manufactura_recipient_cohort import editorial

LABEL="pan-reopened-exact-archival-development-bridges"
IT="edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63"
CASES={
 "13054":("panare","verb","панировать",203239,"ec1686ed98da3a701c377a70368e691d591a1817a24ccbc7b90a6b5f9570ab29",
          "d02b66faa957b59d7b1bfaab58986b50a29a15094bb37ef5da2fd4fd9ef43c6a",("der. di pane","pangrattato"),
          "From pane + -are.","-are:denominal_verb","native-suffix:denominal-verb:-are"),
 "13069":("panforte","noun","итальянский пряный сладкий хлеб",10218,"a369a152d214a5f0cc7ca02d31dae3c1ab730b06b917bd53916b2e358a0c4573",
          "24e4ddeabd1ff60b50d0e4acccc2b7f5cec819d736ae5edd1ee9df7f4f17aac4",("comp. di pane","tipico dolce senese"),
          "From pane (“bread”) + forte (“strong”).","forte:lexical_compound","native-compound:forte"),
}
def run(work,base,member,it,editors):
    if (digest(base),digest(member),digest(it))!=(BASE_LOCK,MEMBER_LOCK,IT):
        raise ValueError("fixed archive or dictionary changed")
    out=[]
    with sql(base) as b,sql(member) as m:
        for i,(word,pos,gloss,line,pin,editor_pin,cues,etym,component,model) in CASES.items():
            n="et11:membership:"+i
            f,l,x,s,old,split,doc=b.execute("""SELECT family,language,lexeme_id,sense_id,model_id,split,payload
                 FROM archival_diagnostic WHERE id=? AND word=?""",(n,word)).fetchone()
            d=json.loads(doc)
            if (f,l,split,d["gloss"],d["source_status"],d["status"],d["role_route"],d["scientific_label"])!=(
                "et11:family:pan","it","development",gloss,"confirmed","working_included","derivative_candidate",None):
                raise ValueError("protected, different, or unconfirmed old scope")
            if m.execute("SELECT COUNT(*) FROM development_archive_crosswalk WHERE archive_id=?",(i,)).fetchone()[0]:
                raise ValueError("already signed current linkage; this lane is for missing archive key only")
            candidates=m.execute("""SELECT source_json FROM extended_article_reading
                 WHERE exact_family=? AND language=? AND word=? AND status='confirmed_documentary_current_correspondence'
                   AND archive_sha=? AND line=? AND slot=0""",(f,l,word,IT,line)).fetchall()
            (raw,)=candidates[0] if len(candidates)==1 else (None,)
            r=json.loads(raw or "{}")
            if r.get("exact_verified_slots")!=[dict(archive_sha256=IT,line=line,pos=pos,raw_sha256=pin,slot=0)] or r.get("canonical_membership_changed") is not False:
                raise ValueError("not a uniquely verified reopened native slot")
            with gzip.open(it,"rb") as stream: native=next(islice(stream,line-1,line))
            e=json.loads(native)
            if (sha256(native).hexdigest(),e["word"],e["pos"],e["lang_code"],e["etymology_text"])!=(pin,word,pos,"it",etym) or not e["senses"][0].get("glosses"):
                raise ValueError("wrong pinned lexical reading or formation")
            tr=editorial(word+".html",editor_pin,"https://www.treccani.it/vocabolario/"+word+"/",cues,editors)
            if tr[0]!=r["independent_reference"]:raise ValueError("publisher identity changed")
            out.append(dict(archive_id=n,family=f,language=l,word=word,lexeme=x,sense=s,old_model=old,archive_gloss=gloss,
                exact_archive_POS=pos,partition=split,old_archive_working_membership_recovered=True,
                first_component=component,stable_model="stage643:model:pan:it:"+model,
                reference=[tr,[IT,line,0,pin]],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rc=dict(exact_previous_development_links_restored=len(out),validated_old_archive_links_only=True,
        no_new_memberships=True,no_validation_partition_access=True,production_changed=False,output_sha256=dump(work/(LABEL+".jsonl.gz"),out))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","member","it","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.base,a.member,a.it,a.editors)
