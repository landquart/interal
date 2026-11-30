import assert from "node:assert/strict";
import {writeFileSync,readFileSync} from "node:fs";
import {compileDevelopment,run} from "./development.mjs";
const c=compileDevelopment(),r=run();
const rows=r.cases.map(x=>{const i=c.byId.get(x.id),d=c.engine.evaluate(i.q);return {id:x.id,familyId:x.familyId,language:x.language,target:i.plan.meaning,lemma:x.lemma,definition:x.sense,documentaryContext:(d.identity?.sources??[]).map(s=>s.fact).join(" "),reference:x.reference,role:"development_diagnostic"}});
assert.equal(rows.length,93);assert.equal(rows.filter(x=>x.reference==="confirmed").length,54);
const refs=[
 ["et32:case:007","deed, act performed",0,["дело, поступок, деяние, действие","полит. закон, постановление","театр. акт, действие (в опере, драме)"]],
 ["et32:case:021","performed by hand",0,["ручной","Anleitung, Handbuch, Gebrauchsanweisung, Bedienungsanleitung"]],
 ["et32:case:022","handbook",1,["ручной","Anleitung, Handbuch, Gebrauchsanweisung, Bedienungsanleitung"]],
 ["fresh:de-regal-right","sovereign right",1,["ein offenes Gestell, an dem mehrere Bretter befestigt sind, die als Ablage dienen","ein dem Staat oder Staatsoberhaupt zustehendes Hoheitsrecht","eine tragbare Kleinorgel mit Zungenpfeifen","ein Zungenpfeifenregister bei Orgeln"]],
 ["fresh:de-regal-shelf","shelving unit",0,["ein offenes Gestell, an dem mehrere Bretter befestigt sind, die als Ablage dienen","ein dem Staat oder Staatsoberhaupt zustehendes Hoheitsrecht","eine tragbare Kleinorgel mit Zungenpfeifen","ein Zungenpfeifenregister bei Orgeln"]],
 ["original:fr-reglement-payment","settlement or payment",2,["распоряжение, постановление, предписание","регламент; устав, положение; наставление","расчёт; плата (в окончательный расчёт)"]],
 ["et32:case:036","go out",0,["выходить, выйти","отходить, отправляться (о транспорте)","восходить (о светилах)"]],
 ["et32:case:051","salted sausage",0,["eine bekannte italienische Dauerwurstsorte, die in vielfältigen Varianten hergestellt und durch spezielle Mikroorganismen fermentiert wird","der Tollpatsch","der Zugluftstopper"]],
 ["et32:case:052","sleep",0,["der Schlaf","die Müdigkeit","der Traum"]],
 ["new:02","freedman",0,["истор. вольноотпущенник","истор. вольнодумец","распутник, развратник"]],
 ["new:03","freethinker",1,["истор. вольноотпущенник","истор. вольнодумец","распутник, развратник"]],
 ["new:04","debauchee",2,["истор. вольноотпущенник","истор. вольнодумец","распутник, развратник"]],
 ["new:14","acting force or factor",1,["агент, посредник, представитель","агент (действующая сила), фактор"]],
 ["new:21","musical discord of simultaneous tones",0,["муз. нарушение гармонии, благозвучия, одновременное звучание двух или более несозвучных тонов","перен. то, что не соответствует, противоречит чему-либо, вносит разлад, нарушая гармонию","филол. вид рифмующего созвучия, в котором не совпадают ударные гласные"]],
 ["new:22","figurative discord, disagreement",1,["муз. нарушение гармонии, благозвучия, одновременное звучание двух или более несозвучных тонов","перен. то, что не соответствует, противоречит чему-либо, вносит разлад, нарушая гармонию","филол. вид рифмующего созвучия, в котором не совпадают ударные гласные"]]
].map(([id,query,selected,alternatives])=>({id,query,selected,alternatives,scope:"documentary slot ranking diagnostic; translations selected editorially, not independent gold"}));
writeFileSync(process.argv[2],JSON.stringify({schema:"stage46-model-input/1",rows,senseRanking:refs,independentTestUsed:false},null,2)+"\n",{flag:"wx"});
