"""Review exact modern native prose slots without changing archival authority."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

# A selector names title, source POS and reviewed slots, not all uses of a word.
ALLOW=[
("Hauptaktion","noun",(0,),"Aktion","The gloss names an Aktion qualified by Haupt-."),
("reaktionsschnell","adj",(0,),"Reaktion","The defined ability is rapid reaction to a stimulus."),
("actuador","noun",(0,),"actuar","Technical actuator is an agent causing action; actua- remains the stated verbal base."),
("concesionario","adj",(0,),"concesión","The actor in the exact adjectival reading receives a concession; conces- remains."),
("excesivamente","adv",(0,),"excesivo","Adverb regular from feminine excesiva; the gloss expressly preserves excessive action."),
("procesal","adj",(0,),"proceso","Judicial process is the compound's exact component; proces- remains intact."),
("inciertamente","adv",(0,),"incierto","Exact manner reading names lack of certainty with the feminine variant before -mente."),
("Zivilbulle","noun",(0,),"zivil","Civilian clothes identify non-uniformed status in the definition, matching the civilian base."),
("civilizatorio","adj",(0,),"civilizar","The first definition explicitly names civilizar and the preserved civiliz- component."),
("conocedor","adj",(0,1),"conocer","The two explicit knowledge readings identify the action of knowing, with conoc- maintained."),
("conocido","adj",(0,),"conocer","The exact reading explicitly identifies an entity that is known, from conocer."),
("Körperparade","noun",(0,),"Körper","The cited defensive manoeuvre is performed by moving the body away, retaining the entire noun."),
("corpachón","noun",(0,),"cuerpo","The augmentative is explicitly of the body sense; corp- and cuerp- are already distinct regular carriers."),
("corpocracia","noun",(0,),"corporación","The explicit governing actors are corporations, with documented corp- compound truncation."),
("corporatocracia","noun",(0,),"corporación","The explicit ruling actors are corporations, not the biological body; corporat- preserves corpor-."),
("cuerpear","verb",(0,),"cuerpo","The exact definition explicitly involves moving one's body; cuerp- retained."),
("crecida","noun",(0,),"crecer","The water level grows; the article explicitly cites crecer and retains crec-."),
("curaduría","noun",(0,1,2),"curador","All three specifically refer to the curator's office, work or learned practice; the archival curator noun is retained."),
("curatorial","adj",(0,),"curador","The gloss ties the term to curatorship rather than healing. The archive curator branch supplies curat-/curad- evidence."),
("Konkurrenzliga","noun",(0,),"Konkurrenz","The definition expressly identifies competition with another league, preserving Konkurrenz."),
("correntoso","adj",(0,),"corriente","The described high-flow property applies to a liquid; corrent- preserves the corr- branch."),
("predecible","adj",(0,),"predecir","The gloss identifies that which can be predicted; predec- is the verbal carrier."),
("durmiente","adj",(0,),"dormir","Only the sleeping adjective means que duerme; the alternating dorm-/durm- branch is retained."),
("facilismo","noun",(0,),"fácil","A practice choosing the easy path, with facil- plus the suffix and expected stress shift."),
("facilista","adj",(0,),"fácil","The person aims to achieve things easily; facil- preserved before the suffix."),
("factorear","verb",(0,),"factor","Exact definition explicitly uses factor as a contributing cause; the separate algebraic variant is not included."),
("satisfactor","adj",(0,),"satisfacer","Exact agent adjective names satisfaction, retaining the documented fac-/fact- alternation."),
("finable","adj",(0,),"fin","The exact gloss says the entity has an end; fin- remains."),
("refinería","noun",(0,),"refinar","The enterprise is explicitly defined by refining; refin- is the archived lexical branch."),
("flujostato","noun",(0,),"flujo","The device measures fluid flow; flujo is named as its unchanged base."),
("formulario","noun",(1,),"fórmula","The compendium reading explicitly defines it by formulas. No transfer to the separate form-template reading."),
("fondeo","noun",(0,),"fondo","The anchoring reading is built via fondear lowering to the bottom; fond- is the present carrier; unrelated inspection and diving readings are not asserted."),
("Progressivität","noun",(0,1),"progressiv","The exact readings describe forward advance or a quantitatively progressing increase; progressiv- is documented."),
("gradualista","adj",(0,),"gradual","The gloss connects gradualism to the ordinary gradual progression, with gradual- retained."),
("heterogeneizar","verb",(0,1),"heterogéneo","Both exact causative readings produce heterogeneity of the stated elements, with heterogene- retained."),
("interpretador","adj",(1,),"interpretar","DLE 1b identifies the exact archaic translator adjective and the independent Latin interpretator route; interpret- is preserved."),
("objetivizar","verb",(0,),"objetivo","Making an entity objective names the archived adjective rather than the goal noun; objetiv- is retained."),
("libertinaje","noun",(0,1,2),"libertino","The exact general and religious/moral subreadings describe libertine conduct; libertin- is cited and preserved."),
("manecilla","noun",(0,1),"mano","The documented diminutive hand is visible in the pointer and pointing-hand sign; no transfer to the clasp or botanical slot."),
("manerismo","noun",(0,),"manera","A marked manner of conduct explicitly uses the archived manner/way base, keeping maner-."),
("memorias","noun",(0,1),"memoria","Written recollections or their personal notes are specifically records of remembered experiences, retaining memoria-."),
("mercadista","adj",(0,),"mercado","The exact definition explicitly picks out support for the market; mercad- remains."),
("mercaderista","noun",(0,),"mercader","The vendor is the sense of an individual trading goods; entire mercader is retained."),
("mercancear","verb",(0,),"mercancía","The exact definition explicitly names buying and selling merchandise; mercanc- survives."),
("morición","noun",(0,),"morir","The act/result of dying is the same dying base with mor- retained."),
("muriente","adj",(0,1),"morir","Both definitions explicitly identify dying, retaining the documented mor-/mur- alternation."),
("Automobilwerkstätte","noun",(0,),"Automobil","The exact article identifies a repair workshop for automobiles; Automobil is unchanged."),
("emocionable","adj",(0,),"emoción","The exact feeling response contains the same feeling/emotion base with regular stress shift."),
("emocional","adj",(0,1,2),"emoción","All three readings explicitly use emotion as feeling or disposition to feel; emocion- remains."),
("emocionar","verb",(0,),"emoción","The gloss explicitly names bringing an emotion about; emocion- survives."),
("nacionalizar","verb",(0,1),"nacional","The first state acquisition and the second acquisition of national status both make the object national in named senses, retaining nacional-."),
("Ordenskirche","noun",(0,),"Orden","The gloss names a church of an order, specifically a religious/knightly institution, not a command."),
("apasionadísimo","adj",(0,),"apasionado","Regular adjectival superlative, expressly retaining the quality of being passionate."),
("pedalera","noun",(0,),"pedal","The exact device is defined by genuine foot-operated pedals; pedal- retained."),
("compensador","adj",(0,),"compensar","The definition expressly states that it compensates; compens- remains."),
("independentismo","noun",(0,),"independencia","The political ideology specifically pursues political independence; independen- survives."),
("pensatorio","noun",(0,),"pensar","The exact reading identifies a space for thinking or training thinkers; pens- remains."),
("suspensor","noun",(0,),"suspender","A garment suspender holds trousers suspended; the documented suspens- carrier is retained."),
("Direktorenvilla","noun",(0,),"Direktor","The gloss assigns the villa to an institutional director; no other Direktor reading inferred."),
("Direktvergabe","noun",(0,),"direkt","No intermediary competition is held: the allocation is direct, retaining direkt-."),
("ereccionar","verb",(0,),"erección","The exact gloss identifies producing a physical erection, retaining ereccion-."),
("rupturismo","noun",(0,),"ruptura","The gloss names a rupture with the status quo explicitly; ruptur- remains."),
("rupturista","adj",(0,),"ruptura","The gloss expressly states advocating rupture; ruptur- remains."),
("ensaladería","noun",(0,),"ensalada","The exact gloss explicitly names the shop's salads; ensalad- is the documented retained carrier."),
("Einschreiben","noun",(0,),"schreiben","The source specifies schreiben as the written form underlying a registered written dispatch; only the lexical postal noun is included."),
("insektenfressend","adj",(0,),"Insekt","The exact diet explicitly includes insects; Insekt remains intact at the compound boundary."),
("sintiente","adj",(0,),"sentir","The feeling adjective names sentir explicitly and preserves the sent-/sint- family carrier."),
("perseguidor","adj",(0,),"perseguir","The gloss expressly identifies pursuing; the exact archived chasing sense only."),
("señalética","noun",(0,1),"señal","Both the system-building practice and the collective signs visibly keep the sign component."),
("resonante","adj",(0,1),"resonar","The exact sound and physical resonance readings refer to the vibrating/resonating base, reson-."),
("sonidista","noun",(0,),"sonido","The exact professional works on the sound tracks/audio; sonid- remains."),
("espectacularizar","verb",(0,),"espectáculo","The gloss directly identifies making into a spectacle; espectacul- remains."),
("espectar","verb",(0,),"espectador","The defined activity is to be a spectator; espect- survives the documented back-formation."),
("espectroscopio","noun",(0,),"espectro","The instrument observes spectra explicitly; espectro- is retained."),
("intangibilidad","noun",(0,),"intangible","The archival property intangible is unchanged in the morphologically documented quality noun."),
("tactar","verb",(0,),"tacto","The exact touch/palpation reading uses tacto as literal touch, with tact- unaltered."),
("intentona","noun",(0,),"intento","The exact gloss identifies a daring attempt, preserving intent-."),
("pretensor","adj",(0,),"pretender","The exact gloss states that the entity intends or aspires; pretens- is the documented current carrier."),
("contractualismo","noun",(0,),"contractual","The philosophical term explicitly proceeds from contract as the foundation, retaining contractual-."),
("evacuado","adj",(0,),"evacuar","The exact person reading is the subject of evacuation; evacu- remains and differs from an empty-container reading."),
("verdaderísimo","adj",(0,),"verdadero","Regular adjective intensification: the exact gloss expressly says truly true."),
("invertible","adj",(0,1,2),"invertir","General inversion plus mathematical inverse for function and matrix retain invert-; only the three cited readings."),
("involucionar","verb",(0,),"involución","Undergoing the state of involution is explicitly stated, with involucion- preserved."),
]
INDEPENDENT={
 ("locomotor","adj",0):("loc","https://dle.rae.es/locomotor","DLE 1 and etymology identify loco- from Latin locus, and motor as a second component. The full loc- boundary survives."),
 ("pedicoj","noun",0):("ped","https://dle.rae.es/pedicoj","DLE etymology explicitly gives Latin pes/pedis plus cojo. The sole noun reading is a one-foot hop; ped- is unchanged."),
 ("entreverar","verb",0):("inter","https://dle.rae.es/entreverar","DLE gives Latin inter plus variare. Spanish productive entre- is preserved with its explicit current placement-among interpretation."),
 ("herropea","noun",0):("ferr","https://dle.rae.es/herropea","DLE 1 and etymology explicitly give ferrum plus pes. The living Spanish iron carrier is herr- as in hierro/herr- derivatives, not the next component."),
 ("herropea","noun",1):("ferr","https://dle.rae.es/herropea","DLE 2 assigns the historical restraint reading to the same ferrum plus pes article and preserves herr-; no transfer to a different spelling."),
}
SUPPLEMENT={
 "fondeo":["https://dle.rae.es/fondeo","https://dle.rae.es/fondear"],
 "interpretador":["https://dle.rae.es/interpretador"],
 "espectar":["https://dle.rae.es/espectar"],
}
SPECIFIC={
("Alma","name",0):"This exact source is a personal name, not the independent general noun alma; do not transfer from anima without onomastic eligibility.",
("agendista","adj",0):"Agenda 2030 programme is not the archived personal diary sense; document that modern branch before any transfer.",
("accesional","adj",0):"Medical ataques/accesos are not the archived access/entry sense; recover that branch independently.",
("curerío","noun",0):"The definition uses cura ‘priest’; the archived noun means remedy. Do not transfer the anchor across these readings.",
("movilero","noun",0):"The modern carrier is the press vehicle noun, not the archived generic movable adjective.",
("estatalizar","verb",0):"The carrier is Estado ‘state apparatus’, not the archived estado ‘condition’. A distinct path is needed.",
("direccional","adj",0):"The definition cites spatial direction; the archived article locator means postal address only.",
("graciosísimo","adj",0):"A regular absolute superlative must be separated from the base adjective's exact reading; no new standalone registry scope was demonstrated.",
("ridiculísimo","adj",0):"The exact superlative requires the adjective, while the matched archive anchor has noun POS.",
("valisosísimo","adj",0):"The regular valioso superlative cannot transfer to an unverified extra syllable or editorial spelling.",
("volumetría","noun",0):"The exact analytical branch measures physical volume; the archived same spelling names a bound book.",
("volumetría","noun",1):"The titration method uses liquid volumes; the archived same spelling names a bound book.",
("Höllentempo","noun",0):"Defines very high speed, not the archived musical beat frequency reading.",
("Temposchwelle","noun",0):"Road traffic speed, not the archived musical beat frequency reading.",
("Temposünder","noun",0):"A speed-limit offender bears the road-speed reading, not musical tempo.",
("Tempoverschärfung","noun",0):"Increase in speed, not automatically the archived musical tempo.",
}

def run(work):
    raw=gzip.decompress((work/"remaining-native-exact-240.jsonl.gz").read_bytes())
    old=json.loads((work/"remaining-native-exact-receipt.json").read_text())
    if sha256(raw).hexdigest()!=old["uncompressed_sha256"]:raise ValueError("input scope changed")
    rows=list(map(json.loads,raw.splitlines()))
    rules={(w,p,i):(head,reason) for w,p,ss,head,reason in ALLOW for i in ss}
    supported=set();out=[]
    for r in rows:
        s=r["source"]; w=r["word"];k=w,s["pos"],s["slot"]
        sources=SUPPLEMENT.get(w,[])
        if k in INDEPENDENT:
            f,url,reason=INDEPENDENT[k]
            if r["family"]!="et11:family:"+f or not r["evidence"]:raise ValueError("independent reading lost exact scope")
            state="confirmed_documentary_current_correspondence"
            sources=[url]
        elif k in rules:
            if k in supported:raise ValueError(f"ambiguous positive selector {k}")
            h,reason=rules[k]
            matching=[e for e in r["evidence"] if (e["source_route"].get("anchor") or e["source_route"]["key"])[1]==h and e["earlier_exact_anchors"]]
            if not matching or r["class"]!="exact_article_and_archive_anchor_pending_boundary":raise ValueError(f"{k}: lost documentary anchor")
            supported.add(k)
            state="confirmed_documentary_current_correspondence"
        else:
            state="insufficient_evidence"
            reason=SPECIFIC.get(k)
            if not reason:
                reason=("Exact article available, but named base does not yet identify a prior certified lexeme and reading in this family."
                    if r["class"]=="route_needs_exact_earlier_anchor" else
                    "The directed article link exists; the identity of the derived reading or preservation of the same national carrier is not independently established by this witness.")
        out.append({**r,"disposition":state,"reason":reason,"supplementary_sources":sources,"stable_registry_id_assigned":False})
    if set(rules)!=supported:raise ValueError("unused exact positive selectors: "+str(set(rules)-supported))
    counts=Counter((r["language"],r["disposition"]) for r in out)
    new={"records":len(out),"by_language":[[l,s,n] for (l,s),n in sorted(counts.items())],
      "counts":dict(Counter(r["disposition"] for r in out)),
      "output_uncompressed_sha256":dump(work/"remaining-native-batch-decisions-240.jsonl.gz",out),
      "published_memberships_changed":0}
    (work/"remaining-native-batch-decisions-receipt.json").write_text(json.dumps(new,indent=2,sort_keys=True)+"\n")
    print(new)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
