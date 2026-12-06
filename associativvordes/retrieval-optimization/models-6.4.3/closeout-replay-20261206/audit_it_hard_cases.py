"""Enumerate held Italian scopes against exact snapshot and all validated Italian deltas, no owner changes."""
from recover import *
from collections import Counter
import csv
replay=Path(sys.argv[1])
docs={x['scope'] for x in map(json.loads,gzip.open(T/'it-reviewed-15-cohorts.ndjson.gz','rt'))}
TH='https://publikationen.badw.de/en/000924312/000924312%5BCC%20BY-NC-ND%5D%7BThLL%20vol.%2006%2C3%20col.%202389%E2%80%932780%20%28h%E2%80%93hieranthemis%29%7D.pdf#page=131'
P='https://www.treccani.it/vocabolario/'
FRA='https://www.cnrtl.fr/etymologie/'
comments={
10756:('sense_conflict','facsimile scope is an explicit adjective, not the noun reproduction. Recipient publishers establish noun fac + simile, but frozen exact adjective analysis gives alternative Latin factum simile. Need a historical adjective entry or archive correction; no sibling transfer.',[P+'facsimile/']),
1357:('sense_conflict','Same exact adjectival archive head as 10756, now relative to fac rather than simil. No cross-family conclusion until the exact adjective source is established.',[P+'facsimile/']),
12966:('historical_model_conflict','Italian Treccani says direct Latin puritas, while ordinary donor English Puritan has a distinct formative -itan (possible earlier Romance -ain and biblical orthography). Do not apply English native sibling blindly.',[P+'puritano/','https://www.oed.com/dictionary/puritan_n']),
12967:('historical_model_conflict','Italian follows puritano. Distinction -itas vs independent -itan is inherited from unresolved 12966; not a new suffix-first decision for -esimo.',[P+'puritanesimo/',P+'puritano/']),
13060:('historical_model_conflict','Milanese panatón as direct augmentative of pan is supported by a 1606 head and Italian historical scholarship; RAE/OED analyze the standard Italian form via panetto. Italy is better evidenced for direction; decisive resolution requires matching first dialect morphological suffix vs separate modern re-formation, not counting a 19th-century harmonized spelling as proof.',[P+'panettone/','https://vocabolario.atliteg.org/lemmario/panettone/10725','https://dizionario.internazionale.it/parola/panettone','https://temporalraeweb.rae.es/dhle/panet%C3%B3n']),
13153:('historical_morphology_conflict','Primary 1905 paper establishes the naming of Carnitin; direct carne suggested by Treccani, while -itin, -it + -in and analogy with distinct earlier Karnin have not been adjudicated as the first meaningful formative. Do not equate distinct historical substances.',[P+'carnitina/','https://www.fda.gov/media/144094/download#page=37','https://runeberg.org/physchemde/0559.html']),
1383:('sense_or_pos_conflict','Archive gloss relativo alla pace individuale o esterna is adjective-like. Pacif_icazione is attested as a noun, but no exact adjective witness at that locator; do not overwrite or map to the noun as a different sense for fac.',[P+'pacificazione/']),
8575:('sense_or_pos_conflict','Same adjective-like archive gloss and noun mismatch as 1383 for pac; no automatic sibling link.',[P+'pacificazione/']),
3736:('historical_model_conflict','Exact recipient religious sense. Treccani and De Agostini describe de- + Latin dicare, intensive of dicere. Existing English classification is de- against a primary dic root, before comparison of first significant formative as chronological or merely compositional. Preserve cross-language consistency: no new model until first-element convention for Latin vocalic stem/independently lexicalized intensive is adjudicated.',[P+'dedicare/','https://www.sapere.it/dizionario/italiano/dedicare/','https://cld.bbaw.de/lemma/lat/dico','https://logeion.org/dedico']),
4389:('sense_conflict','Archive indicates French geographic défluent (distributary arm); noun exact frozen record lacks independent sense and dictionary confirms water flowing out or effluent in neighboring technical uses. Need an explicit matching distributary sense or source fix.',[P+'effluente/','https://fr.wiktionary.org/wiki/d%C3%A9fluent']),
5313:('historical_model_conflict','Recipient ereditare continues Latin hereditare. ThLL VI.3 2643 lines 52–55 expressly from hereditas, implying earlier -itas. Gaffiot and Lewis–Short separately list heres, implying a direct verbal branch. Both hypotheses remain until specialist evidence or explicit source resolution.',[P+'ereditare/',TH,'https://fr.wikisource.org/wiki/Page:Gaffiot_-_Dictionnaire_illustr%C3%A9_Latin-Fran%C3%A7ais.djvu/750','https://logeion.org/heredito']),
5316:('historical_model_conflict','Ereditabile from ereditare after its earlier first component; shares 5313 conflict and is not on another historical branch. -abile cannot be claimed as first while either older path remains.',[P+'ereditare/',TH]),
5792:('owner_root_boundary','Treccani derives Italian giustizia from Latin iustitia, from iustus. The owner explicitly distinguishes just and jur. No model under jur; this row needs controlled membership decision reconciliation, not an ordinary assignment.',[P+'giustizia/']),
}
for n in (8054,8055,8056,8057):
 comments[n]=('owner_root_boundary','Recipient derives through navigare, formed in Latin with navis and agere; the owner explicitly distinguishes nav and navig. Do not add a derivative model in nav or migrate the stage without an explicit membership-layer decision. The separate Italian nave-faro family assignment uses nave/navis directly.',[P+'navigare/',P+'nave/'])
b=Batch(replay)
rows=[]
for x in map(json.loads,gzip.open(replay/'plan/work.jsonl.gz','rt')):
 if x['language']!='it' or x['scope'] in docs:continue
 id=x['scope']; family=x['family']
 if x['protected']:
  status='protected'; why='Protected, track separately; no attempt to modify.'; links=[]
 elif id.startswith('et11:'):
  n=int(id.split(':')[-1]); a=b.archive(n); s=a['effective_state']
  if s=='derivative_working_only':status,why,links=comments[n]
  elif s=='role_unresolved':status,why,links='role_unresolved','Archived lexical-role classification is unresolved; do not reinterpret as derivative_working_only or alter membership. Verify an independently decided role before modelling.',[]
  elif s=='owner_scope_retained':status,why,links='owner_scope_retained','Owner-retained archive scope: using it as a new ordinary model receipt would bypass the owner lineage/alias gate. Leave scope unchanged.',[]
  else:raise ValueError((n,s))
 else:
  assert x['word']=='donare';status,why,links='owner_family_base_role','Special owner-family scope in don explicitly has no automatic transfer from old da. A don base vs derivative decision is required; do not copy previous da model.',[P+'donare/']
 rows.append(dict(x,status=status,evidence_links=links,reason=why))
counts=Counter(r['status'] for r in rows)
out={'stage':'6.4.3','language':'it','scope_count':len(rows),'count_by_status':counts,
 'replay_index_sha256':F(replay/'index.sqlite'),'replay_work_sha256':F(replay/'plan/work.jsonl.gz'),'validated_delta_sha256':F(T/'it-reviewed-15-cohorts.ndjson.gz'),
 'global_completion_claim':False,'rows':rows,
 'frozen_source_pins':{
   'frozen Italian-native edition': '075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80',
   'Italian entries in frozen English edition (exact 6.4.2 raw digest matched)': 'edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63',
   'ThLL VI.3 2643 evidence clip': F(T/'thll-heredito-column-2643.png')}}
dest=Path(sys.argv[2])
dest.write_text(C(out)+'\n')
print(F(dest), len(rows), counts)
