"""Bind tagged original spellings for previously frequency-only old model groups."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
from lxml import html
from decimal import Decimal
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verified_frequency_packet import verify
from verify_english_gcide_first_models import load
from bind_tlfi_full_French_original_lexeme_counts import TAG,BOOK,WEB,rows
from bind_dicca_corpus_lexeme_frequency import SID as ES,URL as ES_URL
from bind_pfeifer_serial_scoped_dlex_frequencies import SOURCE as DE,DOC_URL
from review_frequency_model_frontier import recalc

SPECS={"fr":{"7001":"adj","7005":"noun","8034":"adj"},
       "es":{"696":"noun","8042":"adj","11727":"adj"},
       "de":{"12159":"noun","681":"noun","12690":"noun","11864":"noun","12249":"noun","4960":"noun","7942":"adj","9251":"adj"}}
CONCEDERE_SPECS={"fr":{"2479":"verb","2480":"noun"},"es":{"2497":"verb","2498":"noun"},"de":{"2469":"noun"}}
DIRECT_SPECS={"fr":{"12509":"noun","6730":"verb"},"es":{"1058":"verb","3716":"noun"},"de":{"12824":"noun"}}
PINS={"fr":("224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",404127),
      "es":("b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427",814137),
      "de":("e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520",371793)}
BURL="https://openlexicon.fr/datasets-info/Lexique383/README-Lexique.html"
WURL="https://hdl.handle.net/11403/lexik/v1.0"
DU="https://www.duden.de/rechtschreibung/"
DUDEN={
 "12249":("Kontribution","contributio","besetzten Gebietes"),
 "4960":("Regression","regressio","langsamer Rückgang"),
}
def original_duden(name,latin_form,definition,cache):
    p=cache/(name+".html")
    if not p.exists():return None
    body=p.read_bytes(); d=html.fromstring(body)
    h=d.xpath("string(//h1)").replace("\u00ad","").strip()
    c=d.xpath('//link[@rel="canonical"]/@href')
    x=[" ".join(q.text_content().split()) for q in d.xpath('//*[@id="herkunft"]')]
    y=[" ".join(q.text_content().split()) for q in d.xpath('//*[@id="bedeutungen"]')]
    if len(x)!=1 or len(y)!=1 or c!=[DU+name] or h!=name+", die" or "lateinisch "+latin_form not in x[0] or definition not in y[0]:
        return None
    return [DU+name,sha256(x[0].encode()).hexdigest(),sha256(y[0].encode()).hexdigest()]

def run(w,base,repo,ed,cache,prefix=False,concedere=False,multilingual_numbered=False,contact_history=False,scrib_history=False,cross_pivots=False,natio_inter=False,struct_history=False,documentary_packet=None):
    if digest(base)!=BASE_LOCK:raise ValueError("unchanged archive required")
    sc={q["scope"].split(":")[-1]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    specs=CONCEDERE_SPECS if concedere else (DIRECT_SPECS if prefix else SPECS)
    if multilingual_numbered or contact_history or scrib_history or cross_pivots or natio_inter or struct_history or documentary_packet:
        specs=defaultdict(dict)
        recent="cross-recipient-pinned-latent-classical-pivots" if cross_pivots else ("scrib-explicit-prefix-recipient-histories" if scrib_history else ("contactus-contagio-shared-first-history" if contact_history else "multilingual-shared-numbered-ancestor-histories"))
        if natio_inter:recent="natio-and-inter-exact-scope-models"
        if struct_history:recent="structura-independent-historical-branch-scopes"
        if documentary_packet:recent=verify(w,documentary_packet)
        for a in load(w,recent,"output_sha256"):
            if a["language"] in {"es","de"}:specs[a["language"]][a["archive_id"].split(":")[-1]]=a["exact_archive_POS"]

    if prefix or concedere or multilingual_numbered or contact_history or scrib_history or cross_pivots or natio_inter or struct_history or documentary_packet:
        lane=recent if (multilingual_numbered or contact_history or scrib_history or cross_pivots or natio_inter or struct_history or documentary_packet) else ("verified-concedere-classical-prefix-roles" if concedere else "known-classical-prefix-direct-archived-scopes")
        for a in load(w,lane,"output_sha256"):
            i=a["archive_id"].split(":")[-1]
            if i not in specs.get(a["language"],{}):continue
            x=sc[i]
            if (x["family"],x["word"],x["lexeme"],x["sense"])!=(a["family"],a["word"],a["lexeme"],a["sense"]) or x["documented_model"] not in (None,a["stable_model"]):
                raise ValueError("new strict prefix links have different reading")
            sc[i]=x|{"documented_model":a["stable_model"],"documented_first_component":a["first_component"]}

    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if any(digest(repo/"frequency lists"/s)!=cfg[s]["sha256"] for s in (BOOK,WEB,ES,DE)):raise ValueError("original approved source changed")
    de_raw=gzip.decompress((w/"dlex-v2/dlex-tagged-lemma-pos-scopes.jsonl.gz").read_bytes())
    der=json.loads((w/"dlex-v2/dlex-tagged-lemma-pos-receipt.json").read_text())
    if sha256(de_raw).hexdigest()!=der["sha256"]:raise ValueError("German original published POS bytes changed")
    er=gzip.decompress((w/"corpes-original-lemma-pos-scopes.jsonl.gz").read_bytes())
    esr=json.loads((w/"corpes-original-lemma-pos-receipt.json").read_text())
    if sha256(er).hexdigest()!=esr["pos_scope_sha256"]:raise ValueError("Spanish original published POS bytes changed")
    corpusde={r["archive_id"]:r for r in map(json.loads,de_raw.splitlines())}
    corpuses={r["archive_id"]:r for r in map(json.loads,er.splitlines())}
    fweb={r["archive_id"]:r for r in rows(w,"corpus-pos-observations","scope_pos_observations_sha") if r["language"]=="fr"}
    fbook={r["archive_id"]:r for r in rows(w,"lexique-book-pos-scope-observations","sha256")}
    out=[];metrics=Counter()
    with sql(base) as d:
      for l,dd in specs.items():
        wp={(sc[i]["word"],p):i for i,p in dd.items()}
        f=ed/(l+".gz")
        if digest(f)!=PINS[l][0]:raise ValueError("current scoped dictionary changed")
        pat=re.compile(rb'"word"\s*:\s*"(?:'+b"|".join(sorted(re.escape(k.encode()) for k,p in wp))+rb')"')
        lx=defaultdict(list)
        with gzip.open(f,"rb") as g:
            for n,b in enumerate(g,1):
                if not pat.search(b):continue
                a=json.loads(b);k=(a.get("word"),a.get("pos"))
                if k not in wp or a.get("lang_code")!=l:continue
                content=[i for i,s in enumerate(a.get("senses",())) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
                if content:lx[wp[k]].append([n,sha256(b).hexdigest(),content])
        if n!=PINS[l][1]:raise ValueError("incomplete current dictionary")
        for i,p in dd.items():
            a=sc[i];word=a["word"]
            if not a["documented_model"] or a["language"]!=l or a["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"}:
                raise ValueError("target not exact confirmed historical derivative")
            proof=None
            if l=="de" and i=="12159":
                metrics[l,"explicitly_separate_specialist_lexical_readings_kept_open"]+=1;continue
            if len(lx[i])!=1:
                if l=="de" and i in DUDEN and not lx[i]:
                    proof=original_duden(*DUDEN[i],cache)
                if proof is None:metrics[l,"missing_or_same_POS_competing_lexical_head"]+=1;continue
            here={}
            if l=="de":
                x=corpusde.get(i)
                if x is None:metrics[l,"no_archival_original_PoS_source_profile"]+=1;continue
                requested={"noun":"noun","adjective":"adj","adj":"adj","verb":"verb"}
                if requested.get(x["requested_pos"])!=p or x["condition"] not in ("verified_exact_case_lemma_all_counts_in_requested_pos","verified_exact_case_with_narrower_requested_pos"):
                    metrics[l,"German_exact_approved_POS_not_verified"]+=1;continue
                here[DE]=(float(x["raw_selected_pos_ipm"]),x["source_locators"],DOC_URL)
            elif l=="es":
                x=corpuses.get(i)
                if x is None:metrics[l,"no_archival_original_PoS_source_profile"]+=1;continue
                if x["grammatical_code"]!={"noun":"N","adj":"A","verb":"V"}[p] or x["source_status"]!="reconciled_labeled_lemma_POS":
                    metrics[l,"Spanish_exact_approved_POS_not_verified"]+=1;continue
                here[ES]=(float(x["positive_lemma_POS_ipm"]),x["exact_POS_loci"],ES_URL)
            else:
                x=fweb.get(i)
                if x is None:metrics[l,"no_archival_original_PoS_source_profile"]+=1;continue
                j={"noun":("NOUN","NOM"),"adj":("ADJ","ADJ"),"verb":("VERB","VER")}[p]
                if x["target_pos"]==j[0] and x["source_status"] in {"pos_rows_add_no_distinction_to_spelling_aggregate","narrower_pos_stratum_without_lexeme_identity"}:
                    here[WEB]=(float(x["measured_stratum_ipm"] or x["approved_aggregate_ipm"]),x["raw_pos_locators"],WURL)
                b=fbook.get(i)
                if b and b["pos"]==j[1] and b["status"] in {"reconciled_book_lemma_pos_aggregate","narrower_book_pos_stratum"}:
                    if (b["lemma"],b["lexeme_id"],b["sense_id"],b["family"])!=(word,a["lexeme"],a["sense"],a["family"]):raise ValueError("French book lexical scope drift")
                    here[BOOK]=(float(b["pos_candidate_ipm"]),b["original_rows"],BURL)
            if (x["word"],x["lexeme_id"],x["sense_id"],x["family"])!=(word,a["lexeme"],a["sense"],a["family"]):raise ValueError("original tag data not attached to the named exact lexical scope")
            if not here:metrics[l,"no_verified_original_PoS_source"]+=1;continue
            raw,=d.execute("SELECT payload FROM spelling_frequency WHERE language=? AND word=? AND mode='exact'",(l,word)).fetchone()
            obs=[];usable={}
            for z in json.loads(raw)["observations"]:
                s=z["source"];hi=None if any(x["match"]!="exact" for x in z["hits"]) else z["upper_IPM"];lo=0
                if s in here:
                    f,ls,url=here[s]
                    if s==DE:
                        before=[t["ipm"] for t in z["hits"] if t["spelling"].casefold()==word.casefold()]
                        if len(before)!=1 or abs(before[0]-x["published_spellings_only_ipm"])>0.000000501:
                            before=[]
                    else:before=[t["ipm"] for t in z["hits"] if t["spelling"]==word and t["match"]=="exact"]
                    if not before or min(before)+0.000000501<f:
                        metrics[l,"typed_counts_not_verified_inside_exact_approved_spelling"]+=1
                    elif f>0:
                        hi=lo=f;usable[s]=[f,ls,url]
                obs.append(dict(source=s,ipm=[lo,hi]))
            if not usable:continue
            r,t=recalc(obs,cfg)
            out.append(dict(scope=a["scope"],language=l,family=a["family"],word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=a["documented_first_component"],model=a["documented_model"],F=r,weighted_ipm=t,ipm_by_source=obs,
                reference=[x[2] for x in usable.values()]+([proof[0]] if proof else []),typed_exact_source_locators=usable,
                positive_unique_current_PoS_lexical_loc=proof if proof else lx[i][0],no_specific_sense_frequency_allocated=True,
                final_representative=None,production_changed=False))
            metrics[l,"processed"]+=1
    output="three-language-strict-prefix-typed-evidence" if prefix else "three-language-old-frequency-frontier-typed-evidence"
    if concedere:output="three-language-concedere-original-typed-frequencies"
    if multilingual_numbered:output="spanish-german-shared-numbered-histories-original-frequencies"
    if contact_history:output="spanish-german-contact-lineage-original-frequencies"
    if scrib_history:output="spanish-german-scrib-explicit-prefix-original-frequencies"
    if cross_pivots:output="spanish-german-cross-recipient-pivots-original-frequencies"
    if natio_inter:output="spanish-german-natio-inter-original-frequencies"
    if struct_history:output="spanish-german-struct-branch-original-frequencies"
    if documentary_packet:output="spanish-german-"+recent+"-original-frequencies"
    p=dict(exact_independent_source_PoS_lanes=len(out),per_language=[[l,k,n] for (l,k),n in sorted(metrics.items())],
       production_changed=False,no_lexeme_or_sense_frequency_inferred_from_absence=True,
       output_sha256=dump(w/(output+".jsonl.gz"),out))
    (w/(output+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","base","repo","ed","cache"):p.add_argument("--"+a,type=Path,required=True)
    p.add_argument("--prefix",action="store_true")
    p.add_argument("--concedere",action="store_true")
    p.add_argument("--multilingual-numbered",action="store_true")
    p.add_argument("--contact-history",action="store_true")
    p.add_argument("--scrib-history",action="store_true")
    p.add_argument("--cross-pivots",action="store_true")
    p.add_argument("--natio-inter",action="store_true")
    p.add_argument("--struct-history",action="store_true")
    p.add_argument("--documentary-packet")
    x=p.parse_args();run(x.work,x.base,x.repo,x.ed,x.cache,x.prefix,x.concedere,x.multilingual_numbered,x.contact_history,x.scrib_history,x.cross_pivots,x.natio_inter,x.struct_history,x.documentary_packet)
