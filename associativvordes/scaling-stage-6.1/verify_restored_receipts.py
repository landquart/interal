#!/usr/bin/env python3
"""Validate published local run receipts and code hashes; this is not raw-byte CI replay."""
import hashlib,json
from pathlib import Path
p=Path(__file__).parent
def read(n):return json.loads((p/n).read_text())
def sha(n):return hashlib.sha256((p/n).read_bytes()).hexdigest()
r=read('restored-source-receipt.json');w=r['wiki'];g=r['glemm'];s=read('wiki-search-receipt.json')
assert sha('wiktextract_index.py')==w['codeSHA256']
assert sha('glemm_join.py')==g['codeSHA256']
assert sha('wiki_derived_search.py')==s['codeSHA256']
assert w['physicalRows']==w['controlSourceRecords']+w['otherOrRedirect']==2737018
assert sum(v[0] for v in w['byLanguage'].values())==725193
assert sum(v[1] for v in w['byLanguage'].values())==898661
assert sum(v[4] for v in w['byLanguage'].values())==s['nativeDerivedSlots']==77251
assert g['rawRows']==2802615 and g['candidateLinks']==134931
assert all(sum(r['coverage'][l][i] for l in ('en','de','fr','es','it','ru'))==v for i,v in enumerate(r['coverage']['total']))
assert r['coverage']['total']==[9442,4413,6190,3302,7301,58,7302]
assert r['coverage']['total'][1]+r['coverage']['total'][2]-r['coverage']['total'][3]==r['coverage']['total'][4]
assert all(sum(s['byLanguage'][l][i] for l in ('en','de','fr','es','it','ru'))==v for i,v in enumerate(s['byLanguage']['total']))
assert s['byLanguage']['total']==[5992,4424,4631,4644,4644,144254,31352]
assert s['wikiIndexSHA256']==w['databaseSHA256']
assert r['stage61Complete'] is False and r['nextStage62Ready'] is False
assert r['confirmedMemberships']==s['membershipClaims']==0 and s['independentQuality'] is None
print('Stage 6.1 restored-source code and receipt checks passed; raw archives not replayed by this check.')
