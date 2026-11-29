"""Reopen pinned EtymDB v2.1 data independently; preserve archive and new source separately.
Only candidate discovery: EtymDB does not establish a selected modern sense or permitted national correspondence.
"""
import argparse,collections as C,csv,hashlib,json,unicodedata as U
from pathlib import Path
from archive_evidence import tsv,write,summary
VERSION='878e5a55627048c6ed414a7b23739fe2385bd723'
LANG={'en':'English','de':'German','fr':'French','es':'Spanish','it':'Italian','ru':'Russian','la':'Latin','grc':'Ancient Greek',
      'fro':'Old French','frm':'Middle French','xno':'Anglo-Norman','enm':'Middle English','ang':'Old English','gmh':'Middle High German',
      'goh':'Old High German','LL.':'Late Latin','osp':'Old Spanish','pro':'Old Occitan','nl':'Dutch','el':'Greek','vul':'Vulgar Latin',
      'ine-pro':'Proto-Indo-European','pt':'Portuguese','la-vul':'Vulgar Latin','la-lat':'Late Latin','la-med':'Medieval Latin'}
CONTROL={k for k in ('en','de','fr','es','it','ru')}
ALIAS={v.casefold():k for k,v in LANG.items()}
# Direct inheritance, borrowing, derivation and explicitly recorded component links only.
# Compound-component links still need meaning and morphology checks; not proof of membership.
DIRECTIONAL={'inh','bor','der','cmpd','cmpd+bor','der(s)'}
def language(s):return ALIAS.get(s.casefold(),s)
def exact(s):return U.normalize('NFC',s).strip()
def loose(s):return ''.join(c for c in U.normalize('NFD',exact(s).casefold()) if U.category(c)!='Mn')
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.reader(f,delimiter='\t')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def node_match(a,b):
    if language(a[0])!=language(b[0]):return 'different'
    if exact(a[1])==exact(b[1]):return 'exact'
    if loose(a[1])==loose(b[1]):return 'normalized_candidate'
    return 'different'
def expand(node,groups,seen=frozenset()):
    if not node.startswith('-'):return (node,)
    if node in seen:raise ValueError('cyclic source group '+node)
    return tuple(n for x in groups[node] for n in expand(x,groups,seen|{node}))
def main(raw,source,out):
    out.mkdir(parents=True,exist_ok=True)
    data=source/'data/split_etymdb'
    paths={n:data/n for n in ('etymdb_values.csv','etymdb_links_info.csv','etymdb_links_index.csv')}
    manifest={n:sha(p) for n,p in paths.items()}
    manifest['DATA_LICENSE']=sha(source/'DATA_LICENSE')
    source_rows={}
    active=set()
    for name in ('registry_ipm_updated.tsv','removed_ipm_updated.tsv'):
        for r in tsv(raw/name):
            assert r['id'] not in source_rows
            source_rows[r['id']]=r
            if name.startswith('registry'):active.add(r['id'])
    assert len(source_rows)==13240
    requested=C.defaultdict(list); historical=[]
    for i,r in enumerate(tsv(raw/'historical_paths_review13.tsv'),1):
        if r['dataset']!='etymdb':continue
        steps=json.loads(r['steps']);historical.append((i,r,steps))
        for s in steps:requested[int(s['line'])].append(s)
    groups={}
    for row in read(paths['etymdb_links_index.csv']):
        if row:groups[row[0]]=tuple(row[1:])
    # All source nodes inspected; distinguish exact from normalized headwords.
    wanted={(r['language'],loose(r['word'])) for r in source_rows.values()}
    anchor_requests={(language(r['anchor_language']),loose(r['anchor'])) for _,r,_ in historical if r['scope']=='original_anchor'}
    values={};heads=C.defaultdict(list);anchor_heads=C.defaultdict(list);counts=C.Counter();source_anomalies=[]
    for i,row in enumerate(read(paths['etymdb_values.csv']),1):
        if not row:continue
        if len(row)!=5:
            source_anomalies.append({'table':'etymdb_values.csv','row':i,'reason':'unexpected_column_count','raw_fields':row})
            counts['malformed_value_rows']+=1
            continue
        rid,lang,_,word,gloss=row
        lang=language(lang)
        values[rid]=(lang,word,gloss,i)
        key=(lang,loose(word))
        if key in wanted:heads[key].append(rid)
        if key in anchor_requests:anchor_heads[key].append(rid)
        counts['source_value_rows']+=1
    # Reverse graph of only directional source relations, preserving line locator.
    # No depth/count cap. Grouped parents are candidates, never a proof of derivational direction at sense level.
    reverse=C.defaultdict(list);located={}
    for i,row in enumerate(read(paths['etymdb_links_info.csv']),1):
        if len(row)!=3:
            source_anomalies.append({'table':'etymdb_links_info.csv','row':i,'reason':'unexpected_column_count','raw_fields':row})
            counts['malformed_link_rows']+=1
            continue
        typ,child,parent=row
        counts['source_relation_rows']+=1
        if i in requested:located[i]=(typ,child,parent)
        if typ not in DIRECTIONAL:continue
        try:pp=expand(parent,groups)
        except (KeyError,ValueError) as e:
            source_anomalies.append({'table':'etymdb_links_info.csv','row':i,'reason':'invalid_parent_group','raw_fields':row,'detail':str(e)})
            counts['invalid_parent_group_rows']+=1
            continue
        for pa in pp:
            if pa in values and child in values:reverse[pa].append((child,i,typ))
            else:counts['missing_source_endpoint_occurrences']+=1
    edge_review=[];verified_paths=[];anchors=C.defaultdict(set)
    for i,r,steps in historical:
        rid=r['id'];cur=source_rows.get(rid);results=[]
        for s in steps:
            actual=located.get(int(s['line']))
            item={'source_line':s['line'],'archived_type':s['type'],'archived_child':s['child'],'archived_parent':s['parent']}
            if actual:
                typ,child,parent=actual
                try:pp=expand(parent,groups)
                except (KeyError,ValueError):pp=()
                cm=node_match(s['child'],values[child][:2]) if child in values else 'different'
                pm=[(p,node_match(s['parent'],values[p][:2])) for p in pp if p in values]
                compatible=[p for p,m in pm if m!='different']
                item.update({'actual_type':typ,'actual_child_id':child,'actual_parent_group':parent,'actual_compatible_parent_ids':compatible,
                    'child_match':cm,'parent_match':'exact' if any(m=='exact' for _,m in pm) else 'normalized_candidate' if compatible else 'different',
                    'type_match':typ==s['type'],'directional_relation_candidate':typ in DIRECTIONAL})
            item['exact_record_match']=bool(actual and item['type_match'] and item['child_match']=='exact' and item['parent_match']=='exact')
            item['normalized_record_match']=bool(actual and item['type_match'] and item['child_match']!='different' and item['parent_match']!='different')
            counts['archive_edge_occurrences']+=1
            counts['exact_archive_edge_matches']+=item['exact_record_match']
            counts['normalized_or_exact_archive_edge_matches']+=item['normalized_record_match']
            results.append(item)
        same_family=bool(cur and cur['id'] in active and r['family'] in (cur['family'],cur['old_family']))
        chain_ok=bool(results and all(x['normalized_record_match'] and x['directional_relation_candidate'] for x in results)
                      and r['declared_mode']=='directional' and all(s['weak']==0 for s in steps)
                      and all(node_match(a['parent'],b['child'])!='different' for a,b in zip(steps,steps[1:]))
                      and node_match(steps[-1]['parent'],[r['anchor_language'],r['anchor']])!='different')
        counts['archive_paths']+=1;counts['paths_all_source_records_match']+=bool(results and all(x['normalized_record_match'] for x in results))
        counts['directional_chain_candidates']+=chain_ok
        # Anchor recovered from an actual source record, not from arbitrary substrings.
        if chain_ok and same_family and r['scope']=='original_anchor':
            anchors[cur['family']].update(results[-1]['actual_compatible_parent_ids'])
        edge_review.append({'membership_id':'et11:membership:'+rid,'archived_path_row':i,'edges':results,
                           'all_records_match_normalized_or_exact':bool(results and all(x['normalized_record_match'] for x in results)),
                           'directional_chain_candidate':chain_ok,'scientific_label':None})
    write(out/'etymdb_archived_path_recheck.jsonl',edge_review)
    membership=[];known=C.defaultdict(set)
    for rid,r in sorted(source_rows.items(),key=lambda x:int(x[0])):
        key=(r['language'],loose(r['word']))
        ids=heads[key];exact_ids=[x for x in ids if exact(values[x][1])==exact(r['word'])]
        counts['source_rows']+=1;counts['source_rows_with_exact_head']+=bool(exact_ids);counts['source_rows_with_normalized_head']+=bool(ids)
        if rid in active:known[r['family']].add((r['language'],exact(r['word'])))
        membership.append({'membership_id':'et11:membership:'+rid,'source_active':rid in active,
                           'source_heads':[{'lexeme_id':x,'language':values[x][0],'word':values[x][1],'gloss':values[x][2],'values_row':values[x][3],
                                          'exact_word':x in exact_ids} for x in ids],
                           'modern_sense_confirmed':False,'scientific_label':None})
    write(out/'etymdb_headword_recheck.jsonl',membership)
    # Exhaustive reachability on the stated graph, restricted only to attested anchor families.
    # Every encountered node is visited once per family; all control-language words exported.
    # The first discovered source path is a discovery locator, not a proof of all paths.
    candidate_counts=C.Counter();new=0
    with (out/'etymdb_reachable_candidates.jsonl').open('w',encoding='utf-8',newline='\n') as f:
        for fam,aa in sorted(anchors.items()):
            prev={a:None for a in sorted(aa)}
            q=C.deque(sorted(aa))
            while q:
                p=q.popleft()
                for ch,line,typ in reverse.get(p,()):
                    if ch not in prev:
                        prev[ch]=(p,line,typ);q.append(ch)
            candidate_counts['reachable_nodes_all_languages']+=len(prev)
            for x in sorted(prev):
                lang,word,gloss,line=values[x]
                if lang not in CONTROL:continue
                chain=[];y=x
                while prev[y] is not None:
                    p,e,t=prev[y];chain.append({'child':y,'parent':p,'relation_line':e,'relation_type':t});y=p
                existing=(lang,exact(word)) in known[fam]
                new+=not existing;candidate_counts['control_language_nodes']+=1
                entry={'family':fam,'source_lexeme_id':x,'language':lang,'word':word,'gloss':gloss,'value_line':line,'anchor_id':y,
                       'discovery_path':chain,'existing_working_spelling':existing,'status':'candidate_only_requires_independent_sense_form_model_review'}
                f.write(json.dumps(entry,ensure_ascii=False,sort_keys=True)+'\n')
    write(out/'etymdb_source_anomalies.jsonl',source_anomalies)
    report={'source':'EtymDB 2.1','source_repo':'https://github.com/clefourrier/EtymDB','source_commit':VERSION,
            'data_license':'CC-BY-SA-4.0','dependency_group':'wiktionary-derived',
            'file_sha256':manifest,'prior_zip_sha256':'0bff78b67a7405b77f49ebef85f00d2c75dec7639e022d5921ac847fa9fc5d04',
            'prior_zip_bytes_recovered':False,'counts':dict(counts),'families_with_recovered_source_anchors':len(anchors),
            'anchor_ids_by_family':{f:sorted(a) for f,a in sorted(anchors.items())},'candidate_counts':dict(candidate_counts),
            'reachable_control_language_nodes_not_existing_working_spelling':new,
            'scientific_labels_changed':0,'coverage_limit':'Pinned EtymDB source graph; only families with a recovered archived original anchor; no inference that absence means nonmembership or that reachability means membership.'}
    summary(out/'etymdb_source_report.json',report);print(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();main(a.raw,a.source,a.output)
