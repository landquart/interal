"""Finite adjudications of archive-anchored modern bases; frequency remains independent."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

GROUP={
 "1564":("activity","The modern noun names activity of the overt modifier, including the specialised variability or catalytic measure reading."),
 "3215":("growth","The same growth process survives as an outgrowth in the exact anatomical/general noun reading."),
 "4137":("iron (metal, tool made of iron)","Iron is the deficient substance; the compound has the adjective reading only."),
 "4609":("fundamental","The modern noun uses the archived adjectival base to qualify data or theorem. The base is not a noun homograph."),
 "4951":("degree","The modern compound retains degree, either as rank or a scale/ratio quantifying the explicitly named criterion."),
 "5251":("habitat","The gloss identifies a breeding habitat or the protective action directed at habitat."),
 "5822":("laboratory","The exact reading names the doctor, production setting, or instrument by its relation to a laboratory."),
 "6050":("freedom; liberty","The Italian prefix negates the same liberty/freedom; it does not transfer a different noun reading."),
 "6137":("local","The place-based identity is the qualifying local element of the term for a local patriot."),
 "6168":("place (location; position)","The ratio is anchored to the specific place of birth. Treccani establishes nativo del luogo as the source, without relying on the binary parse of the scraped article."),
 "756":("engine (mechanical device)","The noun names a specific type of mechanical motor, not the figurative motive or driving force."),
 "7952":("nationality","The certified nationality/citizenship status is retained as a status held in more than one nation."),
 "7987":("nation","The nation as a population gives the second component of the state–nation compound."),
 "8051":("ship","The naval term designates a ship serving as a light; ship remains the head."),
 "171":("look, glance, gander","The suffix adds pejorative force to the same glance, not to the unrelated physical eye lexeme."),
 "9152":("position, location","The overt first component specifies which position. Only the cited noun reading participates."),
 "10163":("salt, sal","Treccani expressly distinguishes these named ordinary/mineral salt varieties under the same salt reading."),
 "10409":("segment","A material/anatomical or geometrical segment remains the defining component."),
 "10908":("resonance","The exact modern reading names specialised resonance or its effect, retaining the physical resonance component."),
 "10983":("aspect","The environment specifies the scope of the aspect; the gloss names the aspect itself."),
 "11153":("stability","The first component supplies a field or physical exposure for the same state of stability."),
 "11887":("intentional","The legal term names a result exceeding the agent's intention. It does not merely describe intention in general."),
 "12693":("word (item of vocabulary, especially in language learning)","Learning or listing vocabulary items uses the precise pedagogical sense of Vokabel."),
 "12825":("volume","The current term denotes a volume, a relationship among volumes, or a measurement/response to the stated amount of volume."),
}
AUTHORITIES={
 "excroissance":("TLFi, exact anatomical outgrowth heading","https://www.cnrtl.fr/definition/excroissance"),
 "luogonatività":("Treccani, exact definition and nativo del luogo etymology","https://www.treccani.it/vocabolario/luogonativita/"),
 "préterintentionnel":("Dictionnaire de droit criminel, exact heading and doctrine quotations","https://www.ledroitcriminel.fr/dictionnaire/lettre_p/lettre_p_pr.htm"),
 **{w:("Treccani, sale, sense 2 as subdivided by named varieties","https://www.treccani.it/vocabolario/sale/")
    for w in ("sale fino","sale grosso","sale marino")}
}
PHRASES={"sale fino","sale grosso","sale marino"}

def frequency(root,rows):
    requests=defaultdict(set)
    for r in rows:requests[r["language"]].add(r["word"])
    seen=defaultdict(list);pins={}
    for l,keys in sorted(requests.items()):
        entries=sorted((root/l).glob("*.json"))
        if len(entries)!={"de":4,"fr":4,"it":3}[l]:raise ValueError("unexpected approved frequency lists")
        for p in entries:
            raw=p.read_bytes()
            source=f"{l}/{p.name}"
            pins[source]=sha256(raw).hexdigest()
            for rank,row in json.loads(raw).items():
                if not isinstance(row,dict):raise ValueError("expected rank/headword/IPM source")
                for w,ipm in row.items():
                    if w in keys and isinstance(ipm,(float,int)) and not isinstance(ipm,bool) and ipm>0:
                        seen[l,w].append({"source":source,"rank":rank,"spelling":w,"source_ipm":ipm})
    return seen,pins

def run(work,corpus):
    content=gzip.decompress((work/"current-forms-exact-context-59.jsonl.gz").read_bytes())
    proof=json.loads((work/"current-forms-exact-context-receipt.json").read_text())
    if sha256(content).hexdigest()!=proof["sha256"]:raise ValueError("wrong source pack")
    rows=list(map(json.loads,content.splitlines()))
    hits,pins=frequency(corpus,rows)
    edition_sha=json.loads((work/"multihop-reopened-articles-receipt.json").read_text())["source_pins"]
    out=[]
    for r in rows:
        a,=r["verified_archive_base"]
        w=r["word"];l=r["language"]
        base,end=r["articles"][-2:]
        b,c=base["raw_context"],end["raw_context"]
        i,=base["article_lexical_slots"]; j,=end["article_lexical_slots"]
        expected,note=GROUP[a["archive_id"]]
        if expected not in b["reading_slots"][i]["glosses"] or c["word"]!=w:raise ValueError(f"{w}: fixed scope changed: expected {expected!r}, got {b['reading_slots'][i]['glosses']!r}")
        if any(c["reading_slots"][j][k] for k in ("alt_of","form_of")):raise ValueError("form-of is not the term")
        tag="documentary_term_support_lexicalization_not_granted" if w in PHRASES else "confirmed_documentary_current_correspondence"
        supplementary=AUTHORITIES.get(w)
        ipm=hits[l,w]
        out.append({"family":a["family"],"source_query":r["query"],"language":l,"word":w,
          "source_reading":{"archive_sha256":edition_sha[l],"raw_sha256":end["sha256"],"line":end["line"],"slot":j,"pos":end["pos"],"template_slot":end["slot"]},
          "archive_anchor":a,"explicit_component":b["word"],"path_sha256":r["witness_sha256"],"evidence_status":tag,"documentary_alignment":note,
          "second_source":dict(zip(("proof","url"),supplementary)) if supplementary else None,
          "spelling_observations":ipm,
          "frequency_state":"spelling_ipm_only_no_sense_ipm" if ipm else "frequency_hold",
          "model_assigned":False,"official_scope_id_assigned":False,"published_membership_changed":False})
    if len(out)!=59 or len(GROUP)!=len({r["archive_anchor"]["archive_id"] for r in out}):raise ValueError("wrong review scope")
    report={"readings":len(out),"evidence_status":dict(Counter(r["evidence_status"] for r in out)),
      "frequency_status":dict(Counter(r["frequency_state"] for r in out)),
      "frequency_sources_sha256":pins,"output_uncompressed_sha256":dump(work/"reviewed-current-forms-59.jsonl.gz",out),
      "official_membership_changes":0,"scores_recalculated":False}
    (work/"reviewed-current-forms-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","corpus"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.corpus)
