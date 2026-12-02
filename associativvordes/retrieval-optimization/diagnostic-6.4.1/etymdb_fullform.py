"""One exact historical EtymDB edge; never infer a spelling or merge node IDs."""
from collections import defaultdict
from zipfile import ZipFile

from native import PINS, source_name, source_fields
from raw_replay.replay import hk

RELATIONS = {"inh","bor","der","der(p)","der(s)"}
SOURCE_SHA = "878e5a55627048c6ed414a7b23739fe2385bd723"


def historical_bridges(path, anchors):
    rows = {}
    keyed = defaultdict(set)
    parent_groups = {}
    result = defaultdict(list)
    with ZipFile(path) as a:
        files = {f:source_name(a,f) for f in PINS}
        for line, fields in source_fields(a,files["etymdb_values.csv"]):
            node, language, _origin, word, *_ = fields
            key = hk(language, word)
            if key:
                i=int(node)
                rows[i]=(key,line)
                keyed[key].add(i)
        for _,fields in source_fields(a,files["etymdb_links_index.csv"]):
            group,*members=map(int,fields)
            parent_groups[group]=members
        for line, (relation,child,raw_parent) in source_fields(a,files["etymdb_links_info.csv"]):
            child,raw_parent=int(child),int(raw_parent)
            if relation not in RELATIONS or child not in rows:
                continue
            members=parent_groups.get(raw_parent,[raw_parent])
            if len(members)!=1 or members[0] not in rows or child==members[0]:continue
            parent=members[0]
            c,cl=rows[child];p,pl=rows[parent]
            if c==p or len(keyed[c])!=1 or len(keyed[p])!=1:continue
            for q in sorted({s["query"] for s in anchors.get(p,())}):
                result[c].append({"query":q,"source":"EtymDB","revision":SOURCE_SHA,"edge_row":line,
                                  "child_row":cl,"parent_row":pl,"child_id":child,"parent_id":parent,
                                  "historical_word":list(c),"anchor":list(p),"relation":relation})
    return dict(result),len(rows)
