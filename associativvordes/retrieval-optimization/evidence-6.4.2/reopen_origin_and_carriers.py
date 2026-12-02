"""Find exact registered carriers without treating origin routing as proof of membership."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import file_digest,sha256
import gzip
import json
from pathlib import Path
import sqlite3
from intake_stage642 import dump

PINS={
 "full-carriers.sqlite":"4cbcda9080d0c10cf8dc5fca2fd15301eae8546eb2482b380f77748c8b7e8fc5",
 "registered-origin-routing.sqlite":"c95d2c0eaccd3cb9e12cb864e4d85b105d8f028a2c4ec5de8216b9bd5c19d3ab",
 "typed.sqlite":"477537abea3d5e2071c59cb883dfef96ee68e8a07ea54e1f3f91cdc1d326cc04",
 "candidates.sqlite":"f6ed44dafc18f51de39dfa4fa67960131541ed1ef7dd971586caea722be74acf",
}
def ro(path):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=PINS[path.name]:raise ValueError(f"{path.name}: source mismatch")
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def run(work, sources):
    blob=gzip.decompress((work/"rebound-graph-evidence-12059.jsonl.gz").read_bytes())
    proof=json.loads((work/"rebound-graph-evidence-receipt.json").read_text())
    if sha256(blob).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("evidence queue changed")
    wanted=[r for r in map(json.loads,blob.splitlines()) if r["disposition"] in
        ("title_found_graph_path_not_bound_at_article_level","no_exact_title_in_nine_replayed_source_inputs")]
    keys={(r["language"],r["word"]) for r in wanted}
    if len(wanted)!=4488:raise ValueError("unexpected uncovered route queue")
    docs=defaultdict(list); eq=defaultdict(list); typed=defaultdict(list); reg=defaultdict(list)
    for name in PINS:
        with ro(sources/name) as d:
            if name=="full-carriers.sqlite":
                for l,w,e,i,p,s,n in d.execute("SELECT language,word,edition,line,pos,raw_sha256,sense_count FROM article ORDER BY edition,line"):
                    if (l,w) in keys:docs[l,w].append({"edition":e,"line":i,"pos":p,"raw_sha256":s.hex(),"sense_count":n})
                for l,w,i,n in d.execute("SELECT language,word,id,line FROM etymdb ORDER BY id"):
                    if (l,w) in keys:eq[l,w].append({"etymdb_lexical_id":i,"line":n})
            if name=="typed.sqlite":
                for l,w,e,i,p,h,x,y,t,u,v in d.execute("""SELECT a.language,a.word,a.edition,a.line,a.pos,a.raw_sha256,
                           s.language,s.word,z.channel,s.edition,s.line FROM article a JOIN link z USING(edition,line)
                           JOIN seed s ON s.edition=z.seed_edition AND s.line=z.seed_line
                           WHERE z.channel='explicit_language_qualified_etymology_link' ORDER BY a.edition,a.line,s.edition,s.line"""):
                    if (l,w) in keys:typed[l,w].append({"edition":e,"line":i,"pos":p,"raw_sha256":h,"source_language":x,"source_title":y,
                                                        "kind":t,"source_article":[u,v]})
            if name=="registered-origin-routing.sqlite":
                with ro(sources/"candidates.sqlite") as other:
                    ids={row[0]:row[1:] for row in other.execute("SELECT id,language,word,source_id,channel FROM candidate") if row[1:3] in keys}
                for rid,w,olang,oform,state,sunit,cand in d.execute("""SELECT r.id,r.word,r.origin_language,r.origin_form,r.lexical_type_status,
                          c.source_unit,c.candidate FROM register r JOIN candidate_route c ON c.root_id=r.id ORDER BY r.id,c.source_unit,c.candidate"""):
                    if cand in ids:
                        l,title,native,ch=ids[cand]
                        reg[l,title].append({"root_id":rid,"root_word":w,"source_unit":sunit,"candidate_id":cand,
                         "origin_language":olang,"origin_form":oform,"lexical_type_status":state,"original_candidate_source":native,"channel":ch})
    rows=[];stats=Counter()
    for r in wanted:
        l,w=r["language"],r["word"];k=l,w
        lane=("exact_typed_head_edge_needs_family_scope" if typed[k] else "existing_registered_origin_route_needs_exact_scope" if reg[k] else
              "exact_headword_in_complete_additional_carriers" if docs[k] else
              "only_exact_etymdb_lexical_id_without_reader_binding" if eq[k] else "no_new_head_or_source_locator")
        stats[l,lane]+=1
        rows.append({"query":r["query"],"language":l,"word":w,"old_disposition":r["disposition"],
                    "forward_lane":lane,"articles":docs[k],"etymdb_nodes":eq[k],"typed_source_links":typed[k],
                    "prior_registered_routes":reg[k],"no_member_identity_inferred":True})
    rep={"worklist":len(rows),"by_language_and_lane":[list(k)+[v] for k,v in sorted(stats.items())],
        "total_by_lane":dict(Counter(x["forward_lane"] for x in rows)),"readonly_source_pins":PINS,
        "output_uncompressed_sha256":dump(work/"full-carrier-reopening-4488.jsonl.gz",rows),
        "status":"source_carriers_reopened_stage_open","closed_test_used":False,"production_changed":False}
    (work/"full-carrier-reopening-receipt.json").write_text(json.dumps(rep,sort_keys=True,indent=2)+"\n")
    print(rep)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","sources"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.sources)
