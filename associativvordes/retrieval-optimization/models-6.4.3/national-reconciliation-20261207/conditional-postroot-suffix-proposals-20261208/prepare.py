"""Generate exact documentary proposals, without making candidate admissions."""
import gzip,json,hashlib,sqlite3
from pathlib import Path
C=sqlite3.connect(next(Path('b60').glob('build1.*/index.sqlite')).resolve().as_uri()+'?immutable=1',uri=True)
S=json.loads(Path('residual-map/scan.json').read_text())
U=json.loads(Path('residual-map/final-45-original-usage.json').read_text())
D={z.split('\t',1)[0]:z.split('\t') for z in Path('b61/plan.tsv').read_text().splitlines()}
R={}
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
for x in map(json.loads,gzip.open('b60/remaining.jsonl.gz')):
 w=x['reference'].split('\t')[0]
 if w not in D:continue
 _,family,head,mid,root,suffix,role,eq,url,reason=D[w]
 key=x['census_key']+':'+str(x['source'][2]);s=S['children'][key]
 assert x['family']=='et11:family:'+family and x['reference']==w+'\tnoun' and head.endswith(root) and w==head+suffix[1:]
 assert s['etymology'].splitlines()[-1]==eq and s['glosses']==x['slot']['glosses'] and (s['edition'],s['line'],s['slot'],s['raw_sha256'],s['source_sense_id'])==tuple(x['source'])
 [p]=[p for p in S['parents'][head] if p['pos']=='verb']
 m,b=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m=json.loads(m); assert m['family']==x['family'] and m['word']==head
 U0=U[key]
 assert U0['source']==x['source'] and U0['glosses']==s['glosses']
 examples=[{'reference':v['ref'],'hash':hashlib.sha256(v['text'].encode()).hexdigest()} for v in U0['examples'] if v.get('ref') and v.get('text')]
 R[key]=dict(census_key=x['census_key'],source=x['source'],family=x['family'],reference=x['reference'],source_gloss=s['glosses'],source_equation=eq,immediate_boundary=dict(earlier_head=head,root_variant=root,suffix=suffix,semantic_role=role,other_affixes_not_erased=True),source_attestations=dict(url=url,sense_statement=reason,prior_archived_examples=examples),earlier_member=dict(scope='et11:membership:'+mid,its_gloss=m['gloss'],model=b,first_component=m['documented_first_component'],member_sha256=dig(m),article_line=p['line'],article_sha256=p['raw_sha256']),classification='documented_suffix_candidate_requires_exact_new_model_adjudication',admission=False,ranking_changed=False,frequency_changed=False)
assert len(R)==4
Path('b61/input.json').write_text(json.dumps(R,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
