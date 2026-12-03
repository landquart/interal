"""Enumerate all explicitly connected reverse spelling routes, without inferring membership."""
from argparse import ArgumentParser
from collections import Counter,defaultdict,deque
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import latin,read_classical,E,H,LS_PIN
from html import unescape
from scan_all_documented_model_neighbors import norm,get_edges,model_anchors,PLAIN,dat

def alias(l,w):
    # A comparison alias is only a discovery key. The exact original donor
    # spelling and all reading locators are preserved in each returned edge.
    return (l,latin(w) if l=="la" else norm(w))

def extract(l,archive,pin,expected):
    if digest(archive)!=pin:raise ValueError("digital source lock changed: "+l)
    graph=defaultdict(list);h=Counter(); n=0
    with gzip.open(archive,"rb") as f:
        for n,raw in enumerate(f,1):
            if b'"etymology_templates"' not in raw:continue
            a=json.loads(raw)
            if a.get("lang_code")!=l or a.get("pos") not in PLAIN or not isinstance(a.get("word"),str):continue
            w=a["word"]; head=alias(l,w)
            scopes=tuple(i for i,s in enumerate(a.get("senses",())) if
                     s.get("glosses") and not s.get("form_of") and not s.get("alt_of"))
            if not scopes:continue
            edges=set()
            for j,t in enumerate(a.get("etymology_templates") or []):
                for donor,k,part in get_edges(t,l):
                    base=alias(*donor)
                    if base==head:continue
                    edges.add((base,donor,j,k,part or ""))
            if edges:
                raw_digest=sha256(raw).hexdigest()
                for base,donor,j,k,part in sorted(edges):
                    graph[base].append((head,w,a["pos"],n,raw_digest,scopes,donor,j,k,part));h["explicit_edges"]+=1
    if n!=expected:raise ValueError("incomplete source file: "+l)
    return graph,dict(h,original_lines=n,distinct_explicit_ancestor_forms=len(graph))

def reach(l,seeds,graph):
    result=[];metrics=Counter()
    for m,starting in sorted(seeds.items()):
        pending=deque(sorted((x,0) for x in starting)); depth={x:0 for x in starting}
        all_edge_reads=defaultdict(list)
        while pending:
            root,d=pending.popleft()
            for h,w,pos,n,pin,scopes,src,slot,typ,part in graph.get(root,()):
                if h not in depth:
                    depth[h]=d+1;pending.append((h,d+1))
                if h in starting:continue
                all_edge_reads[h,w,pos].append(dict(raw_parent=[src[0],src[1]],
                    normalized_parent=[root[0],root[1]],parent_shortest_hops=d,
                    pinned_line=n,raw_sha256=pin,available_ordinary_reading_slots=list(scopes),
                    template_slot=slot,explicit_edge_type=typ,stated_component=part))
        for (k,w,pos),e in sorted(all_edge_reads.items()):
            result.append(dict(model=m,language=l,word=w,pos=pos,shortest_explicit_route_hops=depth[k],
                joining_evidence_only=True,raw_edges=e,assigned_family_membership=False,assigned_model=False,
                global_candidate_inventory_closed=False,final_representative=None))
            metrics["shortest_hop_"+str(depth[k])]+=1
    return result,dict(metrics)

def historical_extra_seeds(w,lewis,scope_rows):
    if digest(lewis)!=LS_PIN:raise ValueError("historical seed source edition drift")
    sections={x[1].decode():x[0] for x in E.finditer(lewis.read_bytes())}
    by_scope={r["scope"]:r for r in scope_rows}
    labels=(
      ("english-gcide-attested-first-models","historical_prefix_locus"),
      ("english-gcide-supplementary-first-models","historical_prefix_locus"),
      ("spanish-dicca-attested-first-models","classical_independent_entry_refs"),
      ("italian-treccani-classical-and-local-exact-models","Latin_anchors"),
      ("italian-strig-exact-existing-model-scopes","exact_classical_anchors"),
      ("russian-vasmer-classical-formation-chains","classical_locus"),
      ("french-tlfi-full-classical-formation-paths","first_formation_original_loci"),
      ("french-original-parent-and-serial-models","classical_prefix_anchor"),
      ("verified-shared-classical-model-paths","classical_prefix_anchor")
    )
    seeds=defaultdict(lambda:defaultdict(set)); evidence=[]
    for label,kind in labels:
        f=w/(label+".jsonl.gz")
        if not f.exists() and label=="verified-shared-classical-model-paths":continue
        raw=gzip.decompress(f.read_bytes())
        rec=json.loads((w/(label+"-receipt.json")).read_text())
        if sha256(raw).hexdigest()!=rec["output_sha256"]:raise ValueError("altered original formative route")
        for q in map(json.loads,raw.splitlines()):
            if ":prefix:" not in q["stable_model"]:continue
            row=by_scope[q["archive_id"]]
            if row["documented_model"]!=q["stable_model"] or row["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}:
                continue
            a=q.get(kind)
            if not a:continue
            if kind in {"historical_prefix_locus","classical_locus","classical_prefix_anchor"}:i,d=a
            elif kind=="exact_classical_anchors":
                i="n10651" if q["first_component"]=="con-" else next(k for k in a if k not in {"n10651","n10646"})
                d=a[i]
            else:i,d=a[-1]
            b=sections[i];h=H.search(b)
            if not h or sha256(b).hexdigest()!=d:raise ValueError("historical prefix does not match evidence anchor")
            anchor=latin(unescape(h[1].decode())).replace("-","")
            if not anchor.isascii() or not anchor.isalpha():raise ValueError("invalid earliest Latin anchor")
            seeds[row["language"]][row["documented_model"]].add(("la",anchor))
            evidence.append([row["scope"],row["documented_model"],anchor,i,d])
    # Propagate a verified historical seed across language-specific model
    # keys only within the same already documented family and prefix role.
    # This changes discovery recall, not a scope or normative assignment.
    cross=defaultdict(set)
    for _,m,stem,_,_ in evidence:
        x=m.split(":",4);cross[(x[2],x[4])].add(("la",stem))
    for r in scope_rows:
        m=r["documented_model"]
        if not m or ":prefix:" not in m or r["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}:
            continue
        x=m.split(":",4)
        seeds[r["language"]][m].update(cross[x[2],x[4]])
    # Distinct article readings remain separate. Only an unambiguous strict
    # explicitly stated Latin child -> parent is added as a discovery route.
    latin_entries=read_classical(lewis); reverse=defaultdict(set)
    for k,rows in latin_entries.items():
        if len(rows)==1 and len(rows[0]["stated_parent_keys"])==1:
            parent,=rows[0]["stated_parent_keys"]
            if parent!=k:reverse[parent].add(k)
    return seeds,reverse,evidence

def extend_latin(anchors,reverse):
    queue=deque(k for l,k in anchors if l=="la")
    seen=set(queue)
    while queue:
        for new in reverse.get(queue.popleft(),()):
            if new in seen:continue
            seen.add(new);queue.append(new)
    return anchors|{("la",x) for x in seen}

def run(w,ed,overlay_receipt,lewis=None,adjacency_cache=None):
    src=json.loads(overlay_receipt.read_text())["by_language"]
    pins={f[0]:f[3] for line in (ed/"sources.tsv").read_text().splitlines() if (f:=line.split("\t"))}
    b=gzip.decompress((w/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    q=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(b).hexdigest()!=q["reviewed_bindings_sha256"]:raise ValueError("changed seed model scopes")
    semantic=list(map(json.loads,b.splitlines()))
    seed,original=model_anchors(semantic)
    hist,latin_graph,evidence=historical_extra_seeds(w,lewis,semantic) if lewis else ({},{},[])
    from transitive_adjacency_cache import collect,source_revision
    revision=source_revision(extract,alias,get_edges,norm,latin,PLAIN) if adjacency_cache else None
    out=[];by={}
    for l,pin in sorted(pins.items()):
        seeds=defaultdict(set)
        for k,m in seed[l].items():
            for i in m:seeds[i].add(alias(*k))
        for m,added in hist.get(l,{}).items():
            seeds[m].update(added)
        base_anchors=sum(map(len,seeds.values()))
        if latin_graph:
            seeds={m:extend_latin(a,latin_graph) for m,a in seeds.items()}
        graph,h=collect(l,ed/(l+".gz"),pin,src[l]["source_lines"],adjacency_cache,extract,revision)
        rows,j=reach(l,seeds,graph); out+=rows
        by[l]=h|j|dict(candidate_reading_rows=len(rows),observed_input_models=len(seeds),added_strict_classical_descent_anchors=sum(map(len,seeds.values()))-base_anchors)
        del graph
        print(l,by[l],flush=True)
    r=dict(scanned_models=len(original),fixed_language_editions=len(by),per_language=by,
        complete_within_predicate_explicit_parent_graph=True,unannotated_routes_still_open=True,
        candidates=len(out),final_representatives=0,production_changed=False,
        source_linked_historical_prefix_anchors=evidence,
        Latin_graph_included=bool(lewis),
        scope_seed_sha256=q["reviewed_bindings_sha256"],
        output_sha256=dump(w/"transitive-documented-model-neighbors.jsonl.gz",out))
    (w/"transitive-documented-model-neighbors-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions","overlay-receipt"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--lewis",type=Path)
    p.add_argument("--adjacency-cache",type=Path)
    a=p.parse_args();run(a.work,a.editions,a.overlay_receipt,a.lewis,a.adjacency_cache)
