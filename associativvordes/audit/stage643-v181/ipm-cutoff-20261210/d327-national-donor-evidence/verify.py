"""PIN exact national evidence without mutation or migration of frequency data."""
from pathlib import Path
import hashlib,json,sqlite3,sys
def H(x):return hashlib.sha256(x.encode()).hexdigest()
idx=Path(sys.argv[1])
c=sqlite3.connect(idx.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
c.execute('pragma query_only=ON')
V='stage643_v326_effective_scope_formation';C='stage643_v181_reconciled_census'
def rows(language,family,refs):
 r={}
 for ref in sorted(refs):
  id,p=c.execute(f"""select id,payload from {C} where json_extract(payload,'$.language')=? and json_extract(payload,'$.family')=? and json_extract(payload,'$.reference')=?""",(language,'et11:family:'+family,ref)).fetchone()
  z=json.loads(p)
  for n,s in enumerate(z['slots']):
   assert (k:=c.execute(f'select exact_whole_slot_model,exact_whole_slot_status from {V} where census_id=? and source_slot=?',(id,n)).fetchone())
   if k!=(None,'undecided'):continue
   r[ref+'#'+str(n)]={'census_id':id,'source_slot':n,'census_SHA':H(p),'source':s['source'],'gloss':s['glosses']}
 return r
sal=rows('de','sal',[w+'\tnoun' for w in ['Buchstabensalat','Kabelsalat','Salatbar','Waldorfsalat','Wortsalat']])
assert len(sal)==6
st=rows('en','st',['unstable\tverb'])
assert len(st)==1 and st['unstable\tverb#0']['source'][1:3]==[44482,0]
assert st['unstable\tverb#0']['census_SHA']=='cdc507b7084d35897a1d044cb91c440553fb3c8716036b227442dc737a26eef6'
sub=rows('en','trah',['subcontract\tnoun','subcontract\tverb'])
assert len(sub)==2
scr=rows('de','scrib',[w+'\tnoun' for w in ['Abschrift','Mitschrift','Niederschrift']])
assert len(scr)==4
all_st_models=[r[0] for r in c.execute("select id from model where family='et11:family:st' order by id")]
assert not any('stabulum' in x.casefold() or 'bulum' in x.casefold() for x in all_st_models)
scr_ids=[r[0] for r in c.execute("select id from model where language='de' and family='et11:family:scrib' order by id")]
assert len(scr_ids)==10 and not any(x.endswith((':ab',':mit',':nieder')) for x in scr_ids)
for model in ['stage643:model:sal:de:prefix:direction:in','stage643:model:trah:en:latin-pivot:contractus','stage643:model:trah:en:prefix:together:con']:
 assert c.execute('select 1 from model where id=?',(model,)).fetchone()==(1,)
q='stage643:model:sal:de:prefix:direction:in'
pool={}
for r,p in c.execute('select rank_table,payload from stage643_current_recorded_pool where model=? order by rank_table',(q,)):
 d=json.loads(p);assert d['representative_F_lower'] is None and d['strict_recorded_representative'] is None
 pool[r]=dict(payload_SHA=H(p),status=d['status'])
assert len(pool)==2
out=dict(
 parent='D326-national',
 unchanged=dict(formation_queue=137,production_changed=False,canonical_membership_changes=0,rank_changes=0,source_interval_changes=0),
 german_sal=dict(slots=sal,active_model=q,pool=pool,
  regional_historical_witnesses=[
    {'url':'https://corpus.atliteg.org/testi/refettorio/1148?p=6&parola=salata','scope':'Friuli-Venezia Giulia, 1526, printed p.6: salata, a dish of herbs alongside boiled food, not the action of salting.'},
    {'url':'https://corpus.atliteg.org/testi/refettorio/1148?p=7&parola=insalata','scope':'Same edition and regional text, p.7: insalata as a dish based on capers or herbs, not merely a different contemporary gloss.'},
    {'url':'https://locusglobus.it/documenti/lingua/Ermolao-Paoletti-Dizionario-tascabile-Veneziano-Italiano-Andreola-Venezia-1851.pdf#page=272','scope':'Paoletti separates Venetian salada (insaladura), salata (insalata) and salar (both salare and insalare), evidence against collapsing all similar spellings into one exact formative.'}],
  alternative_accounts=[
    {'url':'https://lautwandel.de/lemma/salat/pfeifer_etym?formid=PF_Salat','scope':'Explicit German loan from salata, the older byform of insalata, with respective verbs salare and insalare; both culinary and later figurative German developments stay in one history.'},
    {'url':'https://www.duden.de/rechtschreibung/Salat_Speise','scope':'Names dialectal salata in place of insalata and gives the insalare route.'},
    {'url':'https://www.cnrtl.fr/etymologie/salade','scope':'French, not direct German evidence: historical northern Italian salada/salata loan with both salare and insalare as parallel historical chains.'}],
  result='New same-edition regional attestations strengthen the donor-level coexistence, but not the origin of one form from the other or the exclusive in- hypothesis in German. Keep the owner-established leaf reading separate from these exact dish/figurative readings. No rank conclusion.'),
 english_stabulum=dict(slots=st,registered_model_present=False,
   sources=[{'url':'https://www.gutenberg.org/cache/epub/15443/pg15443-images.html','scope':'W. E. Doubleday, The Heiress of Haddon, eighth edition transcription, chapter XVI. The animal is housed, the rider orders it out, and it is unstabled and brought to the door; passive release verb, not an attributive negative adjective.'},
    {'url':'https://books.google.com/books/about/The_Heiress_of_Haddon.html?id=UbwOAAAAIAAJ','scope':'First edition publication 1889 is distinct from the inspected eighth edition; no transfer of the quote date to the first edition.'}],
   result='Attestation proven for the exact release verb; existing D157 documentary stabulum proposal still unregistered and distinct from stabilis. No F transfer.'),
 german_scrib=dict(slots=scr,known_models=scr_ids,
   result='Historical national counterpart checks found only Transkription for the relevant German prefix lane; no exact ab, mit or nieder among active project models. Keep independent actions and derived nouns, not a bulk Schrift assignment.'),
 english_subcontract=dict(slots=sub,sources=[
   {'url':'https://www.merriam-webster.com/dictionary/subcontract','scope':'Independent exact modern giving-out verb, separate agreement noun; dictionary dates noun before the business intransitive verb.'},
   {'url':'https://www.oxfordlearnersdictionaries.com/definition/english/subcontract_1','scope':'Exact modern give-out part-of-the-work verb; not primary documentation of morphological direction.'},
   {'url':'https://www.govinfo.gov/content/pkg/USCOURTS-cofc-1_21-cv-00856/pdf/USCOURTS-cofc-1_21-cv-00856-0.pdf#page=16','scope':'Original court writing describes work divided into subcontracts and in the same context uses the word for individual agreements, so the apparent metonymy is not unambiguously a lexicalized portion separate from agreement.'}],
   result='No unconditional jump from the agreement branch or physical contracting verb into either exact slot; retain possible named paths and the independently documented subcontractor as a separate reading.'))
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
