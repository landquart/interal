"""Immutable exact TEND/VEN source joins, never admission or rank decisions."""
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
assert sha(np)=='32838d7de9e6ddd6ce92a2013f4bbedcf479af5442591082a2839a1972250c3c'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
ADV=['https://documents.adventistarchives.org/Periodicals/RH/RH18840520-V61-21.pdf#page=8','https://adventist.org/identity/history/ellen-white/ellen-whites-focus-on-the-nearness-of-christs-second-coming','https://adventist.org/beliefs/official/second-coming']
Y='https://yalelawjournal.org/index.php/note/whats-wrong-with-intentionalism-transformative-use-copyright-law-and-authorship'
CAR='https://www.cambridge.org/core/books/abs/beyond-aesthetics/interpretation-and-intention-the-debate-between-hypothetical-and-actual-intentionalism/55B836C4DF00C0349D55025947035294'
HER='https://www.zei.uni-bonn.de/de/publikationen/medien/zei-dp/zei-dp-180-2008.pdf/%40%40download/file/ZEI-DP-180-2008.pdf#page=6'
BRO='https://www.berghahnbooks.com/downloads/intros/BrowningWriting_intro.html'
WAR='https://api.pageplace.de/preview/DT0400.9780429869044_A35687896/preview-9780429869044_A35687896.pdf#page=20'
I='tend:en:latin-pivot:intentio'
V='ven:en:latin-pivot:adventus'
S={
 (20028,0):('ven:en:latin-pivot:conventio',997,[(20027,0),(20027,1),(20029,5)],'Exact standalone gilt-market noun conventionals attested independently by UK Debt Management Office and Bank of England; standard fixed semiannual coupon terms match the frozen referent. The native immediate historical path through the conventional adjective is separate from the event/meeting sense of admitted convention 997 and from unrelated adjective domains; both trace to conventio. Older market sources sometimes included undated securities in wider use; no wholesale frequency attribution.', ['https://dmo.gov.uk/media/gtzae3a1/apr-jun99.pdf#page=5','https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/1996/the-gilt-edged-market-developments-in-1995.pdf#page=7','https://www.dmo.gov.uk/media/rtciokiu/mb250609.pdf#page=12']),
 (103036,0):(V,988,[(62950,0),(19210,0),(932736,1)],'General Second Advent believer noun, exact English Advent + -ist. Original 1884 Adventist publication explicitly ties terminology to Christ’s second coming and distinguishes usage. Do not equate any belief in the Second Coming with this movement or transfer counts from generic advent.',ADV),
 (103036,1):(V,988,[(62950,0),(103036,0),(19210,0)],'Specific Seventh-day Adventist Church member. Official church source ties denomination naming to Second Advent doctrine. Same inherited adventus branch, but not a synonym of the broader believer slot or an adjective.',ADV),
 (103037,0):(V,988,[(62950,0),(103036,0),(932736,1)],'Adjective describes the general movement or its believers; separate from associated count noun. Original periodical contrasts adjectival use, without requiring that a later conversion from noun be separately asserted; both source paths retain Advent < adventus.',ADV),
 (103037,1):(V,988,[(62950,0),(103036,1),(19210,0)],'Denominational adjective, original official Seventh-day Adventist Church self-name and doctrine; narrower than general movement adjective. Exact source branch Advent + -ist preserved independently of denomination and English POS conversion.',ADV),
 (150152,0):('tend:en:prefix:direction:ad',11852,[(7402,2),(7402,8)],'Independent exact count noun conference/meeting participant, native attend + -ee (role subject despite suffix), formed from attended event rather than recipient of care. Latin ad-tendere branch same as active attend even though its frozen canonical anchor is await. No coverage of passive slot1.', ['https://www.merriam-webster.com/dictionary/attendee','https://dictionary.cambridge.org/us/dictionary/english/attendee']),
 (75342,0):(I,11857,[(49346,0),(49346,1),(46969,0)],'Actual literary author-intention doctrine, treated as a family of interpretations by Carroll; stronger theory whereby intentions determine textual meaning is explicitly discussed. The frozen general wording is not an assertion that all intentionalists endorse strong determination. Native intentional + -ism, not noun intent / entente. Not psychology or historical sense.',[CAR,Y]),
 (75342,1):(I,11857,[(49346,4),(46969,5)],'Warren p.4 explicitly lists intentionalism for first act psychology sense (Brentano object directedness), NOT his second act psychology sense/general functional psychology. This is the explicitly documented aboutness adjective intentional #49346:4, not a mental commitment to a future action. Both independent scopes reach medieval intentionalis from intentio; no semantic/frequency alias to planned action.',[WAR]),
 (75342,2):(I,11857,[(49346,0),(46969,0)],'Historiographical intentionalism in original Herf and Browning accounts; Browning identifies a specifically stronger/ultra position. Keep the scope as the historical theory, not as a factual endorsement or as a claim all authors used the strongest formulation. Native intentional + -ism via shared intentio branch; separate from author-interpretation and act psychology.',[BRO,HER]),
 (75339,0):(I,11857,[(49346,0),(75342,0),(75342,2)],'Frozen generic adherent of intentionalism explicitly formed intentional + -ist. Independent YLJ count noun intentionalists for interpretive argument and Herf self-reference for historical theory. No narrower clinical or psychological frequency claim or assumption all adherents use same proposition.',[Y,HER]),
 (1183216,0):(I,11857,[(49346,0),(46969,0)],'General additional-to-intended adjective grounded independently by Oxford definition cited in Springer original research; source explicit first English preter- + intentional. Do not map the distinct later crime slot or transfer law data. Exact intentionalis < intentio branch.', ['https://link.springer.com/article/10.1007/s00146-024-02007-w'])
}
H={
 (150152,1):'Independent attendee sources verify active event attendee, not person receiving attendance or care; parallel donor still attend, no exact recovery of passive role.',
 (213320,0):'Original Jesuit Educational Quarterly uses intentness of purpose/concentration and native adjective intent + -ness. The active TEND entente anchor is an exact noun legal/general intention, not evidence that the frozen adjectival intent donor can bind to the same registered model instead of historical intentus; keep the documentary adjective route without transfer.',
 (370044,0):'Native non- + intentional and exact original positive standalone are clear, but frozen exact equivalence with unintentional fails for an original sense explicitly distinguished from both intentional and unintentional (Knobe). Require independent substantiation of the exact archived synonym reading, not mere negation/general shape.',
 (1183216,1):'Later specialized criminal-law usage influenced by Portuguese/Spanish per frozen archive. English preter- + intentional is anchored for the general sense only; exact modern donor route and transfer from legal translation not established.',
 (222988,0):'Frozen re- + invention suggests existing nominal model; event noun reinventing may independently form from reinvent (+-ion) with historical inventus/direction:in anchor. Cambridge attests exact semantics, not direction; retain both until an authoritative formative account.',
 (222988,1):'State noun exact reading is distinct from activity; re- + invention versus reinvent + nominalizer not independently resolved and neither frequency nor model can carry over.',
 (27200,0):'Frozen documented native Latin circumventiō versus verb circumvent < Latin circumveniō, with action nominal -tiō after root. Existing EN registry has only verb circum, no authorised exact circumvention nominal model; shared root/prefix insufficient.',
 (27200,1):'Same Latin circumventiō historical noun with fraud/deception scope distinguished from ordinary bypass; no authorised active exact nominal carrier and no arithmetic transfer.'
}
T='stage643_v181_reconciled_census'
K='stage643_current_recorded_pool'
V294='stage643_v294_effective_scope_formation'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:tend'),('en','et11:family:ven')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V294+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if t in H:
   hold.append(dict(d0,blocker=H[t]));continue
  cm,ix,donors,an,urls=S[t];cm='stage643:model:'+cm
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(K,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(11,8)
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V294,formation_only_rows=out,unresolved_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
