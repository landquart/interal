"""Immutable exact DE SAL/AG/FAC source joins, never admission or rank decisions."""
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
assert sha(np)=='c664e9d2d1f5c827726f5459fcf2258570e9de6f8b14534ddcaaac8a3bb8c842'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
A='stage643:model:ag:de:'
R=A+'prefix:back:re:postroot:action:tion'
F='stage643:model:fac:de:'
SAL='stage643:model:sal:de:prefix:direction:in'
D='https://www.duden.de/rechtschreibung/'
S={
 (36993,0):(R,1566,[(12098,2)],'Native historical French réactionnaire from French réaction rather than directly derived in German from Reaktion. Exact same noun action -tion family-facing element supported by original TLFi explicit réaction + -aire and Duden German term: no generic inference from spelling Reaktion, and distinct from reaktiv/quality iv. Merely structural German Reaktion+-är remains an analysis, not replacement of French borrowing.',[D+'reaktionaer','https://www.cnrtl.fr/etymologie/r%C3%A9actionnaire','https://www.cnrtl.fr/etymologie/r%C3%A9action']),
 (244647,0):(A+'latin-pivot:actus',1572,[(4606,2)],'Duden explicitly after French actualité and zu aktuell; native edition records French influence via Medieval Latin actualitas, and its own donor aktuell explicitly French actuel < Latin actualis. Both preserve actual- towards registered actus, not actio or historical Naked Akt, and exact temporal-salience scope is not a synonym of aktueller Stand in all contexts.',[D+'Aktualitaet',D+'aktuell','https://www.cnrtl.fr/etymologie/actualit%C3%A9']),
 (1233393,0):(R,1566,[(12098,0)],'Exact excessive-reaction noun formed on the existing German Reaktion, attested in original Bundesbank study directly contrasting under- and overreaction to market information. The productive initial Über- outside Reaktion cannot replace re- plus postroot action -tion; distinguish political noun and chemistry.',[D+'Reaktion','https://www.bundesbank.de/resource/blob/664164/03df9a7fde60f8d08cf53254f5cab763/mL/2014-09-eigentuemerstruktur-aktienmarkt-data.pdf#page=13']),
 (684476,2):(A+'latin-pivot:actio',1561,[(60381,0)],'Positive new German historical legal Action spelling, not just Latin Actio. Bavarian legal text 1771 printed p.18 uses feminine German Action as lawsuit and gives the Latin genitive in the same context. Original German foreign-word dictionary entry literally Action gives direct Latin actio < agere and exact judicial claim; FWB supplies historical senses and attestations. No claim that dated German legal Action came from modern English; the native single etymology applies to the two separately documented ordinary action senses and cannot override original chronology. Preserve D295 slots0/1 unchanged and avoid pronunciation, rank, or membership claims.', ['https://www.koeblergerhard.de/Fontes/codexjurisbavaricijudiciarii2A-1771.pdf#page=21','https://www.e-rara.ch/download/pdf/28634835.pdf#page=11','https://fwb-online.de/lemma/action.s.1f']),
 (969577,1):(R,1566,[(12098,1)],'Native exact adjective-to-noun derivation reaktionsfähig + -keit, with earlier family-facing Reaktion (English-edition archived V52 confirms Reaktion as first component, not a transfer of those semantic proofs). Exact chemical reactivity meaning independently attested in original German reaction theory textbook and official state education syllabus. The noun Reaktion in this exact subject field is the action -tion branch, not reactionary politics or reaktiv -ivus. V52 human responsiveness remained explicitly separate; no loose family transfer or corpus inference.', [D+'Reaktion','https://api.pageplace.de/preview/DT0400.9783112769119_A50313175/preview-9783112769119_A50313175.pdf#page=11','https://assets.klett.de/assets/7a05a390/HE_Synopse_Prisma_Chemie_SI.795251.pdf#page=3']),
 (16202,0):(F+'latin-pivot:factor',1213,[(8025,0),(8025,1)],'Native determinative compound klirr(en) + Faktor; Duden explicitly acoustic signal distortion measure and factor origin Latin factor. Formative stays the measured factor branch, not factual factum, effectus or the causal reading of active Faktor. No technical equivalence claim between distortion coefficient and any ordinary factor or IPM transfer.', [D+'Klirrfaktor',D+'Faktor'])
}
H={
 (123789,0):('V80 exact prior metaphor hold; Duden supports the Kabel- complex and -salat metaphor but cannot resolve competing historical salata vs insalare routes and exact donor dish vs active leafy sense. No repeated count or unconditional wrong-model/rank exclusion.',[D+'Kabelsalat',D+'_salat']),
 (243255,0):('V80 exact prior metaphor hold. Duden demonstrates productive figurative -salat, not adoption authority or a new answer to historical prefix uncertainty.',[D+'_salat']),
 (1216365,0):('V80 exact prior metaphor hold; Duden confirms incoherent speech but it does not resolve Salat culinary-donor versus admitted leafy-sense route.',[D+'Wortsalat',D+'_salat']),
 (230142,0):('V21 conditional exact culinary donor remains; Hotel Waldorf-Astoria naming and prepared dish are secure, but an independent decisive prefix or exact archive donor was not obtained.',[D+'Waldorfsalat',D+'Salat_Speise']),
 (345227,0):('V21 conditional exact culinary donor remains. Exact Duden counter Salattheke fits, but does not disambiguate surviving root/prefix from culinary dish Salat (not the admitted raw leafy food scope).',[D+'Salatbar',D+'Salat_Speise']),
 (345227,1):('Original Celle reporters use Salatbar for independent owned establishment, distinct from Duden counter. Preserve native exact scope and shared culinary component but no certified model due V21 prefix/donor gate.', ['https://www.cz.de/lokales/celle-lk/wer-kommt-wer-geht-rueckblick-auf-die-entwicklung-der-celler-innenstadt-2024-Y5MCEJWQZBCWLALBS4WALTG5GM.html',D+'Salatbar']),
 (969577,0):('General human/institutional responsiveness is already independently documented by V52 as exact narrower legacy dictionary slot. EU primary evidence is only supplemental; do not count the same reading again on newer source edition or automatically reinstate retired bare prefix.', ['https://eur-lex.europa.eu/legal-content/DE/ALL/?uri=celex%3A32019R1896']),
 (6673,0):('Duden proves Treibhaus + Effekt in general climate mechanism sense; UBA distinguishes existing natural atmospheric heat retention from an increase in temperature after more emissions. The archived gloss alone does not preserve that exact distinction; record candidate effectus-derived existing FAC ex- route without exact whole-slot promotion.',[D+'Treibhauseffekt',D+'Effekt','https://www.umweltbundesamt.de/service/glossar/treibhauseffekt']),
 (6673,1):('The original UBA enhanced human-caused greenhouse effect produces warming; that is not exact identity with the result itself. The compound carrier Effekt is sound despite incomplete scope, no model count before exact metonymic evidence.',[D+'Treibhauseffekt',D+'Effekt','https://www.umweltbundesamt.de/service/uba-fragen/wie-funktioniert-der-treibhauseffekt']),
 (427742,1):('V31 independent IDS supports tense slot0 only, not the added native reading of the individual verb. Retain the prior exclusion from that proof; no transfer from ordinary adjective perfekt.', ['https://grammis.ids-mannheim.de/terms/view/192',D+'Perfekt'])
}
T='stage643_v181_reconciled_census'; V='stage643_v297_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('de','et11:family:ag'),('de','et11:family:sal'),('de','et11:family:fac')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference'],(st['source'],exact(l,i),ss['glosses'])
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if l in (123789,243255,1216365):
   sr,=z['all_prior_source_roles']
   prev,ph=payload(sr['table'],'model=? and reference=? and reading=?',(SAL,ref,sr['key']))
   assert ph==sr['sha256'] and prev['classification']=='hold_exact_salat_donor_or_sense_branch'
  if l in (230142,345227):assert 'first_prefix_still_subject_to_distinct_donor_routes' in z['all_prior_source_roles'][0]['classification']
  if l==969577:
   pr,=z['all_prior_source_roles']
   prev,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   assert ph==pr['sha256'] and 'without projecting the separate chemical reactivity reading' in prev['underlying_source']['source_role_summary']
   d0['untouched_V52_sha256']=ph
  if l==427742:
   pr,=z['all_prior_source_roles']; prev,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   assert ph==pr['sha256'] and prev['verified_frozen_grammar_reading']['slot']==0
  if t in H:
   bl,urls=H[t];hold.append(dict(d0,blocker=bl,publisher_links=urls));continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  if t==(684476,2):
   g=[]
   for jj in (0,1):
    pr,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,jj)).fetchall()
    assert pr[:2]==(cm,'documented_formation_admission_separate') and json.loads(pr[2])['source']==exact(l,jj)
    g.append([jj,h(pr[2])])
   d0['unchanged_D295_Action_other_readings']=g
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(6,10),wanted
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
