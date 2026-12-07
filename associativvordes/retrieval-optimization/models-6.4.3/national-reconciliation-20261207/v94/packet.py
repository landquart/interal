from pathlib import Path
import json,gzip,hashlib,copy
P=Path(__file__).parent
h=lambda b:hashlib.sha256(b).hexdigest()
hc=lambda f:h((P/f).read_bytes())
C=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
scan=json.loads((P/'scan.json').read_bytes()); refs=['конфуз\tnoun','фондю\tnoun']
M='stage643:model:fund:ru:latin-pivot:fundo'
S='s642:lexeme:cd5f9e43eb257650707660171828fcaa6345a9e2da0e0c0f60ec776d0135800b'
cases={
'конфуз':{'alternative_chain':['Dutch kombuis','Russian dialect ко́нфуз “ship’s galley” (variant of ка́мбуз)'],'primary_modern_chain':['fundere (pour/cast)','confundere','confūsus','French confus','likely German konfus relay','конфуз (embarrassing event or state)'],'primary':[
('vasmer.pdf','https://www.slovorod.ru/etym-vasmer/_pdf/vasmer-etymologic-dict2.pdf#page=315','printed and PDF p.315 separate late embarrassment and Caspian nautical entries; p.315 exact modern origin, borrowing relay probable rather than mandatory'),
('vasmer-315.png','https://www.slovorod.ru/etym-vasmer/_pdf/vasmer-etymologic-dict2.pdf#page=315','rendered printed p.315, both homonyms distinguished'),
('vasmer-173.png','https://www.slovorod.ru/etym-vasmer/_pdf/vasmer-etymologic-dict2.pdf#page=173','rendered page with Dutch kombuis and Caspian dialect adaptation (separate article камбуз)'),
('confus.html','https://www.dictionnaire-academie.fr/article/A9C3561','French confus from Latin confusus participle of confundere')],'independent_nautical_corroboration':'https://www.culture.ru/lectures/dictionaries/64037/konfuz'},
'фондю':{'alternative_chain':[],'primary_modern_chain':['fundere (pour/cast/melt)','French fondre','substantivized fondue','фондю (original Swiss cheese dish and broadened cookery method)'],'primary':[
('fondue.html','https://www.dictionnaire-academie.fr/article/A9F1199','fondue food uses under the participle of fondre'),
('fondre.html','https://www.dictionnaire-academie.fr/article/A9F1196','fondre from Latin fundere pour/cast/melt'),
('fonder.html','https://www.dictionnaire-academie.fr/article/A9F1190','contrast fonder from fundāre derived from fundus')]}
}
for w,a in cases.items():
 assert all(not any(w in str(t) for t in values) for values in scan['archive'].values())
 src=[]
 for k,v in scan.items():
  if k=='archive': continue
  r=[z for z in v['rows'] if z['head'].get('lang_code')=='ru' and z['head'].get('word')==w]; assert len(r)==1 and r[0]['head']['pos']=='noun'
  x=r[0]; et=x['head'].get('etymology_texts',x['head'].get('etymology_text'))
  values=[dict(slot=i,id=y.get('id'),glosses=y['glosses'],slot_canonical_sha256=h(C(y).encode())) for i,y in enumerate(x['head']['senses'])]
  assert len(values)==(1 if k=='ru.gz' else 2)
  src.append(dict(filename=k,source_sha256=v['sha256'],line=x['line'],raw_sha256=x['raw_sha256'],slots=values,etymology=et))
 a['frozen_noun_inventories']=src
 a['primary']=[dict(path=file,url=u,locus=l,sha256=hc(file)) for file,u,l in a['primary']]
 a['rank_only_conclusion']='No attested locked or independently attested noun reading belongs to active foundation fundus → fundāre model; no changes to other models, lexical inventory, any constraints or assignment to alternate roots.'
A={v:json.loads((P/f'rank-audit-v{v}.json').read_bytes()) for v in (92,93)}
assert A[92]==A[93]
r=[]
for v in A:
 for lane, x in A[v].items():
  assert not any(x['archive_and_owner'].values())
  anchors=[{k:a[k] for k in ('scope','sense','payload_sha256')} for a in x['anchors']]
  for a in x['anchors']:
   assert a['payload']['source']['published_binding']['reviewed_chain']==['fundus','fundāre','fundieren','фундировать','фундирование']
  assert len(anchors)==2
  p=P.parent/f'active-handoff-v{v}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  loci=[]
  for i,b in enumerate(gzip.open(p,'rb'),1):
   q=json.loads(b)
   if q['ref'] not in refs or q['model']!=M: continue
   assert q['kind']=='external' and len(q['prior_occurrences'])==len(q['proof_links'])==1 and q['prior_occurrences'][0]['required_review']=='family_membership_model_eligibility_or_strict_frequency_bound'
   assert q['proof_links'][0]['classification']=='wrong_model_for_exact_dictionary_reading'
   loci.append(dict(line=i,raw_sha256=h(b),row=q))
  assert len(loci)==2
  for t,g in x['rank'].items():
   assert g['retained']==[] and g['pool']['representative_F_lower']==0 and g['rank']['documented_candidates']==[dict(F=[0.0,100.0],lexeme=S,typed_frequency=False,word='фундирование')]
   assert [[k,z] for k,z in enumerate(g['pool']['recorded_competitors'])]==g['source_records']
   assert not any(g['pool'][k] for k in ('global_certified','coverage_complete','prior_strict_representative','strict_recorded_representative'))
   assert not g['rank']['new_or_changed_model_competitor_coverage_requires_recheck']
   assert g['rank']['open_external_competitors']==[[z[1],z[-1]] for _,z in g['source_records']]
   assert not g['rank']['open_internal_competitors'] and not g['rank']['open_prior_competitors']
   afterpool=copy.deepcopy(g['pool']);afterrank=copy.deepcopy(g['rank']);status='unique_in_documented_and_current_recorded_pool'
   afterpool.update(recorded_competitors=[],unbounded_or_overlapping_recorded_competitors=[],status=status,strict_recorded_representative=S)
   afterrank.update(open_external_competitors=[],current_recorded_pool_status=status,strict_representative_within_documented_and_recorded_residual_pool=S)
   r.append(dict(version=v,lane=lane,rank_table=t,model=M,pool_sha256=g['pool_sha256'],rank_sha256=g['rank_sha256'],exact_removed_ordinals=[a[0] for a in g['source_records']],exact_removed_rows=[a[1] for a in g['source_records']],handoff_file_sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),handoff_loci=loci,active_scope_locks=anchors,new_status=status,incumbent_F=g['rank']['documented_candidates'][0]['F'],F_lower=0.0,old_status=g['pool']['status'],old_overlaps=2,new_overlaps=0,proposed_after_pool=afterpool,proposed_after_rank=afterrank,lexical_or_frequency_or_membership_mutation=False,global_certified=False,coverage_complete=False))
o={'schema':'stage643-exact-two-ru-fund-comparators-rank-only-proposal/1','latest_checkpoint':93,'model':M,'cases':cases,'live_audit_sha256':{v:hc(f'rank-audit-v{v}.json') for v in A},'frozen_native_audit_sha256':hc('scan.json'),'control_effect_per_lane_if_applied':{'ru_recorded_overlapping_exact_comparisons_removed':2,'ru_strict_current_recorded_pool_models_delta':1,'other_control_languages_delta':0,'global_certifications_delta':0},'guards':r,'no_mutation_applied':True}
(P/'ru-fund-exact-rank-only-packet.json').write_text(C(o)+'\n')
print(hc('ru-fund-exact-rank-only-packet.json'))
