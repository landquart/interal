"""Use source-pinned IPM bounds to prove strict rank pruning, not deletion."""
import hashlib,json,sqlite3,sys
from decimal import Decimal
from pathlib import Path
w,b,s,l,db,code,o=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={k:sha(p) for k,p in [('web',w),('bnc',b),('subtitles',s),('source_lock',l),('registry',db),('frequency_engine',code/'automatic_frequency.py')]}
assert pins=={
'web':'4be5d610cc36e12f1f162a99359da2b4292a7123cb4afcafa458fee9e4c8e011',
'bnc':'190a98741f1a037f1da3ba747a1c0c6035536211ee31b6304887ccc2cc5cb377',
'subtitles':'4fc05aca5e9fd7d874205f1951a188ca8fd622d9620466a46d228fe8a6db30ec',
'source_lock':'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79',
'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad',
'frequency_engine':'f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'},pins
sys.dont_write_bytecode=True
sys.path.insert(0,str(code.resolve()))
from automatic_frequency import recalc,load_lock
sources={i:v for i,v in load_lock(l,pins['source_lock']).items() if v['language']=='en'}
raw=json.loads(w.read_bytes());bnc=json.loads(b.read_bytes());subs=json.loads(s.read_bytes())
assert raw['full_original_approved_json_byte_parity'] and raw['eligibility_complete']
old_names=set(bnc['target_groups']['fanac']['named_forms'])
web_names=set(raw['targets']['fanac'])
assert old_names<=web_names and bnc['target_groups']['fanac']['zero_for_named_BNC_word_tokens_only']
assert all(r['count']==0 for k,r in raw['targets']['fanac'].items() if k!='fanac')
assert raw['targets']['fanac']['fanac']['count']==83
assert raw['fanac_named_scope_token_upper']==83
upper=Decimal(raw['fanac_named_scope_ipm_upper']);assert upper==Decimal('0.046778')
bncid='en/bnc-clean2.lemmatized_spacy_ipm6.json'
webid='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
obs={bncid:[0,0],webid:[0,float(upper)]}
for sid,r in subs['source_groups'].items():
 v=float(r['groups']['fanac']['source_IPM_upper_for_named_pipeline_buckets']); assert v==0
 obs[sid]=[0,v]
assert set(obs)==set(sources)
f,bycat=recalc(sources,obs)
con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
mid='stage643:model:ag:en:latin-pivot:activus'
p,=con.execute('select payload from model where id=?',(mid,)).fetchone()
ref,=[x for x in json.loads(p)['candidates'] if x['word']=='active']
assert ref==subs['active_anchor'] and ref['F'][0]==22.841492314790425
assert f[1]<ref['F'][0]
receipt={'schema':'stage643-v181-d129-strict-named-rank-branch-proof/1','pins':pins,
   'candidate':{'word':'fanac','archive_row':527868,'archive_slot':0,'model':mid},
   'comparator':ref,'candidate_F':f,'category_details':bycat,'source_IPM_intervals':obs,
   'selection_difference_lower':ref['F'][0]-f[1],
   'proof_scope':{'BNC_and_subtitles_named_forms':sorted(old_names),'UK_web_named_forms':sorted(web_names),'atomic_scope':'one documented candidate vs one active comparator in the named spelling inventory'},
   'strict_named_branch_pruned':True,'arbitrary_unattested_spelling_claim':False,'global_representative_certified':False,
   'typed_lexeme_points_written':0,'frequency_rows_written':0,'memberships_removed':0,'index_projection_changed':False,
   'V181_documentary_scopes_unchanged':505,'V181_residual_unchanged':46}
o.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
