"""Preserve v3, add exact later receipts and newly located evidence, recompute rank impact."""
from recover import *
from collections import Counter
after,rank_path=map(Path,sys.argv[1:]); rank=json.load(open(rank_path))
doc=json.load(open(T/'italian-open-case-audit-v3.json'))
doc['previous_audit_sha256']=F(T/'italian-open-case-audit-v3.json')
doc['validated_delta_sha256']=F(T/'it-reviewed-18-cohorts.ndjson.gz')
doc['current_rank_sha256']=F(after/'rank/model-audit.jsonl.gz')
doc['finite_impact_sha256']=F(rank_path)
m={int(x['scope'].split(':')[-1]):x for x in doc['rows'] if x['scope'].startswith('et11:')}
fixes={
12966:('Treccani indicates English borrowing or French mediation, with ultimate puritas; CNRTL explains English Puritan via puritas. Historic SAOB independently offers Latin purus OR puritas. The project already documents English -itan as a first formative; do not silently select inconsistent Roman-route model for Italian.',[
'https://www.cnrtl.fr/etymologie/puritain',
'https://dizionario.internazionale.it/parola/puritano',
'https://svenska.se/?activeTab=saob&id=9495344&q=puritan','https://www.duden.de/rechtschreibung/Puritaner']),
12967:('Derived from Italian puritano. Same unresolved historical first-component alternatives as 12966; -esimo is later in either route.',[]),
13153:('Treccani confirms carne, but De Mauro segments carne + -ite + -ina, Universidad de Salamanca Dicciomed segments carni + -t- + chemical -īn(a), and Random House reports historic German Carnitin as carni- + arbitrarily chosen -tin. LEI XII 301–302 confirms Italian by 1929, but does not choose first segment; original 1905 paper establishes the naming of Carnitin, not validated exact segmentation. Distinct Karnin substance is not a source for input. Exact first component remains genuinely contested.',[
'https://dizionario.internazionale.it/parola/carnitina','https://dicciomed.usal.es/palabra/carnitina',
'https://www.collinsdictionary.com/us/dictionary/english/carnitine',
'https://stampa.lei-digitale.it/pdf/LEI%20XII%20%28%2Acardeus%20-%20katl-%29.pdf#page=151']),
3736:('Exact sacred recipient, Treccani. ThLL V.1 col. 257 explicitly de + dicāre, compares Oscan dadíkatted. Treccani describes first-conjugation dicāre as an intensive of dīcere; original Dupraz pp20–21 describes the Italic verbal stem as denominal from the inherited root noun *-diḱ-, later reinterpreted as intensive, and considers the late compound as a plausible derivation from abstracted dicāre. Frozen et11:element:dic is form dic meaning «говорить», with no exact Latin lexeme pivot specified. First lexical component vs prefix -de requires that precise methodological distinction. Two read-only ranking scenarios retained; no unique binding and no copied English de-.' , rank['families']['dic']['source_links']),
}
for n in (10756,1357):
 fixes[n]=('Exact frozen kaiki head is adjectival fatto a somiglianza, not the noun reproduction. Independent Treccani, De Mauro, Accademia della Crusca and Ministry of Culture glossary attest noun fac + simile, or distinct adjective facsimilare; attributive noun usage does not establish a separate lexical adjective. Native exact adjectival record instead offers factum simile, which is not the independent modern noun formation; do not change the scoped POS or import sibling proof.',[
 'https://dizionario.internazionale.it/parola/facsimile','https://kaikki.org/itwiktionary/Italiano/meaning/f/fa/facsimile.html'])
for n,(why,links) in fixes.items():
 m[n]['reason']=why;m[n]['evidence_links']=list(dict.fromkeys(m[n]['evidence_links']+links))
cursor={x['scope']:x for x in map(json.loads,gzip.open(after/'rank/pending-ranking-impact.jsonl.gz','rt'))}
cleared={I(1383),I(8575),I(4389)}
doc['documentary_closures_since_v3']={k:item for k,item in rank['families'].items() if item['scope'] in cleared}
doc['rows']=[r for r in doc['rows'] if r['scope'] not in cleared]
for r in doc['rows']:
 r['current_finite_ranking_impact']=cursor.get(r['scope'])
doc['count_by_status']=Counter(r['status'] for r in doc['rows']);doc['scope_count']=len(doc['rows'])
assert doc['scope_count']==24
doc['ordinary_formation_or_root_boundary_hold_count']=14
doc['historical_or_pos_evidence_hold_count']=9
doc['owner_root_boundary_count']=5
file=T/'italian-open-case-audit-v4.json';file.write_text(C(doc)+'\n');print(F(file),doc['count_by_status'])
