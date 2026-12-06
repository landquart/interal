"""Read-only proof for intervals from same-version strict NOUN corpus contexts."""
from pathlib import Path
import gzip,json,sys
from decimal import Decimal,ROUND_FLOOR
from automatic_frequency import canon,digest,dbread,recalc,intersect
O=Path(__file__).parent;R=Path(sys.argv[1]);o=Path(sys.argv[2])
s='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
pin='8f0cc9d2cfacb82d57175784a2e624aa3670cc97ab13792a70861c8494701966'
loc=O/'itwac-mixed-case-sync-context-controls.json';assert digest(loc)==pin
x=json.load(open(loc)); assert x['exact_controls_passing']==12 and not x['counts_incompatible']
corp=O/'bellatrix-demo-corp_info.json'; ci=json.load(open(corp))
assert int(ci['sizes']['tokencount'])==1_909_826_323
assert next(p['id_range'] for p in ci['attributes'] if p['name']=='lemma')==4_724_603
oldpin='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd'
contentpin='a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138'
approved='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1'
raws={x['word']:x for x in json.load(open(O/'it-case-and-cutoff-original-limitations.json'))}
proof={e['title'].split(':')[0]:e for e in x['strict_pos_contexts']}
native=json.load(open(O/'native-mixed-case-cache.json'))
d=dbread(R/'index.sqlite')
src={i:json.loads(p)['lock'] for i,p in d.execute("select id,payload from ipm_source where language='it'")}
assert src[s]['sha256']==approved
intent={
 'compagnia':'The idiom in buona compagnia identifies the common companionship noun; no institutional name or surname is licensed.',
 'carnevale':'During the carnival attaches temporal durante and article il to the event noun, not the proper surname.',
 'liberazione':'Following da + an oppression/captivity noun gives a common action noun, not the newspaper title.',
 'pazienza':'A quantifying determiner selects the noun rather than the independently recorded interjection or a family name.'
}
publisher={
 'compagnia':('Same common noun, ultimately coordinated from compagno; Treccani and De Mauro present companionship and group/company in a single nonnumbered noun article. The exact archived company/society sense is retained; idiomatic companionship counts are lexical, not assigned to that sense.','https://www.treccani.it/vocabolario/compagnia/','https://dizionario.internazionale.it/parola/compagnia'),
 'carnevale':('Both modern sources describe the festival period and associated celebrations under a single common noun; temporal construction qualifies the festival noun, not the surname.','https://www.treccani.it/vocabolario/carnevale/','https://dizionario.internazionale.it/parola/carnevale'),
 'liberazione':('De Mauro 1b explicitly names freedom from oppression/invasion as a common noun construction, and has a later separate capitalized Liberation holiday use. Treccani independently records a proper newspaper title outside the common noun lexical head, not a counted use in the predicate context.','https://www.treccani.it/vocabolario/liberazione/','https://dizionario.internazionale.it/parola/liberazione','https://www.treccani.it/enciclopedia/liberazione_res-0078c6bb-cfa6-11df-8719-d5ce3506d72e/'),
 'pazienza':('De Mauro has one patientia-derived noun head comprising patience and archaic patimento/sofferenza (the archived reading). Quantified noun uses are not frequencies of the archaic reading; independently recorded exclamations are excluded.','https://www.treccani.it/vocabolario/pazienza/','https://dizionario.internazionale.it/parola/pazienza')
}
owner_path=Path('interal643-work/Interal_6.4_owner_batch_applied/effective-index.sqlite');owner=dbread(owner_path)
assert digest(owner_path)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
op=[]
for w,reason in sorted(intent.items()):
 a,p=raws[w],proof[w]
 assert p['finished'] and p['actual']>0 and (('attr','/'+w+'/NOUN') in [tuple(x) for x in p['tagged_KWIC_fragments']])
 controls=[e for e in x['raw_controls'] if e['title'].startswith(w+':')]
 assert len(controls)==2 and all(e['exact_identity_match'] and e['finished'] for e in controls)
 assert {e['actual'] for e in controls}=={n for _,_,n in a['raw']}
 assert 0<p['actual']<=next(n for _,sp,n in a['raw'] if sp==w)
 iplo=float((Decimal(p['actual'])*1_000_000/Decimal(x['original_approved_source_denominator'])).quantize(Decimal('.000001'),rounding=ROUND_FLOOR))
 iphi=a['approved_observed'][0]
 assert [iplo,iphi]==p['possible_interval_if_semantically_valid']
 lexical_ipm=d.execute('select observed_ipm from ipm_spelling where source_id=? and language=? and word=?',(s,'it',w)).fetchone()
 assert lexical_ipm==(iphi,)
 i=a['lexeme'];vlo,vhi,v=d.execute("select F_lower,F_upper,payload from ipm_lexeme where id=? and word=? and language='it'",(i,w)).fetchone()
 v=json.loads(v);assert not v['conflicts'] and not v['typed_frequency'] and v['IPM'][s]==[0,iphi]
 obs=dict(v['IPM']);obs[s]=intersect(obs[s],[iplo,iphi]);f,_=recalc(src,obs)
 for _,z in v['legacy_F_constraints']:f=intersect(f,z)
 assert f is not None and f[0]>vlo and f[1]<=vhi+1e-10
 members=d.execute("select m.id,m.sense_id,m.family,b.model_id from membership m join binding b on m.id=b.membership_id where m.lexeme_id=? and m.language='it' order by m.id",(i,)).fetchall()
 assert members and all(d.execute("select 1 from residual where protected=1 and id=?",(m,)).fetchone() is None for m,*_ in members)
 archival=[]
 for m,t,family,mid in members:
  exact=json.loads(owner.execute('select payload from archival_diagnostic where id=?',(m,)).fetchone()[0])
  assert (exact['lexeme_id'],exact['sense_id'],exact['word'],exact['family_id'])==(i,t,w,family)
  archival.append({'scope':m,'sense':t,'lexeme':i,'word':w,'family':family,'model':mid,'archive_gloss':exact['gloss'],'exact_locus':exact['locator']})
 loci=[{'source_sha256':n['source_pin'],'exact_noun':[{k:r[k] for k in ('line','raw_sha256','pos')} for r in n['observations'][w] if r['pos']=='noun']} for n in native]
 assert all(q['exact_noun'] for q in loci)
 op.append({'lemma':w,'lexeme':i,'language':'it','source':s,'source_sha256':approved,'raw_archive_sha256':oldpin,'raw_member_sha256':contentpin,
  'source_bound_previous':[0,iphi],'proposed_IPM_interval':[iplo,iphi],'existing_aggregate_IPM_as_upper':True,
  'corpus_tagged_context_count':p['actual'],'documented_context_rationale':reason,'context_query_snapshot':p,'both_case_accounting_controls':controls,
  'normalization_denominator':x['original_approved_source_denominator'],'denominator_from_approved_cleaned_release':True,
  'body_and_corpus_info':{'frozen_unigram_total_tokens':1_909_826_324,'public_tagged_token_count':1_909_826_323,'same_total_unique_lemma_rows':4_724_603,'public_info_sha256':digest(corp)},
  'public_controls_sha256':pin,'original_raw_case_loci':a['raw'],'frozen_recipient_noun_loci':loci,'sense_IPM_certified':False,
  'lexical_IPM_point_certified':False,'corpus_pos_subset_verified':True,'dubious_or_proper_tokens_not_allocated':True,
  'prior_F':[vlo,vhi],'projected_F':f,'read_only_replay_sha256':digest(R/'index.sqlite'),
  'unchanged_bindings':archival,'publisher_lexical_identity_bridge':{'rationale':publisher[w][0],'original_publisher_sources':list(publisher[w][1:])},
  'no_canonical_changes':True,'evidence_id':'stage643-itwac-lower-original-strict-noun:'+i})
blob=''.join(canon(p)+'\n' for p in sorted(op,key=lambda y:y['lexeme'])).encode()
o.write_bytes(gzip.compress(blob,mtime=0))
print(digest(o),[(a['lemma'],a['proposed_IPM_interval'],a['projected_F']) for a in op])
