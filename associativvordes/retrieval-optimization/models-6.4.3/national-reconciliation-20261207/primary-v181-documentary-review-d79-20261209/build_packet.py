import glob,sqlite3,json,hashlib
import validator as v
q={ (r['family'].split(':')[-1],*r['slot']['source'][1:3]):r for r in v.load('remaining.jsonl.gz')}
def row(k,**kw):
 x=q[k]
 return dict(canonical_changes=False,reference=x['reference'],language=x['language'],family=x['family'],census_key=x['census_key'],source=x['slot']['source'],**kw)
def save(p,rows):
 open(p,'w').writelines(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows)
db=sqlite3.connect('file:'+glob.glob('/workspace/scratch/61b362d85208/interal643-recovery-input/rank-corpes-luminiscencia.*/index.sqlite')[0]+'?mode=ro',uri=True)
def model(k,m,word,route,urls):
 family,lang,p=db.execute('SELECT family,language,payload FROM model WHERE id=?',(m,)).fetchone()
 x=q[k]
 assert (family,lang)==(x['family'],x['language'])
 candidates=[j for j in json.loads(p)['candidates'] if j['word']==word]
 assert len(candidates)==1 and len(candidates[0]['scopes'])==1
 return row(k,model_reference=m,anchor_reference=word,anchor_membership=candidates[0]['scopes'][0],anchor_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),route=route,source_urls=urls)
new=[
 model(('form',82135,1),'stage643:model:form:en:prefix:together:con','conform','The Protein Data Bank glossary and the published primary study separately attest the protein-state meaning of conformer. IUPAC also defines the term using conformation itself, supporting the same registered conform- branch; retain the exact protein-state scope alongside, not merged into, the independently reviewed chemical scope. Lexical evidence only.',['https://www.rcsb.org/docs/general-help/glossary','https://pmc.ncbi.nlm.nih.gov/articles/PMC2265533/','https://doi.org/10.1515/pac-2018-1010']),
 model(('vac',9035032,0),'stage643:model:vac:de:latin-pivot:vacuus','Vakuum','The bilingual dictionary explicitly supplies the exact German noun. The German compound retains the entire Vakuum constituent; Duden documents that intact base from Latin vacuum, neuter of vacuus. No decision about a historical calque versus parallel lexical formation, and no technical analysis.',['https://www.dict.cc/?s=vacuum+bomb','https://www.duden.de/rechtschreibung/Vakuum']),
 model(('ten',290975,0),'stage643:model:ten:en:prefix:together:con','containment','The National Academies glossary explicitly attests the laboratory safety noun and the USDA thesaurus independently recognizes the containment sense. The dictionary word-formation entry separates bio- and containment, keeping the full existing English TEN constituent. Only this public biosafety sense is resolved, not other meanings or procedures.',['https://www.ncbi.nlm.nih.gov/books/NBK209346/','https://lod.nal.usda.gov/nalt/en/page/132568','https://www.dictionary.com/browse/biocontainment'])
]
held=[
 row(('nasc',551377,0),status='precise_legal_sense_documented_with_form_loss',reason='Bracton attests Latin nativa in the exact legal classification and the Anglo-Norman Dictionary attests the female-serf meaning and English-related spellings. Brachet expressly describes loss of t from nativus in the French development. Etymological relation alone cannot authorize admission of the deformed form; not a distinct etymon.',source_urls=['https://amesfoundation.law.harvard.edu/Bracton/Unframed/Latin/v2/30.htm','https://anglo-norman.net/entry/naif','https://upload.wikimedia.org/wikipedia/commons/e/e7/An_etymological_dictionary_of_the_French_language_%28IA_etymologicaldict00bracrich%29.pdf#page=387']),
 row(('vac',11264,0),status='independent_lexicography_supports_related_but_deformed_route',reason='OED and TLFi support separate reconstructed forms that trace to or remodel the vacuus branch. Their exact reconstructions do not entail an undeformed route to this English record; the relationship is not an unrelated etymon.',source_urls=['https://doi.org/10.1093/OED/1162984751','https://www.cnrtl.fr/definition/vide/nom']),
 row(('st',126072,0),status='textile_trade_route_not_proof_of_toponymic_formation',reason='The Tudor customs-based study adds evidence of textile trade from Stade to London. This does not establish that the specific later textile noun derives from that town; the original dictionary explicitly qualifies the proposed lexical origin.',source_urls=['https://www.cambridge.org/core/services/aop-cambridge-core/content/view/38C5B47DF12F98E1256919704DB7C55F/9781107034020c1_17-44.pdf/great_man_of_buckinghamshire_the_lord_mayor_the_benefactor_and_the_moneylender.pdf#page=4','https://wehd.com/88/Stade4.html']),
 row(('salv',31017,0),status='independent_nickname_evidence_no_origin_or_material_scope',reason='The public health vocabulary sources independently attest Sally as a nickname, but neither establishes that it refers only to the material form specified in the archive or identifies the naming etymon. No transfer from homographs.',source_urls=['https://www.release.org.uk/drugs/mda/history/','https://ntakd.lrv.lt/uploads/ntakd/documents/files/35362%20NTAKD%20naujos%20medziagos_2017%2011%2016%20galutinis.pdf#page=24'])
]
supplement=[row(('ag',1160899,3),status='supporting_primary_authorial_naming_already_counted',source_urls=['https://institut-wolfgang-renner.de/IWR1PDF/ZAHNMED/PDF1/Andresen1936a.pdf#page=7','https://doi.org/10.1093/ejo/26.3.293'],scan_sha256='0cbad007276fc0b00666ca6f8faed8f5fcae635a3d3e2c47bd08cc6a2ccd00a1',locator='Andresen & Häupl (1936), German Leipzig edition, printed Introduction p. 1 / PDF page 7',route='The original authors explicitly motivate Aktivator with the verb aktiviert and contrast it with Transformer and Umformer. Cozza et al. p. 293 preserves the same naming explanation; Meissner paraphrases it. Exact dental scope and existing model only.')]
known={v.indexkey(x) for path in ('d1.gz','d2.jsonl','all78.jsonl') for x in v.load(path) if path!='d2.jsonl' or x.get('research_status')=='documented_model_reference'}
assert all(v.indexkey(x) in known for x in supplement)
keys=[v.indexkey(x) for x in new+held]
assert len(keys)==len(set(keys)) and set(keys).isdisjoint(known)
save('d79-proof-extension.jsonl',new)
save('held79.jsonl',held)
save('d79-evidence-supplement.jsonl',supplement)
for ordinal in (2,3):
 held.append(row(('st',126069,ordinal),status='historical_sense_exact_stadium_registry_missing',reason='NED Stade I separately documents the exact historical scope in section 2 and identifies the stadium branch. The immutable English ST registry has no stadium or stadion model; do not merge it into the listed statio or stabilis alternatives.',source_urls=['https://wehd.com/88/Stade1.html']))
held.append(row(('st',126069,4),status='exact_uk_glacial_definition_donor_not_proven',reason='The JNCC glossary independently attests the exact glacial readvance sense. The early French prose uses stades within a retreat sequence and does not attest the precise English lexical borrowing or its direction. Keeps D76 hold.',source_urls=['https://data.jncc.gov.uk/data/903fd1b7-ebe2-45b8-a69e-8f37934c5560/gcr-v25-quaternary-northern-england-refs-gloss-index.pdf#page=105','https://www.shf-lhb.org/articles/lhb/pdf/1912/11/lhb1912065.pdf#page=3']))
keys=[v.indexkey(x) for x in new+held]
assert len(keys)==len(set(keys)) and set(keys).isdisjoint(known)
save('held79.jsonl',held)
