from pathlib import Path
import gzip,hashlib,json,re
a=Path('b71');b=Path('b72')
d=json.loads((b/'source.json').read_text())
q=[x for x in map(json.loads,gzip.open(a/'remaining.jsonl.gz','rt')) if x['census_key']==d['census_key']]
[x]=q; s=x['source']; assert s[4]==d['source_sense_id'] and x['reference']=='retrodict\tverb'
H=lambda x: hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
v=dict(d,source=s,reference=x['reference'],family=x['family'],source_gloss=x['slot']['glosses'],source_slot_sha256=H(x['slot']),disposition='remain_open',admission=False,ranking_changed=False,frequency_changed=False)
(b/'input.json').write_text(json.dumps({x['census_key']+':'+str(s[2]):v},ensure_ascii=False,sort_keys=True,indent=2)+'\n')
py=Path('b70/apply.py').read_text().replace('unresolved_evidence_ledger','retrodict_donor_conflict')
py=re.sub(r"BASE='[^']+'","BASE='"+json.loads((a/'replay.json').read_text())['output_sha256']+"'",py)
i=py.index('def validate_boundary');j=py.index('def build')
py=py[:i]+'''def validate_boundary(d):
 n=d['earlier_noun'];v=d['chronological_branch']
 return d['disposition']=='remain_open' and n['year']==1895 and n['printed_page']==311 and n['scan_page']==331 and n['url'].startswith('https://archive.org/') and 'back-formation from retrodiction' in v['finding'] and not any(d[k] for k in ('admission','ranking_changed','frequency_changed'))

'''+py[j:]
(b/'apply.py').write_text(py.replace('len(a)==len(D)==5','len(a)==len(D)==1'))
