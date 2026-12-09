import glob,sqlite3,json,hashlib
import validator as v
q={tuple(r['slot']['source'][1:3]):r for r in v.load('remaining.jsonl.gz')}
def row(k,**kw):
 x=q[k]
 return dict(canonical_changes=False,reference=x['reference'],language=x['language'],family=x['family'],census_key=x['census_key'],source=x['slot']['source'],**kw)
def save(p,rows):
 open(p,'w').writelines(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows)
c=sqlite3.connect(glob.glob('/workspace/scratch/61b362d85208/interal643-recovery-input/rank-corpes-luminiscencia.*/index.sqlite')[0])
m='stage643:model:inter:en:latin-pivot:intercipio'
p,=c.execute('select payload from model where id=?',(m,)).fetchone()
anchors=[j for j in json.loads(p)['candidates'] if j['word']=='intercept']
assert len(anchors)==1 and len(anchors[0]['scopes'])==1
common=dict(model_reference=m,anchor_reference='intercept',anchor_membership=anchors[0]['scopes'][0],anchor_payload_sha256=hashlib.sha256(p.encode()).hexdigest())
urls=['https://www.merriam-webster.com/dictionary/interceptor','https://www.dictionary.com/browse/interceptor','https://www.collinsdictionary.com/us/dictionary/english/intercept']
save('d78-proof-extension.jsonl',[
 row((165551,1),**common,route='Merriam-Webster lists the aircraft sense as a specialization of the general agent noun. Dictionary.com gives the Latin intercep- plus -tor formation, and Collins connects interceptus to intercipere. The specialist sense retains the registered earlier pivot. Lexical evidence only.',source_urls=urls+['https://www.collinsdictionary.com/dictionary/english/interceptor']),
 row((165551,2),**common,route='Merriam-Webster separately includes the missile referent in the same agent noun, including the missile-interception scope. Dictionary.com attests the Latin intercep- plus -tor formation; Collins links interceptus to intercipere. This is a separate lexical sense, not a second model or any technical analysis.',source_urls=urls)
])
save('held78.jsonl',[
 row((527868,0),status='primary_fandom_sources_clipping_confirmed_no_intact_formative',reason='Franson 1962 explicitly expands fanac to fan activity; contemporary Orion uses fanactivity and fanac side by side. These independently confirm the exact fandom noun and clipping but do not recover the removed part of the activus formative; no model link inferred.',source_urls=['https://www.fanac.org/Fannish_Reference_Works/FandBook/FandBook.html','https://www.fanac.org/fanzines/Orion/Orion29.pdf#page=32']),
 row((9714,1),status='japanese_primary_transcript_confirms_loss_of_formative',reason='Japanese Animation Studies Society transcript explicitly treats アニメ as the abbreviation of アニメーション. The clipped form lacks the -tion portion; the transcript’s quoted 1962 wording is the full form, not a dated instance of the clipping. No intact -ation model established, regardless of the English stylistic specialization.',source_urls=['https://www.jstage.jst.go.jp/article/jjas/19/2/19_55/_pdf#page=6','https://www.tandfonline.com/doi/abs/10.1080/17564905.2025.2610168']),
 row((308649,0),status='exact_synonym_not_independently_established',reason='General dictionary mirrors repeat the archive, not independent evidence. Specialist nomenclature explicitly distinguishes autoactivation from autocatalysis in at least one terminology system. The counterexample does not disprove a narrower historical synonym, but prevents importing the definition or counting this source as support.',source_urls=['https://www.tandfonline.com/doi/abs/10.1080/21541248.2019.1601954','https://en.wiktionary.org/wiki/autoactivation']),
 row((24378,0),status='derived_penalty_verb_no_verified_zero_form_model',reason='Oxford and Century attest the exact penalty-imposing verb. Anglo-Norman fin has the penalty sense, but the history of the payment verb does not make the penalty-imposing conversion an instance of a different formative. Keep pending authoritative registry mapping, not repeat sense searches.',source_urls=['https://www.oxfordlearnersdictionaries.com/us/definition/english/fine_4','https://anglo-norman.net/entry/fin_1','https://upload.wikimedia.org/wikipedia/commons/0/09/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt800whituoft%29.pdf#page=145'])
])
h=v.load('held78.jsonl')
h.append(row((1160899,1),status='narrow_catalyst_coinage_not_broad_scope',reason='Mittasch 1926 note 30 identifies a German naming of the catalyst-promoter specialization and notes the English patent term differed. This does not establish that the broader archived activating-factor scope arose from that coinage. Generalism and direction cannot be inferred by broadening the catalyst sense.',source_urls=['https://doi.org/10.1002/cber.19260590103','https://de.langenscheidt.com/fremdwoerterbuch/aktivator','https://brockhaus.de/ecs/julex/article/aktivator-biochemie']))
save('held78.jsonl',h)
m='stage643:model:ag:de:iv'
p,=c.execute('select payload from model where id=?',(m,)).fetchone()
anchors=[j for j in json.loads(p)['candidates'] if j['word']=='aktivieren']
assert len(anchors)==1 and len(anchors[0]['scopes'])==1
more=v.load('d78-proof-extension.jsonl')
more.append(row((1160899,3),model_reference=m,anchor_reference='aktivieren',anchor_membership=anchors[0]['scopes'][0],anchor_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),route='Saarland dissertation explicitly explains the name of the exact classical dental appliance in terms of German aktivieren. The specialist Italian history attributes the name to Häupl and separately describes the same naming motivation for the monobloc appliance. Evidence supports preservation of the registered aktiv- constituent, not an exact claim about priority, date, coinage language or other Aktivator senses.',source_urls=['https://jahrbib.sulb.uni-saarland.de/bitstream/20.500.11880/21733/1/DOC_Meissner_Luisa_ohne_Lebenslauf.pdf#page=19','https://www.odontoiatria33.it/ortodonzia-e-gnatologia/3813/evoluzione-storica-e-clinica-della-terapia-funzionale-dal-monoblocco-al-bi-placca.html','https://www.odontoiatria33.it/cont/pubblica/clinica-e-ricerca/contenuti/5219/apparecchiatura-funzionale-andreasen-riscontri-elettromiografici-revisione-della-12333all1.pdf#page=2']))
save('d78-proof-extension.jsonl',more)
