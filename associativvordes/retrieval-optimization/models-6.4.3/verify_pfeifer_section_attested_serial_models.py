"""Fuse exact independent Pfeifer paragraphs with classical parent anchors, without shape autoassignment."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import LS_URL,latin

# Historical analysis is supplied only after review of the exact paragraph.
# Use the attested first model, which can be earlier than the immediate donor.
CASES={
"4220":("fin","Finale","-alis","latin-pivot:finalis","finalis","The competing routes through Italian finale or direct late Latin share the already documented finalis lineage; no choice between those local routes is needed."),
"7924":("nasc","Nation","-tio","latin-pivot:natio","natio","The independently lexicalized Latin birth/group noun from nascor is the first nominal formation; national continues it."),
"10543":("sequ","Konsequenz","con-","prefix:continuous_following:con","consequentia","Latin consequentia is based on the participle of consequi. The independent prefix is earlier than the nominalization."),
"1218":("fac","Perfektion","per-","prefix:completion:per","perfectio","Latin perfectio and the already proved perfectus adjective preserve perficere; French reinforcement cannot split the historical branch."),
"4417":("form","formal","-alis","latin-pivot:formalis","formalis","The current adjective follows Latin formalis from forma, not the independent con- model with superficially similar output."),
"10904":("son","sonor","-or","latin-pivot:sonor","sonor","French sonore continues the Latin adjective sonorus, already based on the earlier lexical noun sonor."),
"11289":("struct","Struktur","-ura","latin-pivot:structura","structura","The structural noun continues Latin structura from struere, not a subsequent French-looking ending or the separate con- line."),
"11157":("st","Station","-tio","latin-pivot:statio","statio","The action/place noun continues the Latin statio derivation from stare without an earlier independent prefix."),
"10131":("sal","Saline","-in-","latin-pivot:salinae","salinae","The German salt works noun came from the established Latin plural salinae; salinus is comparative, not a newly asserted immediate German donor."),
"10409":("sec","Segment","-men","latin-pivot:segmen","segmen","Pfeifer explicitly identifies segmentum as a development of the lexical first derivative segmen; the final -tum layer is not the initial model."),
"12307":("vac","Vakuum","-uus","latin-pivot:vacuus","vacuus","The technical lexical noun is a substantivization of neuter vacuus, from vacare. The lexical adjective is an earlier substantive stage."),
"4420":("form","konform","con-","prefix:agreement:con","conformis","The first Latin form pairs the independent agreement prefix with forma, rather than the separate formalis suffix.")
}
CASES.update({
    '11865': ('tend', 'extensiv', 'ex-', 'prefix:outward:ex', 'extensivus', 'Latin extensivus runs via the participle extensum of ex-tendere, not the terminal adjectival form.'),
    '12683': ('voc', 'vokal', '-alis', 'latin-pivot:uocalis', 'uocalis', 'Latin vocalis was a separate relational adjective on vox; later French or German routes retain that derivation.'),
    '12431': ('ver', 'veritabel', '-itas', 'latin-pivot:ueritas', 'ueritas', 'French véritable retains the independently lexical Latin veritas behind vérité; the later ability suffix is not first.'),
    '7641': ('mod', 'modulieren', '-ulus', 'latin-pivot:modulus', 'modulus', 'Latin modulus from modus already supplies the lexical diminutive later continued by modulari.'),
    '1794': ('anim', 'Animation', '-tio', 'latin-pivot:animatio', 'animatio', 'Latin animatio is the first distinct action noun on animo, not the agent animator.'),
    '9258': ('port', 'Deportation', 'de-', 'prefix:away:de', 'deportatio', 'The Latin noun deportatio is from de-portare; the independent directional prefix predates -tio.'),
    '9164': ('pon', 'Disposition', 'dis-', 'prefix:apart:dis', 'dispositio', 'The source traces dispositio to dis-ponere, not an undifferentiated group of nouns in -position.'),
    '12248': ('tribu', 'Distribution', 'dis-', 'prefix:separation:dis', 'distributio', 'The Latin noun distributio came from dis-tribuere; the prefix predates -tio.'),
    '12310': ('vac', 'Evakuation', 'ex-', 'prefix:out:ex', 'euacuatio', 'Latin evacuatio carries the independent e-/ex- out model of evacuare.'),
    '11864': ('tend', 'Extension', 'ex-', 'prefix:outward:ex', 'extensio', 'The modern hair-extension scope continues the same extended noun, from Latin extensio on ex-tendere.'),
    '6725': ('lumin', 'Illumination', 'in-', 'prefix:direction:in', 'illuminatio', 'Latin illuminatio continues illuminare with the assimilated directional in-, earlier than the nominalizer.'),
    '9155': ('pon', 'Komposition', 'con-', 'prefix:together:con', 'compositio', 'Latin compositio continues com-ponere. The cumulative con- is independent and earlier than -tio.'),
    '11291': ('struct', 'Konstruktion', 'con-', 'prefix:together:con', 'constructio', 'Underlying Latin constructio continues con-struere; the simple structura route is independent.'),
    '12249': ('tribu', 'Kontribution', 'con-', 'prefix:together:con', 'contributio', 'Latin contributio continues con-tribuere before the action suffix.'),
    '1025': ('ven', 'Konvention', 'con-', 'prefix:together:con', 'conuentio', 'The agreement sense continues the meeting/joining con- in convenire via the Latin noun conventio.'),
    '7638': ('mod', 'Modulation', '-ulus', 'latin-pivot:modulus', 'modulatio', 'Lewis and Short trace modulatio through modulor to the already lexical root derivative modulus.'),
    '9158': ('pon', 'Opposition', 'ob-', 'prefix:against:ob', 'oppositio', 'Latin oppositio continues ob-ponere; the obp- is an earlier attested variant of the independent prefix.'),
    '282': ('ped', 'Pedal', '-alis', 'latin-pivot:pedalis', 'pedalis', 'The specialized noun ultimately substantivizes the already lexical Latin foot adjective pedalis; that formation precedes the technical sense.'),
    '9152': ('pon', 'Position', '-tio', 'latin-pivot:positio', 'positio', 'Latin positio is the unprefixed action/place noun on pono, distinct from compositio and oppositio.'),
    '4960': ('grad', 'Regression', 're-', 'prefix:back:re', 'regressio', 'Latin regressio continues re-gredi; the independently lexical backward prefix precedes nominalization.'),
    '9959': ('reg', 'Rektor', '-tor', 'latin-pivot:rector', 'rector', 'The learned school title continues Latin rector, the original agent noun from rego.'),
    '11159': ('st', 'Substanz', 'sub-', 'prefix:under:sub', 'substantia', 'Latin substantia continues sub-stare. The later -ntia does not replace the first root prefix.'),
    '3417': ('da', 'Tradition', 'trans-', 'prefix:across:trans', 'traditio', 'Latin traditio continues trado and its attested transdo variant; the method does not split it on the later noun ending.'),
    '4423': ('form', 'Transformation', 'trans-', 'prefix:across:trans', 'transformatio', 'Latin transformatio continues trans-formare, with the independent earlier prefix crossing or changing the form.'),
})

def run(w,base):
    if digest(base)!=BASE_LOCK:raise ValueError("base archive changed")
    receipt=json.loads((w/"pfeifer-expanded-exact-editorial-paragraph-leads-receipt.json").read_text())
    r=gzip.decompress((w/"pfeifer-expanded-exact-editorial-paragraph-leads.jsonl.gz").read_bytes())
    if sha256(r).hexdigest()!=receipt["output_sha256"]:raise ValueError("exact original descriptor drift")
    leads={x["word"]:x for x in map(json.loads,r.splitlines())}
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(a).hexdigest()!=p["scope_sha256"]:raise ValueError("archive semantic scope drift")
    scopes={x["scope"].split(":")[-1]:x for x in map(json.loads,a.splitlines())}
    out=[]
    with sql(base) as d:
        for k,(fam,word,first,key,latin_anchor,why) in sorted(CASES.items()):
            q=scopes[k]; e=leads[word]; model=f"stage643:model:{fam}:de:{key}"
            route=[x for x in e["historical_cues"] if x["kind"]=="latin_prior_lexical_term" and latin(x["spelling"])==latin(latin_anchor)
                   and "classical_prior_locus" in x and not x["comparative_only"] and not x["ambiguous_wording"]]
            if not route or [q["scope"],q["family"]] not in e["scope_ids"] or q["documented_model"] not in (None,model):
                raise ValueError(("no exact selected classical route",word))
            if (q["family"],q["language"],q["word"],q["authority"])!=(f"et11:family:{fam}","de",word,"exact_confirmed_archive_scope") or d.execute(
                "SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{fam}",)).fetchone()!=("root",):
                raise ValueError("non-admitted or cross-family source projection")
            out.append(dict(archive_id=q["scope"],family=q["family"],language="de",word=word,lexeme=q["lexeme"],sense=q["sense"],
              first_component=first,stable_model=model,reference=[e["url"],LS_URL],decision_reason=why,
              classical_source_anchor=route[0]["classical_prior_locus"],publisher_paragraph_digest=e["paragraph_digest"],
              normative_membership_changed=False,sense_frequency_assigned=False,model_pool_closed=False,production_changed=False))
    result=dict(exact_scopes=len(out),distinct_models=len({x["stable_model"] for x in out}),new_normative_memberships=0,
        output_sha256=dump(w/"pfeifer-section-attested-serial-models.jsonl.gz",out),production_changed=False)
    (w/"pfeifer-section-attested-serial-models-receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base)
