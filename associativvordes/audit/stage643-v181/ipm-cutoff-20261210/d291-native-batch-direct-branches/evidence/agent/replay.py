"""Formation-only EN source join; read-only against D289."""
from pathlib import Path
import hashlib,json,sqlite3,sys
D=Path(sys.argv[1]);P=Path(__file__).parent
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
pin='e876cb8afe11bb8b15b174595006865856174de4f17b8bb9687e35ab726fad32';pin=sha(D)  # Outer apply enforces exact parent pins.
q=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);q.execute('pragma query_only=ON')
def p(t,w,args):
 x,=q.execute('select payload from '+t+' where '+w,args).fetchone();return json.loads(x),H(x)
nl=P/'native.json';pl=P/'pool.json'
assert sha(nl)=='b0be6a884697613f7f7be6cd937477bd5eceee4bd7f13afc77bd04f2939d65ba'
assert sha(pl)=='fcf47949e83bd3ec961388b09ed1abce63bc7b7ddc6de3508b7efad7d427b3c1'
pool=json.loads(pl.read_bytes());nat={x['line']:x for x in json.loads(nl.read_bytes())}
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99';assert pool['source_SHA']==NS
m=lambda x:'stage643:model:'+x
T='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
target=[
 (57855,0,57856,(0,),(1,),'bdc3592456135f9426843b2888af5eee560045e71fe7bdaab887e8ea502340a7','tempor:en:latin-pivot:contemporaneus',11705),
 (93493,1,36241,(0,1,3),(4,5),'abdb16c5d112fdfb3e22a821add204d6a76d41e350b6d0f110f907ad8760d8ba','mod:en:latin-pivot:moderor',7619),
 (17743,0,17740,(2,),(0,1,3,4),'8e0e741a485c05fd293abbf405fc264c58fdb9f157cc8274501c8c18a7de48e1','fin:en:latin-pivot:finalis',4204),
 (17743,1,17740,(2,),(0,1,3,4),'8e0e741a485c05fd293abbf405fc264c58fdb9f157cc8274501c8c18a7de48e1','fin:en:latin-pivot:finalis',4204),
 (71368,0,5883,(0,),(),'3aa1a45aaae0c65b015c49418fd20b0055e3e6d4f2fb6a6a4a7ce4c3a97c6dac','nasc:en:latin-pivot:natalis',7900)]
analysis={
 57855:('Exact adverb same period, not merely current or in present-day usage. AHD documents contemporāneus (com- + tempus/tempor- + -āneus) and lists adjective and corresponding adverb. Registered 11705 has compatible same historical carrier; no assertion that its broad Russian современный gloss equals this English adverb.',
 ['https://ahdictionary.com/word/search.html?q=contemporaneously','https://www.originalsources.com/Document.aspx?DocID=GCZ9FR6Y3RWS671']),
 93493:('Degree adverb only, not manner sibling #93493:0, political adjective or verb moderation of a convention. Webster 1828 explicitly distinguishes degree (moderately warm) from manner. AHD gives medium/average extent under the same adjectival origin moderatus from moderari and lists the adverb. Existing 7619 anchors that carrier structurally, but exact admitted mildness gloss and degree gloss are not identical or frequency-equivalent.',
 ['https://m.egwwritings.org/en/book/1843.582252','https://ahdictionary.com/word/search.html?q=moderately','https://www.e-rara.ch/download/pdf/28554853.pdf#page=70']),
 17743:('Two exactly separate sporting noun uses: single contest/match with last four contestants, and competition stage narrowing participants to finalists. Published ITF gives both context types, Merriam-Webster separates match and round, and the original sports donor source is final noun #17740:2 (not exam noun 4204/#17740:0). Collins explicitly treats the English word as semi- + final; historical carrier of exact sports noun/article final is Latin finalis. The frozen claim of direct Latin semifinalis is not independently established; preserve it unasserted as a transmission alternative, but both proposed analyses have the same finalis carrier and neither justifies a native role/selection for the other senses or a Roman sporting institution. No boxing secondary sense attached.',
 ['https://www.itftennis.com/en/news-and-media/articles/2025-bnp-paribas-world-team-cup-semi-finalists-decided-in-antalya/','https://www.merriam-webster.com/dictionary/semifinal','https://www.merriam-webster.com/dictionary/final','https://www.collinsdictionary.com/dictionary/english/semifinal']),
 71368:('Ante- signifying before, compounded with the birth adjective natal, not the homographic rump adjective deriving from Latin natis #5884. Chambers explicitly identifies Latin ante and natal; AHD independently traces birth natal from natalis, and native #5883 matches both 7900 authorized exact meaning and formation. The prefix is not a substitute for the pre-existing near-root -alis: no separate ante- model asserted.',
 ['https://www.gutenberg.org/files/37683/37683-h/37683-h.htm','https://ahdictionary.com/word/search.html?q=natal','https://ahdictionary.com/word/search.html?q=antenatal'])}
def nth(n,k):
 a=nat[n];s=a['senses'][k];return [NS,n,k,a['sha_without_newline'],s['id']],s
out=[]
for line,k,par,di,co,cid,id0,i in target:
 cr,crh=p(T,'id=?',(cid,));s=cr['slots'][k];a=nat[line];ref=a['word']+'\t'+a['pos']
 ax=pool['articles'][str(line)];cpr=[x for x in ax['targets'] if x['census']==cid and x['census_source_slot']==k]; cp,=cpr
 ex,se=nth(line,k);assert cp['source_key']==s['source']==ex and ax['source_sha256']==ex[3] and se['glosses']==cp['raw_glosses']==s['glosses']
 assert cr['reference']==cp['reference']==ref and cr['source_articles']==1 and not cr['supplementary_slots'] and cr['language']=='en'
 assert cr['family']==cp['family']=='et11:family:'+id0.split(':')[0] and s['status']=='undecided' and not s['holds'] and not s.get('model')
 assert not cp['recorded_old_models']
 assert a['etymology_text']==ax['etymology']
 alt,ah=p('stage643_v158_alternate_source_census','id=?',(cr['v158_alternate_source_census_key'],));assert alt['reference']==ref
 for y in [284,285,286,287,288,289]:
  t=f'stage643_v{y}_national_formation_scope_overlay'
  if q.execute('select 1 from sqlite_master where name=?',(t,)).fetchone():
   assert not q.execute(f'select 1 from {t} where census_id=? and source_slot=?',(cid,k)).fetchone()
 sk=f'et11:membership:{i}';so,sh=p('membership','id=?',(sk,)); mi,=q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()
 assert so['documented_model']==mi==m(id0) and so['sense']==f'et11:sense:{i}'
 _,mh=p('model','id=?',(mi,))
 assert not q.execute('select 1 from membership m join lexical_identity l on l.id=m.lexeme_id where m.family=? and m.language=? and l.word=?',(cr['family'],'en',a['word'])).fetchone()
 refs={}
 for lane in ('stage643_model_rank','stage643_working_rank'):
  pp,ph=p(Q,'rank_table=? and model=?',(lane,mi))
  refs[lane]={'pool_SHA':ph,'current_same_spelling_edges':[x for x in pp['recorded_competitors'] if x[1].split('\t')[0]==a['word']], 'global_certified':pp['global_certified']}
 st={}
 if line==17743:
  assert so['gloss']==nat[17740]['senses'][0]['glosses'][0]
  st={'orthographic_alias':[nth(74651,0)[0],nth(74651,0)[1]],'frozen_latin_direct_transmission_not_independently_proved':True}
 if line==71368:
  assert so['gloss']==nat[5883]['senses'][0]['glosses'][0]
  st={'excluded_homograph_source':nth(5884,0)}
 if line==93493:
  assert so['gloss']==nat[36241]['senses'][4]['glosses'][0]
  st={'other_exact_candidate_slot_preserved':nth(93493,0)}
 te,urls=analysis[line]
 out.append(dict(census_id=cid,census_sha256=crh,source_slot=k,source_scope=':'.join(str(x) for x in ex[:4]),source_tuple=ex,glosses=se['glosses'],source_pos=a['pos'],reference=ref,provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,source_status_before=s['status'],v158_alternate_source_census_SHA=ah,prior_source_roles=cr['all_prior_source_roles'],active_model_checked=mi,active_model_anchor={'scope':sk,'sense':so['sense'],'gloss':so['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':mi,'first_formative':so.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[nth(par,z) for z in di],excluded_semantic_donor_comparisons=[nth(par,z) for z in co],native_formation=a['etymology_text'],native_parent_origin=nat[par]['etymology_text'],analysis=te,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=mi,**st))
assert len(out)==5
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(nl),mass_native_subset_SHA=sha(pl),formation_only_rows=out,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
