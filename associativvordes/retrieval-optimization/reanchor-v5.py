#!/usr/bin/env python3
"""Generate new V5 aliases solely from exact native ancestor routes; audit development afterward."""
import collections as C,csv,gzip,hashlib,io,json,pathlib,sys,unicodedata as U,zipfile
mode=sys.argv[1]
src,native,dictzip,seeds,out=map(pathlib.Path,sys.argv[2:7])
PIN='fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518'
NPIN='cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220'
DPIN='789b4a5e07a8b49cb0bf1e028d1221a6ad54286a5738b517de576d131802f431'
LANG={'en','de','fr','es','it','ru'}
def require(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def entry(z,n):
    ns=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];require(len(ns)==1,'entry '+n);return ns[0]
require(sha(src)==PIN and sha(native)==NPIN and sha(dictzip)==DPIN,'locked inputs')
out.mkdir(parents=True,exist_ok=True)
if mode=='seeds':
    data=json.loads(seeds.read_text());old={tuple(x[:4]) for x in data['seeds']}
    ancestors=C.defaultdict(set)
    with zipfile.ZipFile(native) as z:
        receipt=json.loads(z.read(entry(z,'receipt.json')));dev=set(receipt['query_stats'])
        with z.open(entry(z,'graph-routes.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
            for b in stream:
                x=json.loads(b)
                if x['channel']=='native_ancestor_upstream' and 'edge' in x:
                    c,p,j,k,r=x['edge']
                    ancestors[p].add((x['query'],j,k,c,r))
    new=set()
    with zipfile.ZipFile(src) as z:
        name=entry(z,'etymdb_values.csv');raw=z.read(name)
        require(hashlib.sha256(raw).hexdigest()=='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','native values pin')
        for line,row in enumerate(csv.reader(io.StringIO(raw.decode('utf8')),delimiter='\t',quoting=csv.QUOTE_NONE),1):
            ident=int(row[0]);l,w=row[1],row[3]
            if not w or ident not in ancestors:continue
            for q,j,k,c,r in ancestors[ident]:
                ch='native_upstream_alias'
                if (q,ch,l,w) in old:continue
                new.add((q,ch,l,w,js(dict(source='EtymDB',node=ident,line=line,edge=j,kind=k,child=c,raw_parent=r))))
    # Remove exact duplicate query/language/form seeds already queried, independent of channel.
    previous={(q,l,w) for q,ch,l,w,p in data['seeds']}
    new=sorted(x for x in new if (x[0],x[2],x[3]) not in previous)
    result={'schema':'stage64-v5-native-ancestor-seeds/1','source_db_sha256':PIN,'queries':[x for x in data['queries'] if x[0] in dev],'seeds':new,'source_experiment_sha256':NPIN}
    (out/'reanchor-seeds.json').write_text(js(result)+'\n')
    print('REANCHOR_SEEDS',len(new),'distinct_ancestors',len(ancestors),flush=True)
elif mode=='audit':
    # The V5 proposal generation is complete before reading reference-derived diagnostics.
    legacy=out/'legacy';route=json.loads((legacy/'receipt.json').read_text())
    require(route['source_tree']=='c7f59a4d41919e65838f8f2ecce4fe08a6d7786f' and route['new_memberships']==0,'V5 lock')
    with zipfile.ZipFile(dictzip) as z:
        rr=[json.loads(b) for b in z.read(entry(z,'development-dictionary-rows.jsonl')).splitlines()]
    require(len(rr)==7108,'development census')
    mapping=json.loads((out.parent/'family-query-map.json').read_text())
    wanted=C.defaultdict(list)
    for r in rr:wanted[mapping[r['family']],r['language'],r['word']].append(r['id'])
    hits=C.defaultdict(list);pairs=set();n=0
    with gzip.open(legacy/'legacy-routes.jsonl.gz','rt',encoding='utf8') as f:
        for b in f:
            x=json.loads(b);n+=1
            w=U.normalize('NFC',x['record']['word']);l=x['language']
            for q in x['query_ids']:
                pairs.add((q,l,w))
                for i in wanted.get((q,l,w),()):
                    hits[i].append(dict(family=x['family'],bucket=x['bucket'],slot=x['slot'],source_status=x.get('source_status')))
    states=C.Counter();langs=C.defaultdict(C.Counter)
    # Independent global carrier diagnosis, not a query seed: original source spellings only.
    missing={(r['language'],r['word']) for r in rr if not r['union_channels'] and r['id'] not in hits}
    carrier=set();foldcarrier=set();missingfold={(l,w.casefold()) for l,w in missing}
    with zipfile.ZipFile(src) as z:
        raw=z.read(entry(z,'etymdb_values.csv'))
        require(hashlib.sha256(raw).hexdigest()=='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','native values')
        for row in csv.reader(io.StringIO(raw.decode('utf8')),delimiter='\t',quoting=csv.QUOTE_NONE):
            l,w=row[1],U.normalize('NFC',row[3])
            if (l,w) in missing:carrier.add((l,w))
            if (l,w.casefold()) in missingfold:foldcarrier.add((l,w.casefold()))
    with (out/'development-reanchor-rows.jsonl').open('w',encoding='utf8') as f:
        for r in rr:
            l,w=r['language'],r['word'];old=bool(r['union_channels']);new=hits.get(r['id'],[])
            if old:state='previously_found'
            elif new:state='new_v5_ancestor_route'
            elif r['dictionary_exact_carrier'] or (l,w) in carrier:state='source_carrier_but_no_family_route'
            elif (l,w.casefold()) in foldcarrier:state='native_casefold_carrier_only'
            else:state='no_exact_carrier_in_checked_sources'
            states[state]+=1;langs[l][state]+=1;langs[l]['records']+=1
            f.write(js(dict(**r,reanchor_hits=new,remaining_class=state,etymdb_exact_carrier=(l,w) in carrier if not old and not new else None))+'\n')
    union=states['previously_found']+states['new_v5_ancestor_route']
    receipt=dict(schema='retrieval-opt-development-reanchor/1',split='development',control_opened=False,states=dict(states),by_language=langs,union_exact=union,union_coverage=union/7108,legacy_source_member_rows=n,distinct_candidate_pairs=len(pairs),legacy_receipt=route,baseline_v2_exact_count=931,baseline_v2_row_overlap=None,baseline_union_bounds=[max(931,union),min(7108,union+931)],new_memberships=0,production_changed=False,stage64_complete=False,limitations=['No source absence conclusion for missing GLeMM or other source editions.','Exact spellings do not prove lexical sense or membership.'])
    (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print('REANCHOR_RESULT',js({k:receipt[k] for k in ('states','by_language','union_exact','union_coverage','distinct_candidate_pairs','baseline_union_bounds')}),flush=True)
else:raise ValueError('mode')
