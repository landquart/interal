from recover import *
pin={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'}
AD=('prefix:direction:ad','ad-'); EX=('prefix:out:ex','ex-'); DIS=('prefix:apart:dis','dis-'); CON=('prefix:together:con','con-'); RE=('prefix:back:re','re-')
spec={
12169:('fr',233989,(0,3),12186,AD,'Archived притяжение is the action/physical attraction; pinned adtractio is from adtrahere (ad- + trahere), not French theatrical homonyms.'),
12171:('fr',290777,(0,),12188,EX,'Exact archival gloss. Both pinned routes, French extraire or Late Latin extractio, rely on earlier Latin extrahere (ex- + trahere); not analogical reanalysis as bare traction.'),
12175:('fr',309124,(0,),12174,RE,'Exact withdrawal reading, pinned retractio explicitly from retrahere; re- first.'),
12177:('fr',239401,(0,1),12194,DIS,'Archived рассеянность corresponds to inattention and its result, not entertainment; archived same-language reading directly identified. Pinned Latin distractio from distrahere, with prior dis-.'),
12178:('fr',273988,(0,),12186,AD,'Exact attracting-property gloss and first etymology Latin attractivus; distinct from the English metaphorical calque slot. Prior adtrahere preserves ad-.'),
12179:('fr',290773,(0,),12188,EX,'Exact Qui extrait and pinned derivation from extraction, whose matched parent is already documented from extraire and extrahere (ex- plus trahere).'),
12180:('fr',290769,(0,),12188,EX,'Exact adjective Qui opère une extraction, not any noun appliance slot; source explicitly names extraction, where the prior prefix ex- is documented.'),
12189:('es',76161,(0,),12190,CON,'Exact archived agreement reading, extends neither to signed document slot nor contraction readings. Latin contractus is documented formation of contrahere, con- plus trahere.'),
12196:('es',1008827,(0,),12188,EX,'Exact archival extracting adjective; native -tivo follows the earlier Spanish extraer branch from Latin extrahere.'),
12197:('es',994596,(0,),12188,EX,'Exact glossary of room-humidity turbine, the noun slot only. Source explicitly derives from extraer + -or; first older ex- from extrahere.'),
12212:('it',424266,(0,),12203,AD,'Archived привлекательный refers to attractive property; exact adjective che produce attrazione. Treccani and pinned article both identify Late Latin attractivus, earlier ad- in adtrahere.'),
12214:('it',464853,(1,2,3,4),12205,EX,'Archived generic extraction appliance gloss maps to instruments (not personnel). Treccani and exact head document estrarre + -tore, earlier Latin extrahere with ex-.'),
}
b=Batch(Path(sys.argv[1])); s={lang:source(T/(lang+'.gz'),{z[1] for z in spec.values() if z[0]==lang},pin[lang]) for lang in pin}
for n,(lang,line,slots,w,(key,comp),reason) in spec.items():
 a,h,k=s[lang][line]; d=b.archive(n); assert a['word']==d['word'] and a['lang_code']==d['language'] and a['etymology_texts']
 senses={i:a['senses'][i]['glosses'] for i in slots}
 assert all(not(a['senses'][i].get('form_of') or a['senses'][i].get('alt_of')) for i in slots)
 if n in (12171,12175,12178,12179,12180,12189,12196,12197):assert any(d['gloss'] in gl for gl in senses.values())
 publisher={'es':'https://dle.rae.es/','fr':'https://www.cnrtl.fr/etymologie/','it':'https://www.treccani.it/vocabolario/'}[lang]+a['word']
 p=dict(source_edition_sha256=pin[lang],original_line=line,raw_sha256=h,trimmed_raw_sha256=k,source_pos=a['pos'],sense_slots=senses,
 stated_etymology=a['etymology_texts'],publisher=publisher,reason=reason)
 if n in (12179,12180):
  j,jh,jk=s['fr'][290777]; p['parent_extraction']=dict(original_line=290777,raw_sha256=jh,stated_etymology=j['etymology_texts'])
 b.use(n,'trah:'+lang+':'+key,comp,p,witness=w)
b.write(sys.argv[2],12)
