"""Find dictionary-attested spellings and inflections of pending WaCky competitors."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load

PINS={"fr":("224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",404127),
      "it":("b82f0e6bd9f134403c0765a7c60e8d1d7401748a31962cf547de88aa445848ca5",624122)}
POS={"noun":"noun","verb":"verb","adj":"adj","adv":"adv"}
def run(w,ed):
    pins={f[0]:f[3] for z in (ed/"sources.tsv").read_text().splitlines() if (f:=z.split("\t"))}
    candidates=load(w,"wacky-outside-exact-original-spelling-census","output_sha256")
    results=[];counts=Counter()
    for lang in ("fr","it"):
        fixed=[z for z in candidates if z["language"]==lang and z["original_lemma_bucket_ipm"] is not None]
        wanted=defaultdict(set)
        for z in fixed:
            k=z["exact_lowercase_lemma"];wanted[k].update(POS[p] for m,v,p in z["scoped_model_POS_routes"] if p in POS)
        pats=b"|".join(sorted(re.escape(x.encode("utf-8")) for x in wanted))
        relevant=re.compile(rb'"word"\s*:\s*"(?:'+pats+rb')"')
        forms=defaultdict(list);aliases=defaultdict(list)
        filename=ed/(lang+".gz")
        if digest(filename)!=pins[lang]:raise ValueError("modern lexical edition changed")
        with gzip.open(filename,"rb") as f:
            for n,b in enumerate(f,1):
                if not relevant.search(b):continue
                r=json.loads(b);word=r.get("word","");pos=r.get("pos")
                if r.get("lang_code")!=lang:continue
                loc=[n,sha256(b).hexdigest()]
                for s in r.get("senses",()):
                    for title in ("alt_of","form_of"):
                        for k in s.get(title,()):
                            base=k.get("word","").casefold()
                            if base in wanted and pos in wanted[base] and word.casefold()!=base:
                                aliases[base,pos].append([word,title,loc])
                lo=word.casefold()
                if lo not in wanted or pos not in wanted[lo]:continue
                head=[s for s in r.get("senses",()) if s.get("glosses") and not s.get("alt_of") and not s.get("form_of")]
                if not head:continue
                x=[]
                for y in r.get("forms",()):
                    z=y.get("form","");tags=y.get("tags",())
                    if not isinstance(z,str) or z.casefold()==lo or not z.isalpha() or any(t in tags for t in ("table-tags","inflection-template")):continue
                    x.append([z,tags,loc])
                forms[lo,pos].append([word,loc,x])
        if n!=PINS[lang][1]:raise ValueError("complete edition row count changed")
        for a in fixed:
            k=a["exact_lowercase_lemma"]
            for pos in sorted(wanted[k]):
                mode="unique_documented_open_dictionary_head" if len(forms[k,pos])==1 else "zero_or_multiple_current_head_routes"
                counts[lang,mode]+=1
                results.append(dict(word=k,language=lang,POS=pos,
                    number_of_PoS_heads_seen=len(forms[k,pos]),head_and_form_inventory=forms[k,pos],reverse_explicit_form_or_alias_loci=aliases[k,pos],
                    spelling_leads=a["scoped_model_POS_routes"],source_counts_unchanged=True,
                    whole_raw_corpus_lexical_preimage_not_yet_certified=True,positive_lexeme_or_sense_freq_not_awarded=True,production_changed=False))
    r=dict(working_candidate_POS_lanes=len(results),by_language=[[k,m,n] for (k,m),n in sorted(counts.items())],
        frequency_not_allocated=True,production_changed=False,output_sha256=dump(w/"wacky-modern-candidate-exact-form-alias-audit.jsonl.gz",results))
    (w/"wacky-modern-candidate-exact-form-alias-audit-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","ed"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.ed)
