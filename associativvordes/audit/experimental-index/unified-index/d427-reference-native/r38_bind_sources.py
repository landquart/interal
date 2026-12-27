"""Generate small author/edge receipts; no dictionary definitions, corpora or full raw datasets exported."""
from pathlib import Path
import json,hashlib
H=Path('.')
def load(p):return json.loads((H/p).read_text())
g=load('r38-glemm-candidates.local.json');u=load('r38-uder-data.local.json');fs=load('r38-vote-addresses.local.json');r32=load('r32-scope-inputs.local.json')
wanted={('ru','вотировать','вотирование'),('ru','вотировать','вотировка'),('de','märtyrer','märtyrertod'),('de','märtyrer','märtyrerakte')}
gr=[r for r in g['prospects'] if (r['lang'],r['seed'],r['related']) in wanted]
ur={k:{'lang':v['lang'],'sha':v['sha'],'license':v['license'],'nodes':v['nodes'],'parent_links':v['parent_links'],'pilot_edges':len(v['hits']),'new_relative_pilot':sum(x['beyond_morphynet_and_glemm'] for x in v['hits']),'selected':[x for x in v['hits'] if (x['parent'].lower(),x['child'].lower()) in {('вотировать','вотирование'),('вотум','вотивный'),('тировать','вотировать'),('votum','sondervotum'),('votar','revotar'),('вотировать','вотировка'),('märtyrer','märtyrerin')}]} for k,v in u.items()}
cl={};ptr={}
for k in ('iecor','ids','wold'):
 d=load('r38-sources.private/'+k+'-extract.local.json');cl[k]={q:d[q] for q in ('repo','rev','files')};cl[k].update(form_count=len(d['forms']),cognate_count=len(d['cognates']))
 cc={r['Form_ID']:r['Cognateset_ID'] for r in d['cognates']}
 for r in d['forms']:
  subject=d['selected_concepts'][r['Parameter_ID']];language=d['selected_languages'][r['Language_ID']];key=subject.lower().removeprefix('the ').removeprefix('to ')
  if key not in ('sell','head','hunt','school','threaten','because','cause'):continue
  if k=='ids' and language=='Ancient Greek':continue
  if k=='ids' and key not in ('sell','school','threaten'):continue
  if k=='iecor' and key not in ('head','hunt'):continue
  ptr.setdefault(k,[]).append({'id':r['ID'],'language':language,'concept':key,'form':r['Form'],'cognate_set':cc.get(r['ID']),'loan_rating':r.get('Borrowed'),'loan':r.get('Loan')})
sources={'glemm':{'sha':g['archive_sha256'],'by_language':g['summary'],'original':'Hathout, Calderone, Namer & Sajous (2026), GLeMM 2.0; https://arxiv.org/abs/2604.12442','policy':'Automated morphology, draws in part on MorphyNet. An edge not present in the checked MorphyNet file is added retrieval evidence, not an independent semantic vote.'},'uder':{'archive_sha256':'980ec9f8fb1b707d6681b3406e8f7527d2c3174ac7c3d4e4852b8193e450316a','source':'UDer 1.1, Kyjánek et al., https://hdl.handle.net/11234/1-3247; German DErivBase, Spanish DeriNetES, French Démonette, Italian DerIvaTario, Russian DeriNet.RU and DerivBase.Ru; original resource licenses and authors in respective archive directories.','resources':ur},'cldf':cl,'cldf_rows':ptr,'selected_glemm':gr,'frequency_receipts':{k:v[0] for k,v in fs.items() if k in ('ru:вотировать','ru:вотирование','ru:вотум','de:artothek')},'martyrertod_frequency':r32['de:märtyrertod'][0],'stage':'R37 working SQLite; 103 open original directions, 51 target IDs. R35 art added as a manual positive control.'}
(H/'r38-resource-evidence.json').write_text(json.dumps(sources,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
