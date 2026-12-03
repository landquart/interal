"""Allocate only exact French POS source counts when both named head witnesses are unique."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verified_frequency_packet import verify,canonical_pos
from verify_english_gcide_first_models import load
from review_frequency_model_frontier import recalc

PIN="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
TAG={"nom":("noun","NOUN","NOM"),"verbe":("verb","VERB","VER"),"adjectif":("adj","ADJ","ADJ"),"adverbe":("adv","ADV","ADV")}
BOOK="fr/lexique383.livres.lemma.cleaned_ipm6.json"
WEB="fr/lexik.wikipedia.lemma.cleaned_ipm6.json"
def rows(w,n,key):
    raw=gzip.decompress((w/(n+".jsonl.gz")).read_bytes())
    expected="corpus-pos-recovery" if n=="corpus-pos-observations" else "lexique-book-pos"
    if sha256(raw).hexdigest()!=json.loads((w/(expected+"-receipt.json")).read_text())[key]:
        raise ValueError("original publisher POS digest changed")
    return list(map(json.loads,raw.splitlines()))
def go(w,base,repo,native,shared=False,serial=False,bridges=False,reconciled=False,historic_frontier=False,three_prefix_scope=False,multilingual_numbered=False,contact_history=False,scrib_history=False,cross_pivots=False,natio_inter=False,struct_history=False,documentary_packet=None):
    if (digest(base),digest(native))!=(BASE_LOCK,PIN):raise ValueError("fixed current lexical corpus drift")
    label="verified-shared-classical-model-paths" if shared else "french-tlfi-full-classical-formation-paths"
    output="french-shared-classical-original-lexical-frequencies" if shared else "french-tlfi-full-original-lexeme-frequencies"
    if serial:
        label="french-original-parent-and-serial-models"
        output="french-original-parent-and-serial-typed-frequencies"
    if bridges:
        label="french-extended-verified-latin-bridges"
        output="french-extended-verified-latin-bridge-typed-frequencies"
    if reconciled:
        label="independently-reviewed-source-role-model-deltas"
        output="french-source-role-reconciled-original-frequencies"
    if historic_frontier:
        label="french-classical-formation-frontier-reconciled"
        output="french-classical-formation-frontier-original-frequencies"
    if three_prefix_scope:
        label="three-publisher-prefix-history-proofs"
        output="french-three-prefix-scope-original-frequencies"
    if multilingual_numbered:
        label="multilingual-shared-numbered-ancestor-histories"
        output="french-shared-numbered-histories-original-frequencies"
    if contact_history:
        label="contactus-contagio-shared-first-history"
        output="french-contact-lineage-original-frequencies"
    if scrib_history:
        label="scrib-explicit-prefix-recipient-histories"
        output="french-scrib-explicit-prefix-original-frequencies"
    if cross_pivots:
        label="cross-recipient-pinned-latent-classical-pivots"
        output="french-cross-recipient-pivots-original-frequencies"
    if natio_inter:
        label="natio-and-inter-exact-scope-models"
        output="french-natio-inter-original-frequencies"
    if struct_history:
        label="structura-independent-historical-branch-scopes"
        output="french-struct-branch-original-frequencies"
    if documentary_packet:
        label=verify(w,documentary_packet)
        output="french-"+label+"-original-frequencies"
    records=[x for x in load(w,label,"output_sha256") if x["language"]=="fr"
            and not x.get("scope_aggregate_will_not_be_reassigned_until_proven",False)]
    if three_prefix_scope:
        tags={"et11:membership:5263":"adjectif","et11:membership:1587":"nom"}
        records=[x|{"exact_archive_POS":tags[x["archive_id"]]} for x in records]
    web={r["archive_id"]:r for r in rows(w,"corpus-pos-observations","scope_pos_observations_sha") if r["language"]=="fr"}
    books={r["archive_id"]:r for r in rows(w,"lexique-book-pos-scope-observations","sha256")}
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if any(digest(repo/"frequency lists"/s)!=cfg[s]["sha256"] for s in (BOOK,WEB)):
        raise ValueError("approved spelling inputs no longer equal the locked versions")
    if struct_history or documentary_packet:
        records=[r|{"exact_archive_POS":canonical_pos(r["exact_archive_POS"],"fr")} for r in records]
    want={(a["word"],TAG[a["exact_archive_POS"]][0]) for a in records}; current=defaultdict(list)
    with gzip.open(native,"rb") as a:
      for n,b in enumerate(a,1):
        q=json.loads(b);k=q.get("word"),q.get("pos")
        if q.get("lang_code")!="fr" or k not in want:continue
        useful=[i for i,x in enumerate(q.get("senses",())) if x.get("glosses") and not x.get("form_of") and not x.get("alt_of")]
        if useful:current[k].append([n,sha256(b).hexdigest(),useful])
    if n!=404127:raise ValueError("current independent dictionary not complete")
    out=[];holds=Counter();methods=Counter()
    with sql(base) as db:
      for r in records:
        i=r["archive_id"].rsplit(":",1)[-1];word=r["word"]; expected=TAG[r["exact_archive_POS"]]
        u=current[word,expected[0]]
        if len(u)!=1:holds["missing_or_competing_current_POS_head"]+=1;continue
        seen={}
        if i in web:
            p=web[i]
            if (p["word"],p["family"],p["lexeme_id"],p["sense_id"])!=(word,r["family"],r["lexeme"],r["sense"]):
                raise ValueError("wrong French open article scope")
            if p["target_pos"]==expected[1] and p["source_status"] in {"pos_rows_add_no_distinction_to_spelling_aggregate","narrower_pos_stratum_without_lexeme_identity"}:
                if len(p["raw_pos_locators"])!=1:raise ValueError("several original lexical rows have not been tied")
                a,=p["raw_pos_locators"]; q=Decimal(p["measured_stratum_ipm"] or p["approved_aggregate_ipm"])
                if abs(q-Decimal(a[-1]))>Decimal("0.000000501"):raise ValueError("changed typed web frequency")
                seen[WEB]=(float(q),[a])
        if i in books:
            p=books[i]
            if (p["lemma"],p["family"],p["lexeme_id"],p["sense_id"])!=(word,r["family"],r["lexeme"],r["sense"]):
                raise ValueError("wrong French book lexical reading")
            if p["pos"]==expected[2] and p["status"] in {"reconciled_book_lemma_pos_aggregate","narrower_book_pos_stratum"}:
                seen[BOOK]=(float(p["pos_candidate_ipm"]),[z for z in p["original_rows"] if z[1]==expected[2]])
        if not seen:holds["no_reconciled_scoped_primary_POS_counts"]+=1;continue
        row=db.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(word,)).fetchone()
        if row is None:holds["no_approved_main_spelling_rows"]+=1;continue
        obs=[]
        for a in json.loads(row[0])["observations"]:
            s=a["source"];lower=0;high=a["upper_IPM"] if not any(p["match"]!="exact" for p in a["hits"]) else None
            if s in seen:
                lower=seen[s][0]; upper=[x["ipm"] for x in a["hits"] if x["spelling"]==word and x["match"]=="exact"]
                if len(upper)!=1 or upper[0]+5.01e-7<lower:raise ValueError(("typed subset exceeds approved spelling",word,s))
                high=lower;methods[s]+=1
            obs.append(dict(source=s,ipm=[lower,high]))
        v,ipm=recalc(obs,cfg)
        if v[0]<=0:raise ValueError("unproved lexical floor")
        out.append(dict(scope=r["archive_id"],language="fr",family=r["family"],word=word,lexeme=r["lexeme"],sense=r["sense"],
             first_component=r["first_component"],model=r["stable_model"],reference=r["reference"],F=v,weighted_ipm=ipm,ipm_by_source=obs,
             exact_current_open_lexical_scope=u[0],exact_original_typed_source_rows=seen,sense_frequency_asserted=False,production_changed=False))
    receipt=dict(verified_original_French_scopes=len(out),modern_dictionary_rows=n,source_allocations=dict(methods),hold_reasons=dict(holds),
                 output_sha256=dump(w/(output+".jsonl.gz"),out),production_changed=False)
    (w/(output+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","repo","native"):p.add_argument("--"+n,type=Path,required=True)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--shared",action="store_true")
    g.add_argument("--serial",action="store_true")
    g.add_argument("--bridges",action="store_true")
    g.add_argument("--reconciled",action="store_true")
    g.add_argument("--historic-frontier",action="store_true")
    g.add_argument("--three-prefix-scope",action="store_true")
    g.add_argument("--multilingual-numbered",action="store_true")
    g.add_argument("--contact-history",action="store_true")
    g.add_argument("--scrib-history",action="store_true")
    g.add_argument("--cross-pivots",action="store_true")
    g.add_argument("--natio-inter",action="store_true")
    g.add_argument("--struct-history",action="store_true")
    g.add_argument("--documentary-packet")
    a=p.parse_args();go(a.work,a.base,a.repo,a.native,a.shared,a.serial,a.bridges,a.reconciled,a.historic_frontier,a.three_prefix_scope,a.multilingual_numbered,a.contact_history,a.scrib_history,a.cross_pivots,a.natio_inter,a.struct_history,a.documentary_packet)
