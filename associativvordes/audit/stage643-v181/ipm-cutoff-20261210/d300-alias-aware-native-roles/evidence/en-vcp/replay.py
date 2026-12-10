"""Immutable exact EN VERT/CIV/PORT source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='immutable_parent_with_locked_sources_and_active_rosters'
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='474efaf225b5bc9d22b49f63b965eeef589429dd0769f3937cdf923bcd424061'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
D='stage643:model:vert:en:latin-pivot:diversus'
C='stage643:model:civ:en:latin-pivot:civilis'
R='stage643:model:port:en:prefix:back:re'
CV='stage643:model:vert:en:prefix:together:con'
F='stage643:model:ferr:en:latin-pivot:ferricus'
AD='https://ahdictionary.com/word/search.html?q=diversify'
CE='https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=59'
RE='https://www.ahdictionary.com/word/search.html?q=+REPORT'
MI='https://www.1828.mshaffer.com/d/word/misreport'
S={
 (123546,0):(D,12483,[(34358,0),(34358,1)],'AHD explicitly traces general diversify to Old French diversifier < Medieval Latin diversificare built from already formed diversus + -ficare, matching native diverse + -ify surface analysis. Family-facing inherited VERT carrier is diversus, not plain divert/dis or a pure FAC shape inference. No meaning or frequency transfer from the obsolete different diverse verb.',[AD]),
 (123546,1):(D,12483,[(34358,0),(34358,1)],'AHD explicitly lists business expansion and distribution of investments as distinct modern subuses of diversify from same historical dīversus + -ficare. SEC original independently attests diversification of assets as lexical witness only; no investment advice or separate lemma score.',[AD,'https://www.sec.gov/resources-small-businesses/capital-raising-building-blocks/diversifying-risk']),
 (196207,0):(C,2666,[(4548,1)],'Frozen native negative in- + civil and independently original Century incivil via French incivil or Latin incivilis < negative in + civilis. Both preserve prior civilis, not civicus or direct -in on CIV root. Exact discourtesy follows civil adjective #4548:1, not legally civil in canonical #2666.',[CE,'https://www.gutenberg.org/files/664/664-h/664-h.htm']),
 (196207,1):(C,2666,[(4548,1),(4548,2)],'Uncivilized reading independently distinguished by Marlowe original as edited by Dyce (two readings incivil/uncivil; edition gloss barbarous) and original scholarly historical corpus. Historical civic/cultural human sense is not an alias of discourtesy or modern legal civil. Separate negative lexicalization around same civilis donor evidenced by Century.',[CE,'https://upload.wikimedia.org/wikipedia/commons/3/32/The_works_of_Christopher_Marlowe-_with_some_account_of_the_author%2C_and_notes%2C_by_the_Rev._Alexander_Dyce_%28IA_workschristophe01davigoog%29.pdf#page=70','https://eprints.gla.ac.uk/279035/1/279035.pdf#page=8']),
 (917753,0):(C,2669,[(9822,2),(420577,0),(420577,1),(9825,0)],'Frozen competing de- + civilization or decivilize + -ation both preserve prior civilis; modern author applies term to an exact undoing/reversal of civilizing process. The French civiliser/civilisation earlier donors support same branch without identifying the exact immediate English intermediate by spelling or attributing a single chronology. No transfer from original legal sense of civilization.', ['https://onlinelibrary.wiley.com/doi/10.1111/j.1468-4446.1999.00297.x/abstract','https://www.cnrtl.fr/etymologie/civilisation','https://www.cnrtl.fr/etymologie/civiliser']),
 (212144,0):(R,9240,[(7579,0),(7579,1)],'Webster original exact transitive incorrect account and AHD accurately pins lexical report to Old French reporter < Latin reportare = re- + portare. Anglo-Norman Dictionary original quotations (1312, 1318) explicitly reportir/reportent as giving an account, not just referring; native misreporten separately historical Middle English verb mis- + report; no use of the different admitted gloss report refer as semantic equivalence, or basis to flip frequency.', [MI,RE,'https://anglo-norman.net/entry/reporter','https://dictionary.cambridge.org/dictionary/english/misreport']),
 (212145,0):(R,9240,[(7580,0),(7579,0),(212144,0)],'Webster original and Collins distinguish noun incorrect account, independently dated Middle English mysreport and native mis- + report noun from same deverbally linked family reportare, Anglo-Norman Dictionary records exact account noun report in 1360 mauvez report and 1372 (informed by report), explicitly linked to reporter; AHD jointly lists the account noun and descriptive verb under reportare; historical Imperial dictionary explicitly mis + report both POS. Preserve possible later conversion without pretending it is the noun report loud sound or employee, and do not roll counts into the verb.', [MI,RE,'https://anglo-norman.net/entry/report','https://anglo-norman.net/entry/reporter','https://www.collinsdictionary.com/dictionary/english/misreport','https://upload.wikimedia.org/wikipedia/commons/a/a2/The_New_imperial_encyclopedia_and_dictionary%3Ba_library_of_universal_knowledge_and_an_unabridged_dictionary_of_the_English_language_under_one_alphabet%3B%28Vol._24%2C_MERCURY-MOODY%29_%28IA_newimperialencyc24unse%29.pdf#page=370']),
 (1195316,0):(CV,12474,[(30965,0),(30965,1)],'Native explicit reversive un- + convert, not a derivation from conversion noun. Original US court filing literal use to unconvert already converted instruments in context of reversal, validating transitive scope and distinguishing intransitive faith sense or adjectival unconverted meaning never converted. Retain active verb origin through converto, not separate conversio model. This is a lexical witness only.', ['https://documents.elevenflo.com/uuid_database_8_14_23/f70f9a52-b06e-4c06-84b6-7c793c371367.pdf#page=50','https://www.ahdictionary.com/word/search.html?q=convert'])
}
H={
 (505000,0):'Exact V32 already records conflicting historical compound decompositions: Century as if *ferrosus + ferrum + -ic vs frozen ferroso- + ferric. Same generic sense supports usage, not exclusive registry branch, and ferreus/ferricus are distinct active models. No repetition, ranking, or bare exclusion.',
 (1195316,1):'Frozen native source has intransitive faith unconvert; original Telegraph and its Internet Archive capture did not independently verify via ordinary access. Available unrelated original transitive religious unconvert someone is not the intransitive scope. Keep candidate un- + convert without exact slot promotion.'
}
T='stage643_v181_reconciled_census'; V='stage643_v299_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:vert'),('en','et11:family:civ'),('en','et11:family:port'),('en','et11:family:ferr')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if l==505000:
   pr,=z['all_prior_source_roles']
   prev,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   assert ph==pr['sha256'] and prev['classification']=='documented_route_conflict' and prev['source_line']==505000
   assert prev['raw_sha256']==rr['source_sha256']
   d0['unchanged_V32_exact_conflict_SHA']=ph
  if t in H:
   hold.append(dict(d0,blocker=H[t]));continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  if l in (212144,212145):
   assert q.execute("select count(*) from stage643_owner_postroot_batch_scope_route where scope in ('et11:membership:9240','et11:membership:9249')").fetchone()==(0,)
   assert q.execute("select model_id from binding where membership_id='et11:membership:9249'").fetchone()==(R,)
   d0['owner_unchanged_two_active_report_scopes']=['et11:membership:9240','et11:membership:9249']
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(8,2),wanted
assert not q.execute("""select e.census_id from """+V+""" e join """+T+""" t on t.id=e.census_id where e.exact_whole_slot_status='undecided' and json_extract(t.payload,'$.language')='en' and json_extract(t.payload,'$.family') in ('et11:family:loqu','et11:family:ordin')""").fetchone()
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
