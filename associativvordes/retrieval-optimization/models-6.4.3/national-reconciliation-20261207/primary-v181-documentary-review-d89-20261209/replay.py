#!/usr/bin/env python3
"""Verify D89 additions against the exact D86 frontier and D88 predecessor."""
import gzip,hashlib,json,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
locks={'d88.json':'0c32739ad90d131b509d44b4eb80d2382656b063a3a49a97926db8621ae81a63',
       'frontier.gz':'c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e'}
def hashed(b): return hashlib.sha256(b).hexdigest()
for name,sha in locks.items():
    if hashed((src/name).read_bytes())!=sha: raise ValueError(f'wrong input {name}')
def key(x): return x['family'],x['census_key'],tuple(x['source'])
def compact(obj): return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def invariant(scope): return {k:scope[k] for k in ('family','census_key','source','reference','language')}
f=json.loads(gzip.decompress((src/'frontier.gz').read_bytes()))
if len(f)!=52 or len({key(r) for r in f})!=52: raise ValueError('invalid frontier')
st,=[r for r in f if r['source'][1:3]==[44482,0]]
de,=[r for r in f if r['source'][1:3]==[9402983,0]]
prev,=[p for p in json.loads((src/'d88.json').read_text()) if p['dependency']=='en_st_stabulum']
if prev['first_significant_formative']!='-bulum' or prev['model_reference'] is not None: raise ValueError('predecessor state')
eq,=[r for r in prev['scopes'] if key(r)==key(st)]
if eq['independent_usage_status']!='archived_only': raise ValueError('unexpected prior status')
base={'canonical_changes':False,'counted_resolution':False,'frequency_transferred':False,'model_reference':None}
result=[
 dict(base,scope=invariant(st),archived_glosses=eq['archived_glosses'],first_formative='-bulum',
  attestation='independent_exact_verbal_ing_form',status='held_missing_registry_authority',
  evidence=[
   {'url':'https://www.scribd.com/document/593136786/Bowra-Cecil-Maurice-Homer#:~:text=unstabling%20horses',
    'work':'C. M. Bowra, Homer, Duckworth 1972, ch. 2 Oral Composition, printed p. 14',
    'effect':'The original author couples stabling with unstabling horses, with horses as the object. This antedates Wheeler and is not the stative adjective.'},
   {'url':'https://books.google.com/books?id=j7tfAAAAMAAJ','effect':'Independent edition metadata only; not a second attestation.'},
   {'url':'https://www.dumfriesshow.co.uk/wp-content/uploads/2022/05/DFS-LOCK-SCHEDULE.pdf#page=66',
    'work':'Dumfries Agricultural Society 2022 show schedule, general regulations, item 23, printed p. 66',
    'effect':'Independent non-literary use of the verbal action noun for removing stock; corroborates the exact meaning.'},
   {'url':'https://euix.itch.io/unstabled','effect':'Primary modern playful verbal use, not the basis for ordinary lexical attestation.'}
  ],
  rejected_scope='Passive or stative unstabled without an identifiable action of removing animals does not establish this verb.',
  remaining_gate='The D88 stabulum dependency now has independent usage evidence on all eight exact keys. Registry/model integration remains unproven and the archived Wheeler citation itself was not recovered.'),
 dict(base,scope=invariant(de),archived_glosses=['absolute payment'],status='held_uncited_source_lineage',
  evidence=[
   {'url':'https://en.wiktionary.org/w/index.php?oldid=76817424&title=Absolutzahlung','effect':'The 2023 headword and payment gloss appear without source or usage.'},
   {'url':'https://en.wiktionary.org/w/index.php?diff=prev&oldid=76825956&title=Absolutzahlung','effect':'Later revision adds decomposition and declension, not independent documentation.'},
   {'url':'https://erosophia.eu/en/german-english-dictionary/absolutzahlung/','effect':'Wiktionary derivative, not independent.'},
   {'url':'https://plainspell.com/de/durchsuchen/a/10','effect':'Wiktionary-derived inventory, not independent.'},
   {'url':'https://pubmed.ncbi.nlm.nih.gov/5974736/','effect':'The native title uses Absolutzählung, meaning absolute count, not the payment compound.'}
  ],
  remaining_gate='Require independently dated exact payment-compound usage; no exclusion based on search failure alone.')
]
dst.mkdir()
data=compact(result)
(dst/'evidence.json').write_bytes(data)
(dst/'receipt.json').write_bytes(compact(dict(schema='interal-v181-d89/1',input_locks=locks,
    evidence_sha256=hashed(data),exact_scopes=2,remaining=52,documented=499,new_bindings=0,
    stabulum_independent_usage_scopes=8,stabulum_registry_model=None,canonical_changes=False)))
