"""Reproduce the exact archival residual and apply noncanonical next-action overlays."""
import gzip, hashlib, json, sys, zipfile
from collections import Counter, defaultdict
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def need(x, why):
    if not x: raise ValueError(why)
def encode(xs): return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in xs).encode()
def key(k):
    need(len(k)==3 and len(k[2])==5, 'nonexact key')
    return k[0], k[1], tuple(k[2])

archive,bundle,out=map(Path,sys.argv[1:])
need(sha(archive.read_bytes())=='85f9bfb4a0e7180c2e6cfd1daf3b543bf8326b39923f526ed79e30e7c0c649e7','wrong V181 archive')
raw=json.loads(bundle.read_bytes())
EXPECTED = {'d86': '5672f9ec2f27969ba6a2b22a9184f12d6ff91c51edff7d101587e06f1b89bb50', 'd116': '62dac66b2cdd8b3121083cb54351f5583449b415ac140098dca286c0077ea613', 'd120': '37d66ace0dd6db65786de63ae1b1e19b7155222afddc5751b5a67cda117e5426', 'd121': 'c4e1d9688ddc7482f36992202c4e35bb0e96dc16b957ebdf8ba3563bdbab6422', 'd122': '19c1fa2eaad42c4cfb1ecc2eb0d25775cba567237538eb7f659981a20cdebe76', 'd122r': '121ed35fc1422e9ca8f977a4f0f40ddb1eb93f187da39784d51500214bd27912', 'd125': '0f5b2f5ce6ab4e1dda0e6798de7e4bc81c547481eac7628e672d414d96c9d6d1', 'd126': 'cde93277271657739e1bb9227f91804ebcb613a40cfc7e3b39d79b206d80e3a3', 'd127': '4a0adc46778832ebc634fefb08ea1a1a20d7141a24014fc0d219bb6a8f19b146', 'd128': '69c5bceaf4c012da9342f333f8bd32cd5a55a0157e3ec9fbdb83fe27761a9792', 'd138': '4e864b9e8d8a6b617fe30a11d783ab705a7a72ccf0b0f7f2e43925346077f64d', 'd139': '4e156b32bc02f2f9d61fe954f747bb76186d122a80104a3c37fc38a9d812c2d8', 'd140': '2e089190f47952bada615e5e275e89a011ba839852c850228862fc852f95e586'}
need(set(raw)==set(EXPECTED) and all(sha(raw[k].encode())==v for k,v in EXPECTED.items()),'evidence bundle SHA mismatch')
def get(n): return json.loads(raw[n])
need(sha(raw['d120'].encode())=='37d66ace0dd6db65786de63ae1b1e19b7155222afddc5751b5a67cda117e5426','wrong D120')
need(sha(raw['d86'].encode())=='5672f9ec2f27969ba6a2b22a9184f12d6ff91c51edff7d101587e06f1b89bb50','wrong D86')
need(sha(raw['d122'].encode())=='19c1fa2eaad42c4cfb1ecc2eb0d25775cba567237538eb7f659981a20cdebe76','wrong D122 extension')
with zipfile.ZipFile(archive) as z: gz=z.read('v181/remaining.jsonl.gz')
need(sha(gz)==get('d120')['pins']['checkpoint'],'wrong queue')
records=[json.loads(line) for line in gzip.decompress(gz).splitlines()]
scope=lambda x:key((x['family'],x['census_key'],x['slot']['source']))
rawkeys={scope(x) for x in records}
old={key(x['scope_key']):x for x in get('d120')['records']}
dec=[json.loads(l) for l in raw['d122'].splitlines()]
removed={key((x['family'],x['census_key'],x['source'])) for x in dec}
need(len(rawkeys)==len(records)==551 and len(old)==48 and len(removed)==2 and removed<=old.keys()<=rawkeys,'scope counts')
current=old.keys()-removed
rest=[x for x in records if scope(x) in current]
physical_sha=sha(encode(rest))
need(physical_sha==get('d122r')['residual_jsonl_sha256'],'D122 byte checkpoint mismatch')
bylang=Counter(x['language'] for x in rest)
need(dict(bylang)==get('d122r')['residual_by_language'],'language counts')
authority={}
for x in get('d86'):
    for k0 in x['exact_keys']:
        k=key(k0)
        need(k not in authority,'overlapping authority groups')
        authority[k]=x['dependency_batch']
updates={}
def add(k0, gate, anchor):
    k=key(k0)
    need(k in current,'orphan evidence overlay')
    a=updates.setdefault(k,{'gate':gate,'evidence':[]})
    a['gate']=gate
    if anchor not in a['evidence']: a['evidence'].append(anchor)
add(get('d116')['scope_key'],'resolve_exact_textile_gloss_and_donor_from_original_tariff','D116/117')
for x in get('d121')['findings']:
    gate = 'seek_only_new_exact_independent_attestation' if x['status']=='exact_independent_attestation_unverified' else (
           'resolve_source_gloss_conflict_without_automated_rewrite' if x['status']=='confirmed_archive_source_editorial_issue' else 'registry_check_keep_homograph_guard')
    add(x['scope_key'],gate,'D121')
for x in get('d125')['research_annotations']: add(x['scope_key'],'resolve_exact_archived_gloss_without_automated_rewrite','D125')
add(get('d126')['archived_scope'],'resolve_source_taxonomy_label_before_binding','D126')
add(get('d127')['archive_scope'],'verify_exact_root_form_rejection_proposal','D127')
for x in get('d128')['gates']:
    add(x['record'][0],'verify_exact_root_form_rejection_proposal' if x['type']=='root_form_rejection_proposal' else 'registry_authority_new_evidence_only','D128')
r=get('d138')
m=[k for k in current if list(k[2][1:3])==r['archived_identity'] and k[0]=='et11:family:liber' and k[2][4].startswith('en-illiberal-en-adj-')]
need(len(m)==1,'D138 cannot be uniquely joined')
add(m[0],'seek_only_new_exact_independent_attestation','D138')
add(get('d139')['scope_key'],'registry_check_keep_competing_formation_paths','D139')
for x in get('d140')['exact_reviews']:
    gate={'exact_sense_ambiguous_between_readings':'resolve_exact_sense_before_registry',
         'textile_attested_toponym_hypothesis_unproven':'resolve_exact_textile_gloss_and_donor_from_original_tariff',
         'documentary_base_with_separate_registry_gate':'registry_check_keep_independent_nautical_branch'}[x['disposition']]
    add(x['scope_key'],gate,'D140')
groups=defaultdict(list)
remaining=[]
for x in rest:
    k=scope(x); item=old[k]
    overlay=updates.get(k,{'gate':item['next_action'],'evidence':[]})
    a=authority.get(k)
    if a and overlay['gate']!='resolve_exact_sense_before_registry': groups[a].append(k)
    remaining.append({'scope_key':k,'language':x['language'],'reference':x['reference'],
        'prior_route':item['route'],'next_gate':overlay['gate'],'evidence':overlay['evidence'],
        'pending_registry_dependency':a,'counted_as_resolved':False,
        'frequency_hints_unchanged':item['frequency_hints']})
need(len(remaining)==46 and len(updates)==16 and len(set(k for group in groups.values() for k in group))==sum(map(len,groups.values())),'overlay count/overlap')
out.mkdir(exist_ok=False)
(out/'residual-worklist.jsonl').write_bytes(encode(remaining))
pins={k:sha(v.encode()) for k,v in sorted(raw.items())}
p={'schema':'stage643-d141-evidence-routed-residual/1','pins':pins,'old_worklist':48,
   'already_documented_before_this_overlay':505,'prior_documented_keys_removed_from_older_worklist':sorted(removed),
   'physical_residual_sha256':physical_sha,'remaining':46,'by_language':dict(bylang),
   'exact_evidence_gate_updates':len(updates),'next_gate_counts':dict(sorted(Counter(r['next_gate'] for r in remaining).items())),
   'registry_groups':[dict(dependency=k,scopes=len(v)) for k,v in sorted(groups.items(),key=lambda z:(-len(z[1]),z[0]))],
   'registry_group_exact_keys':dict(sorted(groups.items())),'worklist_sha256':sha((out/'residual-worklist.jsonl').read_bytes()),
   'canonical_changes':False,'new_acceptance':0,'frequency_writes':0,'rank_writes':0}
(out/'receipt.json').write_text(json.dumps(p,indent=2,sort_keys=True)+'\n')
