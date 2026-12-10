"""Verify documentary exact scopes against immutable D286; no writes."""
import hashlib,json,sqlite3,sys
from pathlib import Path
D=Path(sys.argv[1]); P=Path(__file__).parent
def sha(f):
 with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
N='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
pin='efa86c07ec311455294ad6f0f17d5ca083f0fe0f2d4a1af09a656d859accb6f2'
pin=sha(D)  # Outer apply enforces exact parent pins.
q=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);q.execute('pragma query_only=ON')
def p(t,w,args):
 x,=q.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone();return json.loads(x),H(x)
nl=P/'native.json';assert sha(nl)=='8b0b84ad6fe8fe5bdefc8be5e018f8aa71ea1a2b2839efab582b779fc545d849'
nat={x['line']:x for x in json.loads(nl.read_bytes())}
C='stage643_v181_reconciled_census';O='stage643_owner_postroot_batch_model_split_history';Q='stage643_current_recorded_pool'
v35='stage643_v35_exact_donor_and_technical_native_readings';v69='stage643_v69_exact_documented_family_cohorts';v72='stage643_v72_exact_literary_and_physical_cohorts'
M=lambda x:'stage643:model:'+x
cases=[
 (370,0,'8adeca2037fc28f90945ccd26ba9af9e0b49eb4710a55c55e93fca658f2b0fbb','err:en:prefix:away:ab','err:en:latin-pivot:aberratio',v69,(126,),(3935,),(369,0),True),
 (324631,0,'a3bd59bc4c66a12d3f3eb1eea26ee3022cfaeb0d1dc4503f3433dd39a29447f2','tribu:en:prefix:separation:dis','tribu:en:latin-pivot:distributio',v72,(127,152),(12236,12240),(8457,9),True),
 (1102530,0,'b73eeb92f1e5c4160e58f99120140a3657810d280b85c0f318a53cd63b66950f','manu:en:latin-pivot:manumitto','manu:en:latin-pivot:manumitto',v35,(),(44,23),(95907,0),True),
 (1102530,1,'b73eeb92f1e5c4160e58f99120140a3657810d280b85c0f318a53cd63b66950f','manu:en:latin-pivot:manumitto','manu:en:latin-pivot:manumitto',None,(),(44,23),None,False),
 (1102531,0,'e1251959851c80df0f962bc760bc5c6a5e9cdcec04590a23b442a833c44b2e16','manu:en:latin-pivot:manumitto','manu:en:latin-pivot:manumitto',v35,(),(44,23),(1102530,0),False)]
texts={
 (370,0):('The V69 original printed adjectival head defines the word by its reference to aberration, independently confirmed by Garner. Direct noun aberration + -al, noun itself Latin aberratio, remains under owner V126 aberratio, not old bare-prefix ab. Evidence determines morphological parent, not equivalence to any single general, optical, astronomical or medical meaning.', ['https://api.pageplace.de/preview/DT0400.9780190491499_A30388742/preview-9780190491499_A30388742.pdf#page=61','https://www.lawfulpath.com/ref/webstersUnabridged_1913_gutenberg%282014%29.pdf#page=23']),
 (324631,0):('Exact statistical distribution_free derivation through distribution N #8457:9 (probability, not delivery, general distribution or noun used in other technical disciplines); NIST independently defines dependence on form of underlying population distribution. Frozen single noun article, same Latin distributio carrier after owner V127 and V152. Positive etymological formation only, NOT alias or transfer of admitted general act #12236 to probability noun slot.', ['https://www.itl.nist.gov/div898/handbook/prc/section2/prc2.htm','https://www.itl.nist.gov/div898/handbook/eda/section3/eda35e.htm']),
 (1102530,0):('Exact adjective pertaining to release from slavery/servitude. Original Poste Roman law context and Arinder paper attest exact adjective; Partridge independently analyzes manumission → manumissive. Frozen adjective formation explicitly cites -ive and English noun, not distinct direct adjective from unrelated material. Historical manu/mitt compound is still the first formative, confirmed through exact active manumission and manumit. Preserve other adjective slot independently.', ['https://books.google.com/books?id=IoNIAAAAYAAJ&pg=PA82','https://repository.up.ac.za/bitstreams/9286912f-08ef-47c8-983f-142f99234c59/download#page=2','https://ocw.ui.ac.id/pluginfile.php/1102/mod_folder/content/0/Origins%20-%20An%20Etymological%20Dictionary%20of%20Modern%20English.pdf?forcedownload=1#page=1918','https://www.merriam-webster.com/dictionary/manumission']),
 (1102530,1):('Figurative freeing or liberating is not the literal slavery/legal sense treated by V35. Same frozen adjective article and probable same origin, but no exact V35 role or independent verified slot history; preserve without admission, frequency, or carrying over the exact role.', ['https://archive.org/details/sim_university-magazine_1846-04_27_160/page/432/mode/1up']),
 (1102531,0):('V35/frozen English propose exact adjective-to-noun conversion, which would retain manu/mitt branch, but no independent morphological authority recovered for noun. Checked earliest listed original 1888 Wayles p91 describes a 1645 Cromwell military pass for Thomas Hunt, officers and belongings to Dorset, not a document freeing a slave or serf. 1941 Lehrer p195 and 1947 Normand p216 exact noun are source leads not independently verified. Do not equate military pass with legal slavery emancipation or say earliest context dates noun to 1645; keep proposed conversion and exact archive slot open.', ['https://archive.org/details/wiltshirearchaeo2418godd/page/91/mode/1up','https://archive.org/stream/wiltshirearchaeo2418godd/wiltshirearchaeo2418godd_djvu.txt','https://archive.org/details/universaljewishe0004isaa/page/195/mode/1up'])}
def nth(line,k):
 d=nat[line];s=d['senses'][k];return [N,line,k,d['sha_without_newline'],s['id']],s
def anchor(i):
 k=f'et11:membership:{i}';n,h=p('membership','id=?',(k,)); model,=q.execute('select model_id from binding where membership_id=?',(k,)).fetchone()
 assert n['documented_model']==model and n['sense']==f'et11:sense:{i}'
 _,mh=p('model','id=?',(model,))
 return {'scope':k,'model':model,'word':n['word'],'gloss':n['gloss'],'membership_SHA':h,'model_SHA':mh,'sense':n['sense'],'first_postroot_formative':n.get('first_postroot_formative')}
rows=[];hold=[]
for line,k,cid,old,new,vt,revs,ais,par,ok in cases:
 old,new=M(old),M(new);ra=nat[line];ex,se=nth(line,k);ref=ra['word']+'\t'+ra['pos'];c,ch=p(C,'id=?',(cid,));s=c['slots'][k]
 assert c['reference']==ref and c['source_articles']==1 and not c['supplementary_slots'] and c['language']=='en'
 assert c['family']=='et11:family:'+new.split(':')[2] and s['source']==ex and s['glosses']==se['glosses'] and s['status']=='undecided' and not s['holds'] and not s.get('model')
 alt,ah=p('stage643_v158_alternate_source_census','id=?',(c['v158_alternate_source_census_key'],));assert alt['reference']==ref
 for y in (284,285,286):
  assert not q.execute(f'select 1 from stage643_v{y}_national_formation_scope_overlay where census_id=? and source_slot=?',(cid,k)).fetchone()
 if vt:
  a,av=p(vt,'model=? and reference=? and reading=?',(old,ref,ex[-1]))
  native_refs=a.get('projection_refs') or [a['underlying_source']];assert not a['membership_admitted'] and not a['frequency_changed'] and not(a.get('rank_mutated') or a.get('rank_changed'))
  for b in native_refs:
   assert [b['source_edition'],b['source_line'],b['source_slot'],b['source_row_sha256'],b['source_sense']]==ex
   assert b['source_glosses']==se['glosses']
 else: av=None;native_refs=[]
 ans=[anchor(i) for i in ais];assert all(x['model']==new for x in ans)
 if line==370:assert ans[0]['gloss']==nat[369]['senses'][0]['glosses'][0]
 if line==324631:assert ans[0]['gloss']==nat[8457]['senses'][0]['glosses'][0] and 'probability distribution' in nat[8457]['senses'][9]['glosses'][0]
 if line==1102530:assert ra['senses'][1]['glosses']==['Freeing, liberating.']
 if line==1102531:assert ra['etymology_text'].endswith('The noun is derived from the adjective.')
 prior={};ars={}
 assert tuple(x[0] for x in q.execute('select revision from '+O+' where legacy_model=? order by revision',(old,)))==revs
 for y in revs:
  o,oh=p(O,'legacy_model=? and revision=?',(old,y))
  assert o['authority']=='user_direct_correction' and not o['comparator_arrays_copied_to_children'] and o['no_historical_membership_or_frequency_mutation']
  assert all(t['event_sha256']==prior[t['revision']]['owner_SHA'] for t in o['predecessor_owner_events'])
  prior[y]=dict(owner_SHA=oh,exact_scope_routing=o['exact_scope_routing'])
  ars[y]={lane:dict(rank_SHA=H(a),pool_SHA=H(b),old_same_spelling_edges=[(i,r) for i,r in enumerate(json.loads(b)['recorded_competitors']) if r[1].split('\t')[0]==ra['word']]) for lane,(a,b) in o['original_rank'].items()}
 if prior:assert all(any(v['exact_scope_routing'].get(x['scope'])==new for v in prior.values()) for x in ans)
 cp={}
 for z in dict.fromkeys((old,new)):
  cp[z]={}
  for lane in ('stage643_model_rank','stage643_working_rank'):
   s0=q.execute('select payload from '+Q+' where rank_table=? and model=?',(lane,z)).fetchone()
   assert s0; u,=s0
   cp[z][lane]=dict(pool_SHA=H(u),edges=[(i,r) for i,r in enumerate(json.loads(u)['recorded_competitors']) if r[1].split('\t')[0]==ra['word']])
 assert not q.execute('select 1 from membership m join lexical_identity l on l.id=m.lexeme_id where m.family=? and m.language=? and l.word=?',(c['family'],'en',ra['word'])).fetchone()
 te,urls=texts[line,k];pd=nth(*par) if par else None
 row=dict(census_id=cid,census_sha256=ch,source_slot=k,source_scope=':'.join(str(x) for x in ex[:4]),source_tuple=ex,glosses=se['glosses'],source_pos=ra['pos'],reference=ref,retired_or_pre_split_archive_model=old,provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,source_status_before=s['status'],v158_alternate_source_census_SHA=ah,prior_V_proof_SHA=av,prior_V_original_loci=[b.get('independent_base_proof') or b.get('review_reason') for b in native_refs],active_model_checked=new,active_model_anchor=ans[0],exact_contrast_anchors=ans[1:],owner_events=prior,original_archived_rank_receipts=ars,current_rank_receipts=cp,exact_donor_readings=[] if pd is None else [dict(source_tuple=pd[0],sense=pd[1])],native_formation=ra['etymology_text'],analysis=te,publisher_links=urls)
 if ok: row.update(formation_route_status='documented_formation_admission_separate',exact_formation_model=new);rows.append(row)
 else: row.update(formation_route_status='held_independent_exact_scope_not_fully_verified',exact_formation_model=None,preserved_carrier_hypothesis=new);hold.append(row)
assert len(rows)==3 and len(hold)==2
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(nl),formation_only_rows=rows,held=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
