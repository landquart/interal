from recover import *
A=R/'graph-replay'; G=R/'graph-input'
rules={
2481:(2482,'ced:fr:prefix:forward:pro','pro-','procedere → pro- + cedere; existing exact same-language related procedure establishes first pro-'),
2486:(2493,'ced:fr:prefix:under:sub','sub-','succedere → assimilated sub- + cedere, explicitly stated in archived cited Russian source about French succéder'),
2494:(2455,'ced:fr:prefix:away:de','de-','decedere → de- + cedere; attested French death sense from this Latin verb, not a homographic branch'),
9186:(9200,'pon:es:prefix:together:con','con-','componente via Latin componentem, lexical adjective on componere, first assimilated con- already established for this family'),
9188:(9200,'pon:es:prefix:together:con','con-','compositio ← componere literally con- + ponere in the exact source gloss, no independent morphology of Spanish composition forced'),
9193:(9194,'pon:es:prefix:against:ob','ob-','Exact obstruction verb from Latin opponere, assimilated ob- + ponere; exact Spanish oposicion counterpart preserves first ob-'),
9196:(9195,'pon:es:prefix:forward:pro','pro-','Exact proposition from Latin propositio on proponere, earlier pro- established in exact same-family Spanish verb'),
9202:(9182,'pon:es:prefix:apart:dis','dis-','Exact physical arrangement sense; cited article explicitly identifies dispositio ← disponere (dis- + ponere)'),
9212:(9213,'pon:it:prefix:against:ob','ob-','Italian and Treccani explicitly derive exact obstacle sense from Latin opponere, assimilated ob- + ponere'),
12508:(12509,'vert:fr:prefix:direction:in','in-','Latin inversare as historical later iterative of invertere or based on inversus; both retain Latin first in- under the same electrical-direction sense'),
12522:(12521,'vert:es:prefix:back:re','re-','Reversionis lexical noun from revertere, retaining first re- already documented under the Spanish exact verb revertir'),
12524:(12523,'vert:es:prefix:together:con','con-','Pinned English and French editions identify conversio from converto with explicit historical con-; same-family Spanish convertir witness confirms first element'),
12526:(12525,'vert:es:prefix:direction:in','in-','Inversio from inverto retains first in-, already documented for the Spanish exact verb invertir'),
12528:(12527,'vert:es:prefix:away:dis','dis-','Latin diversio from divertere, historically dis- + vertere; matching exact Spanish divertir confirms the first component'),
12532:(12527,'vert:es:prefix:away:dis','dis-','Latin diversitas from diversus, past participle of divertere; preserves first dis- regardless of later -itas'),
12542:(12541,'vert:it:prefix:direction:in','in-','Exact mutare direzione reading; pinned article explicitly in- plus vertere, Treccani agrees on Latin invertere'),
12548:(12543,'vert:it:prefix:away:dis','dis-','Italian diversità from Latin diversitas from diversus (divertere); existing exact Italian divertere-family witness proves first dis-'),
}

loci={2481:('fr',306173),2486:('ru',687607),2494:('ru',709189),9186:('en',825201),9188:('ru',2137290),
9193:('es',78754),9196:('en',1569620),9202:('ru',1148173),9212:('it',49698),12508:('fr',296722),
12522:('es',1001634),12524:('fr',3417671),12526:('es',106171),12528:('fr',2761629),12532:('es',41255),
12542:('it',49463),12548:('it',138490)}
pins={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c',
'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'}
src={}
if len(sys.argv)>3 and sys.argv[3]=="no-en": loci={n:z for n,z in loci.items() if z[0]=="en"}; rules={n:z for n,z in rules.items() if n in loci}
for e in set(v[0] for v in loci.values()):
 src[e]=source((T/(e+'.gz')) if e!='ru' else Path('review-inputs/raw-wiktextract-data.jsonl(1)(3).gz'),{v[1] for v in loci.values() if v[0]==e},pins[e])
batch=Batch(Path(sys.argv[1]))
for n,(w,key,comp,why) in rules.items():
 d=batch.archive(n); e,i=loci[n]; j,h,k=src[e][i]; a=j['senses'][0]
 assert j['lang_code']==d['language'] and j['word']==d['word'] and (j.get('etymology_texts') or j.get('etymology_text')) and d['gloss'] in a['glosses'] and not (a.get('form_of') or a.get('alt_of')),(n,j['word'],d['gloss'],a)
 url={'es':'https://dle.rae.es/','fr':'https://www.cnrtl.fr/etymologie/','it':'https://www.treccani.it/vocabolario/'}[d['language']]+d['word']
 proof=dict(edition=e,source_edition_sha256=pins[e],original_line=i,raw_sha256=h,trimmed_raw_sha256=k,source_pos=j['pos'],slot=0,
 source_gloss=a['glosses'],stated_etymology=(j.get('etymology_texts') or j.get('etymology_text')),reason=why,publisher=url)
 batch.use(n,key,comp,proof,witness=w)
batch.write(sys.argv[2],len(rules))
