import gzip,json,hashlib,sqlite3
from pathlib import Path
w=Path('/tmp/next643');F=w/'b66'; b=w/'b65'
c=sqlite3.connect(next(b.glob('build1.*/index.sqlite')).resolve().as_uri()+'?immutable=1',uri=True)
s=json.loads((w/'residual-map/scan.json').read_text())
D={}
for x in map(json.loads,gzip.open(b/'remaining.jsonl.gz','rt')):
 ref=x['reference']
 if ref not in ('detainer\tnoun','inspectability\tnoun'):continue
 k=x['census_key']+':'+str(x['source'][2]);z=s['children'][k]
 assert (z['edition'],z['line'],z['slot'],z['raw_sha256'],z['source_sense_id'])==tuple(x['source'])
 if ref.startswith('detainer'):
  m=(w/'b61/input.json');old=json.loads(m.read_text())[k]
  assert old['source']==x['source'] and old['source_equation']==z['etymology'].splitlines()[-1]
  assert 'who detains' in z['glosses'][0]
  args=('et11:family:ten','detain','11756','tain','-er:agent','ten:en:native-suffix:agent:-er','From detain + -er (agent noun suffix).','https://1828.mshaffer.com/d/word/detainer','Historic Webster distinguishes the exact agent from the separately documented legal homonym. The typed spelling comparison remains unchanged because the rank record does not discriminate its two historical source slots.')
 else:
  args=('et11:family:spec','inspect','10964','spect','-ability:possibility','spec:en:native-suffix:possibility:-ability','From inspect + -ability.','https://developer.apple.com/documentation/safari-developer-tools/enabling-inspecting-content-in-your-apps','The term has an attested quality-of-being-inspectable technical use. The independent affordance suffix follows the documented -spect root shape. The sole exact typed comparison is preserved in provenance and removed from the earlier broad prefix model, not introduced as a new frequency or confirmed member.')
 fam,head,mid,root,suf,new,eq,url,reason=args
 p,model=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m=json.loads(p)
 assert (m['word'],m['family'],eq)==(head,fam,z['etymology'].splitlines()[-1]) and head.endswith(root) and z['glosses']==x['slot']['glosses']
 D[ref]=dict(census_key=x['census_key'],source=x['source'],scope_gloss=z['glosses'],source_equation=eq,recorded_model=model,formation_model_key=new,model_status='external_only_formation_defined_not_admitted',retains_agentive_suffix_after_root=True,first_formative=suf,eligible_for_new_rank_only_after_separate_membership_and_frequency_validation=True,documentary_url=url,word_class_note=reason,earlier_scope='et11:membership:'+mid,root_variant=root)
assert len(D)==2
(F/'input.json').write_text(json.dumps(D,ensure_ascii=False,sort_keys=True)+'\n')
