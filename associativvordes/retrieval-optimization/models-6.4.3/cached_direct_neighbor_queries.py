"""Evaluate the original direct-neighbor query from the pinned adjacency layer."""
from collections import defaultdict
from pathlib import Path
from audit_transitive_documented_neighbors import alias,extract
from scan_all_documented_model_neighbors import get_edges,norm,PLAIN
from reopen_classical_model_chains import latin
from transitive_adjacency_cache import collect,source_revision

def select_direct(anchors,graph):
    out=defaultdict(list); articles=defaultdict(set)
    for base,models in anchors.items():
        # The transitive cache folds Latin search spellings. The original
        # direct predicate used the exact raw normalized donor, so filter back
        # before admitting a route from this broader lookup key.
        for h,word,pos,n,sha,slots,donor,j,typ,part in graph.get(alias(*base),()):
            if donor!=base or donor==h:continue
            for m in models:
                articles[m,word,pos,n,sha,slots].add((j,donor[0],donor[1],typ,part))
    # Original scan walks the pinned source in original line order. Sorting by
    # line restores that order even when multiple search anchors reach a row.
    for (m,word,pos,n,sha,slots), proofs in sorted(articles.items(), key=lambda kv:(kv[0][3],kv[0][:3])):
        out[m,word,pos].append([n,sha,list(slots),sorted(proofs)])
    return dict(out)

def scan_cached_direct(l,archive,pin,expected,anchors,cache):
    revision=source_revision(extract,alias,get_edges,norm,latin,PLAIN)
    graph,metrics=collect(l,archive,pin,expected,Path(cache),extract,revision)
    return metrics["original_lines"],select_direct(anchors,graph)
