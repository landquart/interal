#!/usr/bin/env python3
"""Development-only diagnostic of immutable V5 retrieval. No label is a search seed."""
import collections, gzip, hashlib, json, pathlib, sys, unicodedata, zipfile
ref,legacy,out=map(pathlib.Path,sys.argv[1:4])
out.mkdir(parents=True,exist_ok=True)
def require(x,m):
    if not x: raise ValueError(m)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(s): return unicodedata.normalize('NFC',s)
def fold(s): return nfc(s).casefold()
def write(n,x): (out/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def rows(z,p): return [json.loads(x) for x in z.read(p).splitlines() if x.strip()]
require(sha(ref)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','reference pin')
require(sha(legacy)=='0a69b6f6fb2e42d68cade5ec363f6b1eb2779084db8f7ca17435b437aa0793de','V5 artifact pin')
with zipfile.ZipFile(ref) as z:
    p='projections/development/'
    ledger=json.loads(z.read(p+'SHA256SUMS.json'))
    for f,h in ledger.items(): require(hashlib.sha256(z.read(p+f)).hexdigest()==h,'reference ledger '+f)
    def table(n):
        rr=rows(z,p+n+'.jsonl'); d={x['id']:x for x in rr}; require(len(d)==len(rr),'duplicate '+n);return d
    fam,lex,sense=map(table,('families','lexemes','senses'))
    rr=rows(z,p+'effective_memberships.jsonl')
    require(len({x['id'] for x in rr})==len(rr),'duplicate memberships')
    records=[]
    for m in rr:
        l=lex[m['lexeme_id']]; s=sense[m['sense_id']]
        require(s['lexeme_id']==l['id'],'identity mismatch')
        f=fam.get(m['family_id'])
        records.append(dict(id=m['id'],family=m['family_id'],query=f['element_id'] if f else None,
                            language=l['language'],word=nfc(l['lemma_candidate']),lexeme=l['id'],sense=s['id']))
with zipfile.ZipFile(legacy) as z:
    names=z.namelist()
    def entry(n):
        matches=[x for x in names if x.rsplit('/',1)[-1]==n];require(len(matches)==1,'artifact file '+n);return matches[0]
    receipt=json.loads(z.read(entry('receipt.json')))
    require(receipt['source_tree']=='c7f59a4d41919e65838f8f2ecce4fe08a6d7786f','source tree')
    require(receipt['new_memberships']==0,'unexpected membership')
    routes=collections.defaultdict(list); aliases=collections.defaultdict(set)
    for x in json.loads(z.read(entry('family-routes.json'))):
        for t in x['targets']:
            aliases[t['q']].add(x['family'])
            routes[t['q'],x['language']].append((x['family'],x.get('member_count',0)))
    # Only use reference spellings AFTER routes have been independently generated.
    target={(r['language'],fold(r['word'])) for r in records if r['query']}
    matches=collections.defaultdict(list); rowcount=routecount=0
    with z.open(entry('legacy-routes.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for line in stream:
            x=json.loads(line); rowcount+=1;routecount+=len(x['query_ids'])
            w=nfc(x['record']['word']); k=x['language'],fold(w)
            if k not in target: continue
            matches[k].append(dict(word=w,family=x['family'],bucket=x['bucket'],slot=x['slot'],queries=x['query_ids'],status=x.get('source_status')))
    require(routecount==receipt['query_routes'],'route census')
    require(rowcount<=receipt['member_records'],'member census')
states=collections.Counter(); bylang=collections.defaultdict(collections.Counter); byfamily=collections.defaultdict(collections.Counter)
with (out/'development-v5-diagnostics.jsonl').open('w',encoding='utf8') as f:
    for r in records:
        q,l,w=r['query'],r['language'],r['word']
        hits=matches[l,fold(w)] if q else []
        local=[x for x in hits if q in x['queries']]
        exact=[x for x in local if x['word']==w]
        if not q: state='unregistered_scope'
        elif exact: state='family_exact'
        elif local: state='family_casefold_only'
        elif hits: state='spelling_routed_elsewhere'
        elif not aliases[q]: state='no_legacy_alias_target'
        elif not any(n for _,n in routes[q,l]): state='no_legacy_members_in_language'
        else: state='not_in_routed_legacy_members'
        states[state]+=1;bylang[l][state]+=1;byfamily[str(r['family'])][state]+=1
        f.write(json.dumps({**r,'state':state,'hits':hits},ensure_ascii=False,sort_keys=True)+'\n')
scoped=sum(v for k,v in states.items() if k!='unregistered_scope')
require(scoped==7108,'unexpected development family denominator')
write('receipt.json',dict(schema='retrieval-opt-development-v5/1',reference_sha256=sha(ref),legacy_sha256=sha(legacy),split='development',control_opened=False,states=dict(states),scoped=scoped,exact_coverage=states['family_exact']/scoped,baseline_v2_exact_count=931,baseline_v2_row_overlap=None,by_language=bylang,by_family=byfamily,source_member_rows=rowcount,source_query_routes=routecount,new_memberships=0,production_changed=False,stage64_complete=False,limitations=['V5 retrieval is not evidence of membership.','Without the prior row-level v2 overlay, incremental recovery and the exact missing-row intersection cannot be calculated from aggregate counts.','A routed-elsewhere match is a diagnostic, not proof of etymological linkage.']))
print(json.dumps(dict(states),ensure_ascii=False))
