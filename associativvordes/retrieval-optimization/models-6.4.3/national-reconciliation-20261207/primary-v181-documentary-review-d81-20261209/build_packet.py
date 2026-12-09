import glob,sqlite3,json,hashlib
import validator as v
q={ (r['family'].split(':')[-1],*r['slot']['source'][1:3]):r for r in v.load('remaining.jsonl.gz')}
def row(k,**kw):
 x=q[k]
 return dict(canonical_changes=False,reference=x['reference'],language=x['language'],family=x['family'],census_key=x['census_key'],source=x['slot']['source'],**kw)
def save(p,rows):
 open(p,'w').writelines(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows)
db=sqlite3.connect('file:'+glob.glob('/workspace/scratch/61b362d85208/interal643-recovery-input/rank-corpes-luminiscencia.*/index.sqlite')[0]+'?mode=ro',uri=True)
k=('ocul',35035,1)
m='stage643:model:ocul:en:prefix:direction:in'
family,lang,p=db.execute('SELECT family,language,payload FROM model WHERE id=?',(m,)).fetchone()
assert (family,lang)==(q[k]['family'],q[k]['language'])
candidates=[j for j in json.loads(p)['candidates'] if j['word']=='inoculate']
assert len(candidates)==1 and len(candidates[0]['scopes'])==1
new=[row(k,model_reference=m,anchor_reference='inoculate',anchor_membership=candidates[0]['scopes'][0],anchor_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),route='IUPAC Gold Book attests the exact microbiological sense of the action noun in the archived scope; Webster’s New World confirms that scope and explicitly gives Latin inoculatio. Earlier V181 evidence establishes inoculatio from the inoculare branch. This is a purely lexical same-model result, not the separate metonymic material noun and not a procedural account.',source_urls=['https://goldbook.iupac.org/terms/view/I03053','https://www.collinsdictionary.com/dictionary/english/inoculation','https://www.oxfordlearnersdictionaries.com/definition/english/inoculate'])]
held=[
 row(('merc',133145,0),status='primary_sale_attestations_use_noun_not_archival_verb',reason='SEC issuer disclosure and EU report attest the exact economic setting but use a different selling verb with aftermarket as noun. Independent attributive participial use describes third-party equipment, not a sale. Do not repair part of speech or broaden meaning.',source_urls=['https://www.sec.gov/Archives/edgar/vprr/0704/07049265.pdf#page=10','https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=celex%3A52026SC0174','https://www.youtube.com/watch?v=XEPzjoTnGaY&t=958s']),
 row(('curr',81514,0),status='two_independent_literal_witnesses_are_nouns',reason='Maury and Woods Hole independently demonstrate the literal hydrological noun. Neither witnesses the exact archived verb. Attested figurative verbs do not fill the gap.',source_urls=['https://upload.wikimedia.org/wikipedia/commons/9/9d/The_physical_geography_of_the_sea_%28IA_physicalgeograph621maur%29.pdf#page=195','https://www.whoi.edu/ocean-learning-hub/ocean-topics/how-the-ocean-works/ocean-circulation/currents-gyres-eddies/']),
 row(('da',70832,0),status='firsthand_standardization_account_not_intact_constituent',reason='A late first-person colleague memoir attributes the proposed technical name to Witt on the model of Kartei; a contemporaneous parliamentary report independently places the DIN draft, but does not confirm the attribution. Modern specialist sources explicitly describe a blend of Daten and Kartei. None provides an intact Daten constituent or authorization of a new model ID.',source_urls=['https://bertalsblog.blogspot.com/2011/11/erinnerungen-drei-arbeitskollegen-unter.html','https://dserver.bundestag.de/btd/05/040/0504094.pdf#page=37','https://www.fernuni-hagen.de/ps/oer/K10V1m-screen.pdf#page=93','https://www.ifp.uni-stuttgart.de/dokumente/Dissertationen/C428-Eisele.pdf#page=81']),
 row(('ordin',6536627,0),status='early_classical_compound_and_phrasal_origin_alternative',reason='Cicero and Varro attest the compound adjective in Latin. The Académie independently describes formation after extra ordinem, so Duden’s constituent analysis does not prove that the already formed ordinarius was the first derivative for this item. No authority for a new ID; retain ambiguity rather than force the nearest model.',source_urls=['https://www.lateinlex.de/?call=Puc&permalink=Cic_orat_Verr_II_1_39','https://penelope.uchicago.edu/Thayer/L/Roman/Texts/Varro/de_Re_Rustica/2%2A.html#1.28','https://www.dictionnaire-academie.fr/article/A9E3585','https://www.duden.de/rechtschreibung/extraordinaer'])
]
known={v.indexkey(x) for path in ('d1.gz','d2.jsonl','all79.jsonl') for x in v.load(path) if path!='d2.jsonl' or x.get('research_status')=='documented_model_reference'}
keys=[v.indexkey(x) for x in new+held]
assert len(keys)==len(set(keys)) and set(keys).isdisjoint(known)
save('d81-proof-extension.jsonl',new)
save('held81.jsonl',held)
