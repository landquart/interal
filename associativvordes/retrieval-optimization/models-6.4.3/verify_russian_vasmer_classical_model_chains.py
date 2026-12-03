"""Reconcile exact admitted Russian readings and classical early components."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile
import csv,gzip,io,json
from lxml import html
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL,latin
from audit_russian_vasmer_native_model_routes import PIN,norm

# The later Western intermediary need not be unique if the exact Russian
# meaning and inherited first component agree across its documented routes.
RULES={
 "2534":("ced","процесс","pro-","prefix:forward:pro",11022,"prōcēssus","n38435","The current process noun continues German Prozess from the Latin action noun processus, after procedere."),
 "4483":("form","информация","in-","prefix:direction:in",4677,"informātiō","n23273","Informatio presupposes Latin informare, with an independent formative in- prior to the nominalization."),
 "5658":("jac","проект","pro-","prefix:forward:pro",10921,"prōiect","n38690","Both Latin possibilities explicitly retained by Vasmer come from the earlier proicere formation."),
 "7687":("mod","модель","-ulus","latin-pivot:modulus",8231,"modulus","n29399","The German, Polish and French intermediate routes converge on Latin modulus, independently described as diminutive of modus."),
 "1390":("fac","факт","factum_nominalization","latin-pivot:factum-nominalization",15216,"factum","n17533","The lexical fact noun continues Latin factum, not the unrelated grammatical inflection of a Russian verb."),
 "8005":("nasc","национальный","-tio","latin-pivot:natio",8747,"nātiōnālis","n30462","Vasmer's two later borrowing routes both descend from the adjective on the earlier lexical noun natio."),
 "1660":("ag","агент","agens:lexicalized_agent","latin-pivot:agens",65,"agens","n1533","The two historically accented forms connect via Western donors to Latin agens from ago; this is not the earlier separate agent noun actor."),
 "12751":("voc","адвокат","ad-","prefix:direction:ad",81,"advocātus","n1105","The lexical lawyer noun comes via German from Latin advocatus, the substantivized form of earlier advocare."),
 "11354":("struct","конструкция","con-","prefix:together:con",6059,"constrūctiō","n10654","The object/arrangement noun shares the older constructive prefix of construere; subsequent Latin action noun ending is not an earlier root model."),
 "8004":("nasc","нация","-tio","latin-pivot:natio",8748,"nātiō","n30462","The ordinary nation noun comes via Polish from the separate first substantive Latin derivation natio.")
}
RULES.update({
    '1651': ('ag', 'акция', '-tio', 'latin-pivot:actio', 146, 'actio', 'n613', 'Western borrowing alternatives converge on the same action noun actio from agere.'),
    '1077': ('ven', 'инвентарь', 'in-', 'prefix:direction:in', 4620, 'inventārium', 'n24717', 'The separate in- plus venire formation predates inventory and invention nominal forms.'),
    '1084': ('ven', 'инвенция', 'in-', 'prefix:direction:in', 4621, 'inventiō', 'n24717', 'The named Latin noun continues the in- branch of venire rather than the later ending.'),
    '9758': ('quis', 'инквизитор', 'in-', 'prefix:direction:in', 4648, 'inquīsītor', 'n23697', 'Latin inquisitor is later than the verbal prefixed root of inquirere.'),
    '9756': ('quis', 'инквизиция', 'in-', 'prefix:direction:in', 4649, 'inquīsītiō', 'n23697', 'The inquisitio action noun uses the earlier independent in- from inquirere.'),
    '11046': ('spec', 'инспектор', 'in-', 'prefix:direction:in', 4659, 'inspector', 'n23931', 'The inspector agent noun presupposes the separate inspect verb from in- plus the root of specere.'),
    '11218': ('st', 'инстанция', 'in-', 'prefix:direction:in', 4660, 'instantia', 'n23989', 'Latin instantia is from instans on the prefixed verb in-stare.'),
    '11356': ('struct', 'инструкция', 'in-', 'prefix:direction:in', 4663, 'instrūctiō', 'n24009', 'Latin instructio follows in-struere, distinct from the con- model of конструкция.'),
    '9223': ('pon', 'композиция', 'con-', 'prefix:together:con', 6003, 'compositiō', 'n9647', 'Latin compositio continues com-ponere with the independent aggregation prefix.'),
    '1080': ('ven', 'конвенция', 'con-', 'prefix:together:con', 6018, 'conventiō', 'n10977', 'The agreement noun belongs to con-venire, regardless of the Polish borrowing route.'),
    '5013': ('grad', 'конгресс', 'con-', 'prefix:together:con', 6023, 'congressus', 'n10284', 'The assembly noun continues the separate con-gredi model, not the root base noun alone.'),
    '3319': ('curr', 'конкуренция', 'con-', 'prefix:together:con', 6045, 'concurrentia', 'n9956', 'Latin concurrentia preserves the first con-currere formation.'),
    '12221': ('trah', 'контракт', 'con-', 'prefix:together:con', 6065, 'contractus', 'n10877', 'The agreement noun has the earlier con-trahere formation.'),
    '12291': ('tribu', 'контрибуция', 'con-', 'prefix:together:con', 6068, 'contribūtiō', 'n10901', 'The named Latin noun is later than the con-tribuere root formation.'),
    '3190': ('cred', 'кредитор', '-tor', 'latin-pivot:creditor', 6411, 'crēditor', 'n11522', 'The precise lender noun comes from Latin creditor, a directly attested agent formation on credere.'),
    '6982': ('memor', 'мемориал', '-ia', 'latin-pivot:memoria', 8008, 'memoriālis', 'n28613', 'Late Latin memorialis preserves the earlier independently lexical memoria from memor.'),
    '8006': ('nasc', 'натура', '-tura', 'latin-pivot:natura', 8731, 'nātūra', 'n30475', 'Earlier Latin natura is the distinct first derivative from nascor.'),
    '8007': ('nasc', 'натуральный', '-tura', 'latin-pivot:natura', 8732, 'nātūrālis', 'n30475', 'Latin naturalis preserves the earlier lexical derivative natura.'),
    '8535': ('ordin', 'ординарный', '-arius', 'latin-pivot:ordinarius', 9372, 'ordinārius', 'n32936', 'All cited supply paths retain the Latin relational adjective on ordo.'),
    '321': ('ped', 'педаль', '-alis', 'latin-pivot:pedalis', 9891, 'pedālis', 'n34318', 'The current lexical noun ultimately continues Latin foot adjective pedalis before its technical substantivization.'),
    '12753': ('voc', 'провокация', 'pro-', 'prefix:forward:pro', 10912, 'prōvocātiō', 'n39228', 'Latin provocatio follows the separately prefixed pro-vocare.'),
    '5009': ('grad', 'прогресс', 'pro-', 'prefix:forward:pro', 10917, 'progressus', 'n38676', 'The noun progressus derives from the earlier pro-gredi.'),
    '2780': ('clam', 'прокламация', 'pro-', 'prefix:forward:pro', 10932, 'prōclāmātiō', 'n38472', "The proclamation's Latin action noun follows pro-clamare."),
    '9227': ('pon', 'пропозиция', 'pro-', 'prefix:forward:pro', 10953, 'prōpositiō', 'n38930', 'Latin propositio follows pro-ponere, not the base action noun positio.'),
    '2535': ('ced', 'процессия', 'pro-', 'prefix:forward:pro', 11023, 'prōcēssiō', 'n38435', 'The procession noun continues the same lexical pro-cedere model as процесс.'),
    '12552': ('vert', 'реверс', 're-', 'prefix:back:re', 11512, 'reversus', 'n41583', 'Both documented borrowing paths preserve the Latin backward re-vertere formation.'),
    '12861': ('volu', 'револьвер', 're-', 'prefix:back:re', 11520, 'revolvō', 'n41619', 'All historic donor routes given here converge on Latin re-volvere.'),
    '12860': ('volu', 'революция', 're-', 'prefix:back:re', 11521, 'revolūtiō', 'n41619', 'The nominal term follows the earlier re-volvere model, not a new ending model.'),
    '3133': ('cre', 'рекреация', 're-', 'prefix:back:re', 11597, 'recreātiō', 'n40652', 'Latin recreatio follows the separately prefixed re-creare.'),
    '10013': ('reg', 'ректор', '-tor', 'latin-pivot:rector', 11600, 'rēctor', 'n40664', 'Latin rector is the first agent noun derived from regere.'),
    '4330': ('flex', 'рефлекс', 're-', 'prefix:back:re', 11682, 'reflexus', 'n40810', 'The borrowed noun follows re-flectere through its reflexus formation.'),
    '4331': ('flex', 'рефлексия', 're-', 'prefix:back:re', 11683, 'reflexiō', 'n40810', 'Latin reflexio inherits the re-flectere root branch.'),
    '4475': ('form', 'формальный', '-alis', 'latin-pivot:formalis', 15443, 'formālis', 'n18570', 'All reported historical routes continue Latin formalis from forma.'),
    '4484': ('form', 'формула', '-ula', 'latin-pivot:formula', 15447, 'formula', 'n18602', 'The first lexical diminutive of forma is directly corroborated by the Latin and historical entries.'),
    '1393': ('fac', 'эффект', 'ex-', 'prefix:out:ex', 17985, 'effectus', 'n15232', 'The Latin noun or lexical outcome from efficere preserves the first ex- plus facio model.'),
})

def run(w,base,src,lewis):
    if (digest(base),digest(src),digest(lewis))!=(BASE_LOCK,PIN,LS_PIN):raise ValueError("wrong original evidence")
    receipt=json.loads((w/"russian-vasmer-exact-head-formation-routes-receipt.json").read_text())
    raw=gzip.decompress((w/"russian-vasmer-exact-head-formation-routes.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=receipt["output_sha256"]:raise ValueError("wrong current etymological scope linkage")
    routes={x["archive_id"].split(":")[-1]:x for x in map(json.loads,raw.splitlines())}
    ir=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=ir["scope_sha256"]:raise ValueError("scope snapshot mismatch")
    scopes={x["scope"].split(":")[-1]:x for x in map(json.loads,b.splitlines())}
    with ZipFile(src) as z:
        available={i:x for i,x in enumerate(csv.DictReader(io.StringIO(z.read("vasmer-master/articles.csv").decode()),delimiter="\t"),2) if i in {q[4] for q in RULES.values()}}
    lex={m[1].decode():sha256(m[0]).hexdigest() for m in E.finditer(lewis.read_bytes()) if m[1].decode() in {q[6] for q in RULES.values()}}
    out=[]
    with sql(base) as db:
        for i,(fam,word,comp,key,article,donor,n,why) in sorted(RULES.items()):
            a=scopes[i]; x=routes[i]; art=available[article]
            match=[v for v in x["evidence"] if v["source_record"]==article]
            donor_names=latin(html.fragment_fromstring(" ".join(art[k] for k in ("general","origin","trubachev")),create_parent="div").text_content())
            model=f"stage643:model:{fam}:ru:{key}"
            original=(a["scope"],a["lexeme"],a["sense"])
            if (x["archive_id"],x["lexeme"],x["sense"])!=original or len(match)!=1 or norm(art["word"])!=word or latin(donor) not in donor_names or a["documented_model"] not in (None,model):
                raise ValueError(("exact native reading and donor not reproduced",word))
            if (a["word"],a["language"],a["family"],a["authority"])!=(word,"ru",f"et11:family:{fam}","exact_confirmed_archive_scope") or db.execute(
                "SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{fam}",)).fetchone()!=("root",):
                raise ValueError("scope proof cannot cross another lexical reading or kind")
            out.append(dict(archive_id=a["scope"],family=a["family"],language="ru",word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=comp,stable_model=model,
                reference=["https://lexicography.online/etymology/vasmer/"+quote(word[0])+"/"+quote(word),LS_URL],
                decision_reason=why,exact_vasmer_locus=[article,art["pages"],match[0]["exact_article_content_sha256"]],
                classical_locus=[n,lex[n]],historical_forms_do_not_allocate_corpus_frequency=True,model_pool_closed=False,
                new_normative_membership=False,production_changed=False))
    r=dict(exact_russian_documentary_model_scopes=len(out),distinct_russian_models=len({x["stable_model"] for x in out}),
      source_words_redistributed=False,known_homographic_ranges_not_pooled=True,production_changed=False,
      output_sha256=dump(w/"russian-vasmer-classical-formation-chains.jsonl.gz",out))
    (w/"russian-vasmer-classical-formation-chains-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.source,t.lewis)
