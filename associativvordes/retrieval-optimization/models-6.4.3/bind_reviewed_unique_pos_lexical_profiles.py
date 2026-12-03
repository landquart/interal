"""Bind reviewed ordinary lexical heads to their actual reconciled corpus POS rows.

A dictionary sense in the same lexical article is not a separate corpus count.
These are affirmative dictionary-reviewed identities, not automatic POS-to-word
allocation. The scope's lexical frequency can still be an interval.
"""
from argparse import ArgumentParser
from collections import defaultdict,Counter
import gzip,json
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from review_frequency_model_frontier import recalc
from recover_dlex_tagged_lemma_frequency import SID

FR={
 "9266":("portage","NOUN","NOM","Ordinary lexical carrying noun; different modern applications remain senses, not separate occurrence totals."),
 "4122":("ferreux","ADJ","ADJ","The current exact adjective; nouns and separately lexicalized forms are not counted."),
 "4124":("ferrite","NOUN","NOM","The current iron-related noun; unrelated spellings and unreconciled book records are not allocated."),
 "11882":("attention","NOUN","NOM","The ordinary attention noun is separate from any independently tagged interjection."),
 "9182":("disposition","NOUN","NOM","The current arrangement noun with unseparated standard extensions."),
 "11302":("structure","NOUN","NOM","The ordinary noun for a structure; current usages are not allocated to individual meanings."),
 "9176":("proposition","NOUN","NOM","The ordinary proposition noun, with no separate count for grammatical or logical senses."),
 "9165":("position","NOUN","NOM","The ordinary position noun."),
 "11170":("station","NOUN","NOM","The ordinary place/station noun; no genre-specific sense allocation."),
 "506":("inscription","NOUN","NOM","The ordinary inscription noun, not a separate frequency estimate for a written message."),
 "9171":("exposition","NOUN","NOM","Ordinary exposition noun as a lexical article, preserving different exhibit senses."),
 "1033":("convention","NOUN","NOM","Ordinary agreement noun with related institutional and customary senses."),
 "1585":("actif","ADJ","ADJ","Exact adjective; separately tagged noun and financial noun usages are excluded."),
 "7946":("nation","NOUN","NOM","One ordinary noun, with typed book occurrences used and other unreconciled lane held."),
 "10550":("conséquence","NOUN","NOM","Ordinary consequence noun with its current ordinary figurative uses."),
 "9174":("opposition","NOUN","NOM","Ordinary opposition noun, with no separate count per political usage."),
 "12258":("distribution","NOUN","NOM","Ordinary distribution noun."),
 "8599":("passion","NOUN","NOM","One ordinary noun including affect and suffering, without allocating one doctrinal reading."),
 "3429":("tradition","NOUN","NOM","Ordinary tradition noun, not a frequency only of orally transmitted practice."),
 "1260":("efficace","ADJ","ADJ","The exact effective adjective, excluding separately tagged uses."),
 "12436":("vérité","NOUN","NOM","Ordinary truth noun with closely related senses not separately counted."),
 "12440":("véritable","ADJ","ADJ","One ordinary adjective, separate from the noun vérité."),
 "1258":("fait","NOUN","NOM","The ordinary lexical noun for a fact or deed is separated from the homographic past participle."),
 "11883":("attendre","VERB","VER","The exact ordinary waiting verb. Its other senses are not separately quantified."),
 "7947":("national","ADJ","ADJ","Exact adjective, with separately tagged nouns and person titles excluded."),
 "1588":("activité","NOUN","NOM","The ordinary noun, retaining its modern activity senses in one corpus entry."),
 "11788":("obtenir","VERB","VER","The ordinary lexical verb for obtaining, without assigning separate frequency to particular kinds of outcomes."),
 "11304":("construire","VERB","VER","The ordinary construction verb with figurative and technical extensions, not distinct corpus senses."),
 "11305":("construction","NOUN","NOM","The ordinary noun, including process and its product within the entry."),
 "2488":("accès","NOUN","NOM","One historically attested noun, with its senses retained together."),
 "770":("mouvement","NOUN","NOM","One ordinary noun, without a special subcount for a social movement."),
 "3097":("création","NOUN","NOM","One ordinary noun for creation. The compatible books bin is used, not the unreconciled other row."),
 "11873":("tendance","NOUN","NOM","An ordinary noun under one TLFi historical formation; do not isolate its literal, human or statistical senses."),
 "12373":("valable","ADJ","ADJ","The exact adjective derived from valoir, not selected substantivizations."),
 "3556":("dentiste","NOUN","NOM","The common noun for the clinician including ordinary specializations."),
 "3558":("dentier","NOUN","NOM","The related tooth-row and denture readings belong together in this noun, not independent corpus sense totals."),
 "3990":("coexister","VERB","VER","One ordinary verb historically continuing coexsistere."),
 "4123":("ferrique","ADJ","ADJ","The adjective derived from the element fer I, not the apparent rock-name or another head."),
 "863":("pressentir","VERB","VER","The one historically prefixed lexical verb, not a frequency isolated to premonitions."),

 "11776":("tenable","ADJ","ADJ","Scope covers the one historical adjective formed from tenir, not individual senses."),
 "3784":("dignement","ADV","ADV","Reviewed ordinary adverb with no separate lexical homograph."),
 "9669":("puriste","ADJ","ADJ","Use the exact adjective only; the independently classified noun is not included."),
 "9670":("purisme","NOUN","NOM","One ordinary French noun with several senses; no separate sense count."),
 "12696":("vocal","ADJ","ADJ","Use the ordinary adjective about the voice, excluding the separate lexical noun or music acronym."),
 "148":("monoculaire","ADJ","ADJ","The exact ordinary adjective about one eye, not a nominalized device label."),
 "149":("oculaire","ADJ","ADJ","The exact adjective about the eye; instrumental and optical noun uses are separate."),
 "3359":("curieux","ADJ","ADJ","The curious/strange senses are one adjective; nominalized uses are not imported."),
 "4230":("final","ADJ","ADJ","The ordinary adjective; the noun for a final or finale is not charged to it."),
 "684":("audience","NOUN","NOM","The whole common noun, without attributing the total to a single court or public-audience sense."),
 "688":("auditeur","NOUN","NOM","The reviewed common agent noun; ordinary listening and specialized roles are preserved as senses."),
 "7948":("naturel","ADJ","ADJ","The common adjective rather than substantivized noun usages."),
 "7949":("nature","NOUN","NOM","The common noun in the exact reconciled book stratum. The unreconciled other corpus is not imported."),
 "7961":("naturaliste","NOUN","NOM","The noun for the person; independently tagged adjectival uses are not imported."),
 "923":("immortel","ADJ","ADJ","The ordinary adjective, excluding separate nominal designations."),
 "925":("mortel","ADJ","ADJ","The ordinary adjective, not the nominalized human being."),
 "9568":("pugnace","ADJ","ADJ","The ordinary adjective, without transferring independent spellings."),
 "10227":("santé","NOUN","NOM","One ordinary noun; exact lowercase scope rather than a proper name."),
 "11718":("temporaire","ADJ","ADJ","The adjective is separate from noun uses in the tagged source."),
 "11722":("temporairement","ADV","ADV","The single ordinary manner adverb derives from temporaire; no unrelated adverb head."),
 "3157":("crédible","ADJ","ADJ","The single ordinary adjective is independent of the nominalized grammatical category."),
 "3360":("curiosité","NOUN","NOM","The feeling and its object are different senses of one documentary noun, not treated as independently counted."),
 "4238":("finalité","NOUN","NOM","Purpose and the technical philosophical extension are one noun."),
 "928":("mortalité","NOUN","NOM","Mortality and its quantified expression occupy one dictionary noun."),
 "929":("immortalité","NOUN","NOM","The ordinary noun for the quality of not being subject to death."),
 "9573":("pugnacité","NOUN","NOM","The whole ordinary noun, not only its physical-combat or figurative reading."),
}
ES={
 "8376":("nutritivo","AJ","The ordinary adjective under the RAE head and the independently attested DiCCA-XV historical derivative."),
 "12387":("valioso","AJ","Use the ordinary adjective only, with historical nominal pivot valía separately documented."),
 "700":("auditorio","N","The ordinary noun under auditorio 1. RAE has a distinct adjective homograph, not aggregated into the nominal count."),
 "12395":("evaluar","V","The ordinary infinitive of the lexical verb, with its earlier donor route separately verified."),
 "12396":("evaluación","N","The ordinary event noun from evaluar; frequency covers the lexical entry, not one test context."),
 "12715":("vocalista","N","The ordinary noun for the singer; do not import the separate adjective vocal."),
 "8375":("nutriente","AJ","The ordinary lexical adjective in the tagged lane, not the specialized noun uses."),
 "10234":("sanitario","AJ","The ordinary adjective relating to health, with independently tagged nouns outside this scope."),
 "12386":("valor","N","The ordinary common noun; worth, intensity and bravery are related dictionary senses."),
 "703":("auditor","N","The ordinary agent noun, keeping its institutional and registration senses together."),
 "10233":("sanidad","N","The ordinary noun from sanitas, with its meanings left inside the lexical article."),
 "695":("audición","N","The action, faculty or auditory occurrence of hearing in one ordinary noun."),
 "704":("auditoría","N","The noun of audit and the institutional uses documented under that head."),
 "9576":("pugnaz","AJ","The ordinary adjective, including evaluative uses."),
 "12713":("vocal","AJ","Count the documented adjective only; noun uses are not allocated to it."),
 "12714":("vocalizar","V","The ordinary verb linked to the vowel/voice family."),
 "12391":("valorizar","V","The ordinary verb with variants of financial and figurative usage."),
}
EN={
 "134":("intraocular","ADJ","The ordinary adjective meaning within the eye."),
 "1784":("animator","SUBST","One ordinary agent noun, not a separate frequency count for the artist reading."),
 "4289":("inflexible","ADJ","One adjective including both literal and figurative uses."),
 "9564":("pugnacity","SUBST","One ordinary noun for readiness to fight or contend."),
 "10212":("sanitation","SUBST","The ordinary noun for making sanitary and removal of waste, including attributive noun use."),
 "10707":("similitude","SUBST","The ordinary noun including resemblance and formal technical senses."),
 "11708":("temporarily","ADV","The ordinary manner adverb, without importing adjacent adjectives."),
}
IT={
 "11825":("astensione","The single ordinary noun formed on the abstention branch, not one of its distinct usage settings."),
 "710":("audizione","One feminine noun; its audition, court and hearing senses are not individually counted."),
 "3385":("curiosità","One invariant feminine noun with related mental and object senses."),
 "4265":("finalità","One feminine noun for intended end or purpose and its philosophical extension."),
 "949":("mortalità","One invariant feminine noun for mortality and quantified expressions of mortality."),
 "8093":("negazione","The act and its conventional outputs share one feminine noun."),
 "12402":("validità","The single feminine noun includes physical and legal senses."),
}
DE={
 "4220":("Finale","Finale","noun","Ordinary end or final noun, opposed to the separately scoped adjective final."),
 "7924":("Nation","Nation","noun","The ordinary noun for a nation; other POS tokens are excluded from the covered bin."),
 "10543":("Konsequenz","Konsequenz","noun","The ordinary consequence noun, with extensions remaining in the same lexical article."),
 "1218":("Perfektion","Perfektion","noun","Current ordinary perfection noun with no separately allocated old legal sense."),
 "4417":("formal","formal","adj","The exact adjective about form, not the independently compounded adjective konform."),
 "10904":("sonor","sonor","adj","Ordinary resonant adjective, not the Latin noun that underlies it."),
 "11289":("Struktur","Struktur","noun","Ordinary structure noun; lexicalized uses are not separately estimated."),
 "11157":("Station","Station","noun","Current station noun with related site and institutional uses."),
 "10131":("Saline","Saline","noun","The ordinary salt works noun, not a proper name."),
 "10409":("Segment","Segment","noun","The ordinary segment noun with specialized geometrical senses retained together."),
 "12307":("Vakuum","Vakuum","noun","The exact vacuum noun, technical and figurative uses counted only at head level."),
 "4420":("konform","konform","adj","The ordinary conforming adjective, not the independent formal head."),
 "504":("schriftlich","schriftlich","adj","Common adjective for written forms, with no separate context-specific sense frequency."),
 "4290":("flexibel","flexibel","adj","Ordinary adjective; physical flexibility and figurative senses are counted only at lexical head."),
 "4219":("final","final","adj","The exact ordinary adjective, not the independently borrowed nominal final."),
 "6137":("lokal","lokal","adj","Exact adjective; separately capitalized Lokal denotes a different noun."),
 "2677":("zivil","zivil","adj","Ordinary civilian adjective, not the separately licensed lexical nouns."),
 "754":("mobil","mobil","adj","Ordinary movable/mobile adjective with meanings left inside the entry."),
 "6016":("liberal","liberal","adj","Ordinary adjective with political and more general meanings unseparated."),
 "1728":("alternativ","alternativ","adj","The exact adjective, not the related uppercase noun."),
 "1729":("Alternative","Alternative","noun","An option within the common German noun; separately tagged adjectival uses are not allowed in the noun bin."),
 "7925":("national","national","adj","The common adjective of a nation, not the different inter-prefixed international head."),
 "3210":("konkret","konkret","adj","The common literal/conceptual adjective, not the substantivized type."),
 "1217":("perfekt","perfekt","adj","The exact German adjective for perfection; the unrelated grammatical noun is a separate uppercase reading."),
 "12164":("attraktiv","attraktiv","adj","The exact adjective; no article frequency assigned to the homonymous grammatical noun Attraktion."),
 "10544":("konsequent","konsequent","adj","The ordinary adjective including logical consistency, not individual disciplinary meanings."),
 "9960":("korrekt","korrekt","adj","Ordinary adjective for correctness, with technical and figurative senses not separately apportioned."),
 "9253":("transportieren","transportieren","verb","The German lexical carrying verb, with ordinary variants included."),
 "11867":("intensiv","intensiv","adj","The exact strength/intensity adjective, not an attributive noun or separate sense count."),
 "1021":("Advent","Advent","noun","The exact ordinary calendrical noun; do not assign the total to an individual church usage."),
 "12687":("Advokat","Advokat","noun","The ordinary lawyer/advocate noun; its figurative meanings are not allotted distinct incidences."),
 "2732":("Akklamation","Akklamation","noun","The ordinary noun for acclamation, including its established institutional usage."),
 "3208":("Akkretion","Akkretion","noun","The exact tagged German noun for accretion, not a separate derivation for one subfield."),
 "4959":("Aggression","Aggression","noun","The ordinary noun from the Latin action nominalization."),
 "9715":("Akquisition","Akquisition","noun","The ordinary uptake or acquisition noun, retaining specialized senses."),
 "12246":("Attribut","Attribut","noun","The ordinary feature noun; the grammatical reading is a specialized use within the one head."),
 "11773":("Abstinenz","Abstinenz","noun","Ordinary noun for abstention; no personal or ambiguous non-noun readings."),
 "10838":("absolut","absolut_Adjektiv","adj","Standalone German adjective only, not the separately catalogued adverb."),
 "10839":("Absolution","Absolution","noun","Ordinary absolution noun, with its conventional ecclesiastical reading retained."),
 "1561":("Aktion","Aktion","noun","One current ordinary action noun. No separate semantic frequencies or historical spelling identity inferred."),
 "1562":("Akteur","Akteur","noun","The ordinary person noun. Performing in a play and participating in an event are not separate corpus senses."),
 "1566":("Reaktion","Reaktion","noun","Ordinary noun for a response, with chemical and historical extensions retained in the entry."),
 "1569":("Agent","Agent","noun","The one ordinary agent noun under Duden’s documented agens lineage; uses of other lexical heads are not imported."),
 "1570":("Agentur","Agentur","noun","The ordinary office/agency noun, from Agent with later suffix."),
 "1571":("Agenda","Agenda","noun","The ordinary lexical noun for an agenda, not every Latin gerundive."),
 "1576":("Transaktion","Transaktion","noun","The ordinary transaction noun; business and computing usage are not separate frequency estimates."),
 "7934":("natürlich","natuerlich","adj","The checked adjectival token stratum. Do not equate the tagged adjective bounds with the entire discourse-adverb frequency."),
 "10224":("Sanität","Sanitaet","noun","Common noun in its separately tagged spelling."),
 "11712":("temporär","temporaer","adj","The temporary adjective in the independently verified tagged bin."),
 "674":("Audienz","Audienz","noun","An exact common noun, not an unrelated personal or place name."),
 "3348":("kurios","kurios","adj","One ordinary adjective with related lexical senses."),
 "7926":("Natur","Natur","noun","The exact common noun, with no individual lexical sense assigned a separate corpus total."),
}
def dat(work,name):
    return list(map(json.loads,gzip.decompress((work/name).read_bytes()).splitlines()))

def run(work,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("different scope snapshot")
    x=gzip.decompress((work/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    core=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(x).hexdigest()!=core["reviewed_bindings_sha256"]:raise ValueError("documentary join altered")
    pro={r["scope"].split(":")[-1]:r for r in map(json.loads,x.splitlines())}
    cfg={p["id"]:p for p in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    shared={(r["language"],r["archive_id"]):r for r in dat(work,"corpus-pos-observations.jsonl.gz")}
    books={r["archive_id"]:r for r in dat(work,"lexique-book-pos-scope-observations.jsonl.gz")}
    de_path=work/"dlex-v2"
    de_raw=gzip.decompress((de_path/"dlex-tagged-lemma-pos-scopes.jsonl.gz").read_bytes())
    de_rec=json.loads((de_path/"dlex-tagged-lemma-pos-receipt.json").read_text())
    if sha256(de_raw).hexdigest()!=de_rec["sha256"]:raise ValueError("German tagged evidence drift")
    german={r["archive_id"]:r for r in map(json.loads,de_raw.splitlines())}
    corpes={r["archive_id"]:r for r in dat(work,"corpes-original-lemma-pos-scopes.jsonl.gz")}
    bncpath=work/"bnc-original-spacy-contributor-replay.jsonl.gz"
    bncraw=gzip.decompress(bncpath.read_bytes())
    bncreceipt=json.loads((work/"bnc-original-spacy-contributor-replay-receipt.json").read_text())
    if sha256(bncraw).hexdigest()!=bncreceipt["output_sha256"]:raise ValueError("changed BNC contributor ledger")
    bnc={x["word"]:x for x in map(json.loads,bncraw.splitlines())}
    itpath=work/"itwac-unique-lemma-scope-replay.jsonl.gz"
    itraw=gzip.decompress(itpath.read_bytes())
    itreceipt=json.loads((work/"itwac-unique-lemma-scope-replay-receipt.json").read_text())
    if sha256(itraw).hexdigest()!=itreceipt["output_sha256"]:raise ValueError("changed itWaC lexical ledger")
    ita={x["word"]:x for x in map(json.loads,itraw.splitlines())}
    spans=work/"stanza-es-byte-exact-lexical-floors.jsonl.gz"
    spansraw=gzip.decompress(spans.read_bytes())
    spansreceipt=json.loads((work/"stanza-es-byte-exact-lexical-floors-receipt.json").read_text())
    if sha256(spansraw).hexdigest()!=spansreceipt["output_sha256"]:raise ValueError("Spanish singular evidence drift")
    span={x["archive_id"]:x for x in map(json.loads,spansraw.splitlines())}
    valor=json.loads((work/"valor-original-subtitle-noun-floor-2018-receipt.json").read_text())
    if not valor["actual_comparative_frequency_change_allowed"] or not valor["within_xml_token_sequence_no_boundary"] or valor["matched_control_rows"]!=13:
        raise ValueError("original subtitle lexical floor must pass all controls without crossing a token boundary")
    src_rec=(work/valor["source_release_receipt"]).read_bytes()
    if sha256(src_rec).hexdigest()!=valor["source_release_receipt_sha256"]:raise ValueError("subtitle corpus receipt drift")
    out=[];methods=Counter()
    for l,rows in (("fr",FR),("es",ES),("de",DE),("en",EN),("it",IT)):
        for i,v in sorted(rows.items()):
            r=pro[i];w=v[0]
            if (r["word"],r["language"],r["authority"])!=(w,l,"exact_confirmed_archive_scope") or not r["documented_model"]:
                raise ValueError("new corpus frequency lookup without same exact lexical scope")
            scoped_lower={}
            if l in {"fr","es"}:
                p=v[1];q=shared[l,i]
                marked=q["raw_pos_locators"];exact={}
                if q["source_status"] in {"pos_rows_add_no_distinction_to_spelling_aggregate","narrower_pos_stratum_without_lexeme_identity"}:
                    if q["target_pos"]!=p or len(marked)!=1:
                        raise ValueError("cross-lexeme tagged allocation does not reconcile exactly")
                    numeric=float(q["approved_aggregate_ipm"]) if q["measured_stratum_ipm"] is None else float(q["measured_stratum_ipm"])
                    if abs(float(marked[0][-1])-numeric)>5.01e-7:raise ValueError("printed stratum IPM differs")
                    exact[q["approved_source_id"]]=(numeric,marked,True)
                if l=="fr":
                    b=books[i]
                    if b["lemma"]!=w or b["pos"]!=v[2]:raise ValueError("different exact book scope")
                    if b["status"] in {"reconciled_book_lemma_pos_aggregate","narrower_book_pos_stratum"}:
                        exact[b["book_source"]]=(float(b["pos_candidate_ipm"]),[x for x in b["original_rows"] if x[1]==v[2]],True)
                    primary="https://www.cnrtl.fr/definition/"+quote(w) 
                    if i=="4123":primary="https://www.dictionnaire-academie.fr/article/A9F0531"
                    if i=="3990":primary="https://www.dictionnaire-academie.fr/article/A9C2816"
                    if i=="929":primary="https://www.dictionnaire-academie.fr/article/A9I0275"
                    if i=="923":primary="https://www.dictionnaire-academie.fr/article/A9I0276"
                    if i=="3157":primary="https://www.cnrtl.fr/definition/cr%C3%A9dible"
                else:
                    primary="https://dle.rae.es/"+quote(w)
                    if i in span:
                        z=span[i]
                        if z["word"]!=w or z["proof_status"]!="positive_exact_lowercase_lexical_lower_proven" or any(t["isolated_predicted_POS"]!={"N":"NOUN","V":"VERB","AJ":"ADJ"}.get(p) for t in z["confirmed_lowercase_singular_loci"]):
                            raise ValueError("Spanish exact lowercase evidence crosses lexical scope")
                        low,high=z["actual_lexical_source_IPM"]
                        scoped_lower[z["source"]]=(low,high,z["confirmed_lowercase_singular_loci"])
                    if i==valor["archive_id"]:
                        if (w,p,r["lexeme"],r["sense"])!=(valor["word"],"N",valor["lexeme"],valor["sense"]):
                            raise ValueError("adjacent subtitle count is not evidence for a different noun or sense")
                        low=valor["actual_lexical_source_IPM"][0]
                        high=valor["approved_exact_spelling_source_hi"]
                        scoped_lower[valor["source"]]=(low,high,[{
                            "receipt":valor["source_release_receipt"],"sha256":valor["source_release_receipt_sha256"],
                            "literal_strictly_adjacent_count":valor["demonstrated_possible_noun_contexts"],
                            "original_denominator":valor["historical_denominator"]}])
                    cp=corpes[i]
                    if (cp["word"],cp["lexeme_id"],cp["sense_id"])!=(w,r["lexeme"],r["sense"]):
                        raise ValueError("CORPES tag belongs to a different lexical entry")
                    if cp["source_status"]=="reconciled_labeled_lemma_POS":
                        expected={"AJ":"A","N":"N","V":"V","ADV":"R"}[p]
                        if cp["grammatical_code"]!=expected:raise ValueError("CORPES adjective/noun crossed")
                        exact[cp["approved_source_id"]]=(float(cp["positive_lemma_POS_ipm"]),cp["exact_POS_loci"],True)
            elif l=="en":
                q=bnc[w]
                if q["status"]!="all_forms_reconcile_to_tagged_and_frozen" or q["pos"]!=v[1]:
                    raise ValueError("BNC original POS or contributors unresolved for "+w)
                here=bncreceipt["approved_source"]
                exact={here:(float(q["printed_IPM"]),q["original_raw_contributors"],True)}
                primary="https://www.merriam-webster.com/dictionary/"+quote(w)
            elif l=="it":
                q=ita[w]
                if q["status"]!="unique_noun_lexical_scope_reconciled" or not q["positive_IPM"]:
                    raise ValueError("itWaC lemma does not bind uniquely: "+w)
                exact={q["frozen_frequency_source"]:(float(q["positive_IPM"]),q["raw_unigram_loci"],True)}
                primary=q["dictionary"]
            else:
                q=german[i]
                if (q["word"],q["lexeme_id"],q["sense_id"])!=(w,r["lexeme"],r["sense"]):
                    raise ValueError("German case and POS frequency belongs to another archive scope")
                if q["requested_pos"]!=v[2] or q["condition"] not in {"verified_exact_case_lemma_all_counts_in_requested_pos","verified_exact_case_with_narrower_requested_pos"}:
                    raise ValueError("dlex historical exact POS scope differs")
                exact={SID:(float(q["raw_selected_pos_ipm"]),q["source_locators"],q["condition"]=="verified_exact_case_lemma_all_counts_in_requested_pos")}
                primary="https://www.duden.de/rechtschreibung/"+v[1]
            with sql(base) as db:
                a=db.execute("SELECT payload FROM spelling_frequency WHERE mode='exact' AND language=? AND word=?",(l,w)).fetchone()
            if not a:raise ValueError("published spelling quantity missing")
            obs=[]
            for y in json.loads(a[0])["observations"]:
                source=y["source"];alternate=any(z["match"]!="exact" for z in y["hits"])
                lo=0;hi=y["upper_IPM"] if not alternate else None
                if source in exact:
                    lo,loc,complete=exact[source]
                    paid=[z for z in y["hits"] if z["spelling"].casefold()==w.casefold()]
                    if not paid or max(z["ipm"] for z in paid)+1.01e-6<lo:
                        raise ValueError(f"{source} raw positive cannot be mapped into approved spelling scope {w}")
                    hi=lo if complete and (not alternate or l=="de") else hi
                    if hi is not None and hi<lo:raise ValueError("calibrated interval excludes its relative evidence itself")
                    methods[source]+=1
                if source in scoped_lower:
                    low,high,loc=scoped_lower[source]
                    paid=[z for z in y["hits"] if z["match"]=="exact" and z["spelling"]==w]
                    if not paid or abs(sum(x["ipm"] for x in paid)-high)>1e-8 or not 0<low<=high:
                        raise ValueError("lower-bound evidence disagrees with approved spelling ceiling")
                    lo=low
                    if not alternate:hi=high
                obs.append(dict(source=source,ipm=[lo,hi]))
            score,IPM=recalc(obs,cfg)
            if score[0]<=0:raise ValueError("no verified positive corpus evidence")
            out.append(dict(scope=r["scope"],family=r["family"],language=l,word=w,lexeme=r["lexeme"],sense=r["sense"],
               first_component=r["documented_first_component"],model=r["documented_model"],
               dictionary=primary,lexical_scope_reason=v[-1],scope_score_is_not_sense_frequency=True,
               F=score,weighted_ipm=IPM,ipm_by_source=obs,positive_source_rebased={s:v[0] for s,v in exact.items()},
               exact_typed_lexical_loci={s:v[1] for s,v in exact.items()},
               partial_lexical_floor_source_loci={s:v[2] for s,v in scoped_lower.items()},
               representative=None))
    r=dict(exact_corpus_lexical_profiles=len(out),individual_source_attestations=dict(methods),
      corpus_scope_by_language=dict(Counter(x["language"] for x in out)),
      output_sha256=dump(work/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz",out),
      partially_reconciled_singular_source_floors=len(span),
      original_subtitle_exact_adjacent_noun_floors=1,
      includes_single_sense_ipm=False,approved_aggregate_frequencies_changed=False,production_changed=False)
    (work/"reviewed-typed-exact-lexeme-frequency-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo)
