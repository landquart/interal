"""Join already published language reviews to the exact current remaining queue.

This is a work-order and no-repeat aid. A matched review is not an admission,
binding, declaration of research exhaustion, or exclusion from any ranking.
"""
import argparse
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
from restore_stage643_locked_projection import canon,require,sha

FILES={
 'es-tail-coverage-v2.jsonl.gz':(None,'residual_review_status','residual_review_basis','documentary_leads'),
 'es-critical-holds.jsonl.gz':(None,'hold_type','why','source_urls'),
 'exact-late-source-holds.jsonl.gz':(None,'hold_type','reason','source_links'),
 'fr-remaining-formation-audit.json.gz':('residual_scope_review','status','reason','source_links'),
 'italian-open-case-audit.json.gz':('rows','status','reason','evidence_links'),
 'es-four-final-base-role.jsonl.gz':(None,'diagnostic_role','stated_etymology','publisher'),
 'es-diciente-base-role.jsonl.gz':(None,'diagnostic_role','stated_etymology','publisher'),
 'es-rene-clitic-participle-base-role.jsonl.gz':(None,'diagnostic_role','stated_etymology','publisher'),
}

def load(p,key=None):
    raw=gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
    if p.name.endswith('.jsonl.gz'):
        return list(map(json.loads,raw.splitlines()))
    x=json.loads(raw)
    return x[key] if key else x

def report(plan,next_evidence,pack):
    c=load(plan); p=load(next_evidence); rows={q['scope']:q for q in c['active']}
    require(len(rows)==c['distinct_unresolved_scopes'] and c['index_sha256']==p['checkpoint_index_sha256']
            and p['planner_sha256']==sha(plan),'mixed or repeated current scopes')
    pinned={i for lane in p['next_evidence_routes'] for i in lane['scopes']}
    existing=defaultdict(list); hashes={}
    for name,(container,status,reason,links) in FILES.items():
        path=pack/name;hashes[name]=sha(path)
        visited=set()
        for row in load(path,container):
            i=row['scope']
            require(i not in visited,'duplicate scope in documentary review '+name)
            visited.add(i)
            if i not in rows:continue
            now=rows[i]
            require(all(row[k]==now[k] for k in ('scope','sense','family')) and (row.get('word') is None or row['word']==now['word'])
                    and row.get('lexeme',row.get('lexical_identity',now['lexical_identity']))==now['lexical_identity'],
                    'old review belongs to an incompatible exact scope')
            links_data=row.get(links,[])
            if isinstance(links_data,str): links_data=[links_data]
            existing[i].append({'packet':name,'review_class':row[status],'reason':row[reason],
                'documentary_loci':links_data})
    output=[]
    for i,now in rows.items():
        reason='exact_next_evidence_already_defined' if i in pinned else (
            'protected_or_conflict_use_existing_exact_scope_only' if now['protected'] else
            'previous_review_reuse_before_search' if i in existing else
            'no_match_in_these_review_packets')
        output.append({'identity':{k:now[k] for k in ('scope','lexical_identity','sense','family','language','word','protected')},
            'action':reason,'historical_review_refs':existing[i],
            'current_finite_open_comparisons':now['finite_comparison_counts']['open']})
    output.sort(key=lambda q:(q['action'],-q['current_finite_open_comparisons'],q['identity']['scope']))
    return {'schema':'stage643-exact-history-reuse-census/1','checkpoint_index_sha256':c['index_sha256'],
            'plan_sha256':sha(plan),'route_sha256':sha(next_evidence),'review_packets':hashes,
            'exact_remaining':len(output),'exact_previous_review_matches':len([q for q in output if q['historical_review_refs']]),
            'counts_by_action':dict(Counter(q['action'] for q in output)),'rows':output,
            'catalogue_or_membership_mutations':0,'frequency_mutations':0,'global_certified':0,
            'exhaustion_claim':False,'stage_completed':False}

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('plan','next-evidence','pack','out'):a.add_argument('--'+n,type=Path,required=True)
    opt=a.parse_args()
    result=report(opt.plan,opt.next_evidence,opt.pack)
    opt.out.write_bytes(gzip.compress((canon(result)+'\n').encode(),mtime=0))
    print(canon({k:v for k,v in result.items() if k!='rows'}))
