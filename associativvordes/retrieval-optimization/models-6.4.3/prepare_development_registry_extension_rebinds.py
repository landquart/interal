"""Recover original source locators where a prior DOCX export lacked the later archive IDs."""
from argparse import ArgumentParser
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from bind_direct_archive_formations import POS,normal,readings
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump,sql,MEMBER_LOCK

LABEL="stage643-development-registry-extension-rebind-queue"
ARCHIVE="1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72"

def run(w,source,overlay,native):
    if (digest(source),digest(overlay))!=(ARCHIVE,MEMBER_LOCK): raise ValueError("archive source pin changed")
    x="stage643-exclusive-outstanding-evidence"
    groups=locked(w,x+".jsonl.gz",x+"-receipt.json","output_sha256")
    archive={g["model_id"]:g for g in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")}
    chosen={}
    for g in groups:
        if g["first_actual_blocker"]!="no_current_admissibility_proof":continue
        for r in archive[g["old_model"]]["archive_scope_rows"]:
            if r["input_partition"]=="development":chosen[r["id"]]=g
    with sql(overlay) as db:
        cutoff=max(int(r[0]) for r in db.execute("SELECT id FROM archive_evidence"))
        excluded=set(db.execute("SELECT development_id FROM development_archive_crosswalk"))
    omitted={i:r for i,r in chosen.items() if int(i.rsplit(":",1)[1])>cutoff and (i,) not in excluded}
    options={r["archive_id"]:r for r in locked(native,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
             if r["archive_id"] in omitted}
    out=[];seen=set();by=Counter()
    def pull(z,pins,name):
        b=z.read("database/"+name)
        if sha256(b).hexdigest()!=pins[name]:raise ValueError("source item changed")
        return b.splitlines()
    with ZipFile(source) as z:
        pins=json.loads(z.read("database/SHA256SUMS.json"))
        for j,line in enumerate(pull(z,pins,"source_rows.jsonl"),1):
            # Parse only records with an exact previously listed working identity.
            if not any(i in omitted for i in [m.decode() for m in line.split(b'"') if m.startswith(b'et11:membership:')]):continue
            rec=json.loads(line);i=rec["membership_id"]
            if i not in omitted:continue
            g=omitted[i];raw=rec["raw"];ar=options[i];aid=i.rsplit(":",1)[1]
            if ((g["family"],g["language"],ar["word"],aid)!=("et11:family:"+raw["family"],raw["language"],raw["word"],raw["id"])
                or (rec["locator"]["source_record_id"],raw["current_status"])!=(aid,"confirmed") or i in seen):
                raise ValueError("registry locator does not agree with an exact confirmed working archive row")
            seen.add(i)
            gloss=normal(raw["sense"]);pos=POS.get(raw["pos"].lower())
            candidates=[]
            for a in ar["article_options"]:
                if pos!=a["pos"]:continue
                for r in readings(a):
                    cand=dict(article=[a["pin"],a["line"],a["raw_sha256"]],slot=r["slot"],
                              literal_archive_gloss=bool(gloss and gloss in {normal(t) for t in r["glosses"]}))
                    candidates.append(cand)
            matches=sum(r["literal_archive_gloss"] for r in candidates)
            tag=("one_literal_gloss_needs_historical_review" if matches==1 else
                 "multiply_matching_meanings_need_disambiguation" if matches>1 else
                 "native_lexical_slots_need_gloss_mapping" if candidates else "needs_independent_article")
            by[tag]+=1
            out.append(dict(archived_scope=i,archive_group=g["old_model"],language=g["language"],family=g["family"],word=ar["word"],lexeme=ar["lexeme"],sense=ar["sense"],
                original_registry_row=[pins["source_rows.jsonl"],j,sha256(line).hexdigest()],historical_source_references_present=bool(raw["sources"]),
                normalized_native_locators=candidates,next_source_action=tag,working_admission_not_granted_by_link_lookup=True))
    if seen!=set(omitted):raise ValueError("unaccounted missing exact development source row")
    out.sort(key=lambda r:r["archived_scope"])
    result=dict(original_export_last_source_id=cutoff,old_development_register_scopes_found=len(out),
        compatible_archive_ids_outside_earlier_export=len(omitted),by_next_source_action=dict(by),
        groups_touched=len({r["archive_group"] for r in out}),protected_validation_source_rows_read_for_comparison=False,
        working_admissions_granted=0,production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","source","overlay","native"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.source,a.overlay,a.native)
