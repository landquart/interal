from recover import *
pin={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'}
DE=('prefix:away:de','de-'); PA=('latin-pivot:pacifico','paci-:lexical_compound')
spec={
9189:('es','pon',854702,(0,),9156,DE,'Exact archived deposit of goods in trust; explicit noun depósito + -ar. RAE and pinned depósito identifies Latin depositum, the participial nominal from deponere, preserving first de-.',(4482,)),
9201:('es','pon',137925,(0,),9194,('prefix:against:ob','ob-'),'Exact participant who opposes, pinned native oponer + -nte. The exact opposition family witness verifies Latin opponere with first ob- before participial derivation.',()),
9208:('it','pon',442395,(0,),9156,DE,'Exact Italian gloss depositing, explicitly from deposito. Pinned parent gives deponere by Latin depositum; Treccani confirms the parent and its earlier de-.',(137386,)),
8843:('es','pend',90346,(2,),None,('native-suffix:deverbal_lexical_adjective:-iente','-iente'),'Pinned and RAE adjective pending, unresolved: lexical adjectival specialization, not plain hanging participle. RAE explicitly pender + -nte / Latin pendens -entis, corresponding to Spanish thematic -iente.',()),
8846:('es','pend',94070,(0,),8845,DE,'Exact archive dependence and explicit derivation from dependiente. Both participial stem and noun derive ultimately from depender, with first Latin de- already established under the exact Spanish parent.',()),
8867:('it','pend',114605,(0,),8860,DE,'Exact independence reading, pinned route through indipendente → in- + dipendente. The earlier parent dipendere via dependere establishes first de-, before subsequent Italian negative in-.',(51242,)),
8868:('it','pend',51242,(0,),8860,DE,'Exact free-from-dependence adjective, not a homographic noun. In- + dipendente is a later Italian formation, earlier Latin de- preserved via already approved dipendere.',()),
1311:('es','fac',47307,(0,),1113,('latin-pivot:facsimile','simile:lexical_compound'),'Exact facsimile reproduction, pinned fac + simile, RAE likewise. The imperative does not introduce a lexical derivation before simile.',()),
1319:('es','fac',152678,(2,),1318,('latin-pivot:gratifico','grati-:lexical_compound'),'Exact enjoyment/pleasing reading, not remuneration or tip slots. Pinned Lat. gratificatio from gratificor; exact Spanish gratificar proves grati- as first compound component.',()),
1333:('es','fac',137603,(0,),1380,PA,'Exact pacifying an ongoing conflict. The article explicitly names Latin pacificare as pax + facere; the same formation is established in the exact Italian witness.',()),
1334:('es','fac',137559,(0,1),1380,PA,'Peaceful and peace-loving adjective, distinct from geographical homographs. Latin pacificus has the underlying pax + facere first compound component, corresponding to published Italian pacificare evidence.',()),
1336:('es','fac',137608,(0,1,2),1380,PA,'Exact pacification, pinned Spanish pacificar + -ción and Lat. pacificatio. Both are downstream of the compound pax + facere first documented by the exact Italian cognate model.',(137603,)),
1353:('it','fac',110508,(0,),None,('latin-pivot:artefactus','arte-:lexical_compound'),'Exact adjective made with artifice, not any modern archaeological artifact noun. Treccani and pinned article independently identify Latin arte factus; first lexical compound arte + factus.',()),
1379:('it','fac',None,(),1376,('latin-pivot:verifico','veri-:lexical_compound'),'Treccani expressly defines the archived checker person under verificatore (not an appliance), from verificare, already model-bound from verus + facere under the exact Italian parent.',()),
1381:('it','fac',31780,(0,),1380,PA,'Exact peaceful, peace-loving gloss, not triviality or other adjectival senses. Pinned Latin pacificus explicitly states pax + -ficus, same first compound component as pacificare.',()),
}
b=Batch(Path(sys.argv[1])); s={lang:source(T/(lang+'.gz'),{z[2] for z in spec.values() if z[0]==lang and z[2]}|{i for z in spec.values() if z[0]==lang for i in z[-1]},pin[lang]) for lang in pin}
def pr(lang,line,slots):
 j,h,k=s[lang][line]; assert j['lang_code']==lang
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 assert j.get('etymology_texts') or line==90346
 return dict(source_edition_sha256=pin[lang],original_line=line,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={i:x['glosses'] for i,x in ss.items()})
for n,(lang,fam,line,slots,w,(key,comp),reason,parents) in spec.items():
 wd=b.archive(n)['word']; d=pr(lang,line,slots) if line else {}
 assert not line or d['lemma']==wd
 publisher={'es':'https://dle.rae.es/','it':'https://www.treccani.it/vocabolario/'}[lang]+wd
 d.update(reason=reason,publisher=publisher,relatives=[pr(lang,i,()) for i in parents],
 intermediate_publisher={9189:'https://dle.rae.es/depósito',9208:'https://www.treccani.it/vocabolario/deposito/',8855:'https://dle.rae.es/pensar'}.get(n))
 b.use(n,fam+':'+lang+':'+key,comp,d,witness=w)
b.write(sys.argv[2],15)
