"""Route exact, already researched scopes to the next missing evidence, not the same lookup."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())


def execute(plan, pack, register):
    input_rows = plan['active']
    active = {r['scope']: r for r in input_rows}
    if len(active)!=len(input_rows) or len(active)!=plan['distinct_unresolved_scopes']:
        raise ValueError('active planner identities are not unique')
    routes = defaultdict(list)
    already = {}
    not_pending = []
    for task in register['routes']:
        for name, digest in task['sources'].items():
            f=pack/name
            if f.parent!=pack or sha(f)!=digest:
                raise ValueError('documentary packet changed: '+name)
        for ref in task['identities']:
            scope=ref['scope']
            if scope in already or scope in not_pending:
                raise ValueError('duplicate priority identity: '+scope)
            if scope not in active:
                not_pending.append(scope)
                continue
            row=active[scope]
            identity = {k: row[k] for k in ('scope','sense','word','family','language','protected')}
            identity['lexical_identity']=row['lexical_identity']
            if identity!=ref:
                raise ValueError('documentary priority identity changed: '+scope)
            already[scope]=task['id']
            routes[task['id']].append(scope)
    # A recorded conflict never removes candidates, changes rank, or certifies exhaustion.
    lanes=[]
    for task in register['routes']:
        scopes=sorted(routes[task['id']])
        if not scopes:
            continue
        lanes.append({'route':task['id'],'next_evidence':task['next_evidence'],'scopes':scopes,
            'sources':task['sources'],'protected_scopes':sum(active[s]['protected'] for s in scopes),
            'affected_open_finite_comparisons':sum(active[s]['finite_comparison_counts']['open'] for s in scopes)})
    lanes.sort(key=lambda t:(-len(t['scopes']),-t['affected_open_finite_comparisons'],t['route']))
    fresh=sorted(set(active)-set(already))
    return {'schema':'stage643-exact-next-documentary-priority/1',
        'checkpoint_index_sha256':plan['index_sha256'],
        'active_scope_count':len(active),'prior_research_reused':len(already),
        'sources_not_to_requery_without_new_lead':len(set(n for task in register['routes'] for n in task['sources'])),
        'next_evidence_routes':lanes,'priority_scope_ids_without_pinned_targeted_route':fresh,
        'resolved_out_of_current_queue':sorted(not_pending),
        'research_reuse_only_no_competition_or_membership_changes':True,'stage_completed':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('planner','pack','register','out'):
        p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args()
    o=execute(read(a.planner),a.pack,read(a.register))
    o['planner_sha256']=sha(a.planner)
    o['register_sha256']=sha(a.register)
    a.out.write_text(json.dumps(o,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
