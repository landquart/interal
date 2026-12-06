from recover import *
pin={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'}
C0=('compound:manu-cure','cura:lexical_compound')
M0=('latin-pivot:manipulus','ple-:lexical_compound')
A0=('latin-pivot:manualis','-alis')
M1=('latin-pivot:manceps','capio:lexical_compound')
S0=('latin-pivot:manuscriptus','scriptus:lexical_compound')
O0=('native-compound:obra','obra:lexical_compound')
spec={
77:('es',989964,(0,),62,C0,'The archived hands-and-nails care procedure, pinned treatment noun. French manicure ← manus + cura, same first component as French manucure.',()),
78:('es',107299,(2,),None,O0,'Archived movement to manoeuvre, pinned sense 2 and DLE vehicular direction. RAE and pinned article independently identify domestic mano + obra, not the French historical route of Italian manovra.',()),
83:('es',8327,(0,),65,S0,'Archived handwritten manuscript noun only, not the finite/participial Spanish form or merely prepublication sense. Pinned Medieval Latin manuscriptum from manu + scriptus.',()),
84:('es',89083,(1,),79,M0,'Exact manual manipulation reading identified by the use of hands; the article states manipular + -ción, living branch first inherited manipulus as in approved manipular.',()),
85:('es',None,(),79,M0,'RAE manipulador 1a identifies archived adjective one who manipulates, matching Russian манипулирующий. The documented native formation adds agent -dor to already bound manipular, not a homonymous process. Preserve its earlier first component.',()),
86:('es',None,(),81,A0,'RAE manualmente 1 defines the archive reading руками as done manually or with the hands. Morphologically manual + productive Spanish -mente; approved manual inherits earlier Latin manualis -alis.',()),
87:('es',856977,(),None,O0,'Raw verb entry is incomplete and is not used as definition or etymology. RAE maniobrar 1 expressly says ejecutar maniobras, with the archived vehicular manoeuvring illustration. Derived from maniobra, which RAE explicitly builds from mano and obra.',(107299,)),
89:('es',8667,(0,),107,M1,'Actual release from authority, not metaphorical obstacle. The Spanish pinned etymology explicitly passes through manceps and capio, earlier than prefix e(x)-.',()),
90:('es',306327,(0,1),107,M1,'Exact action of liberation and restoration of autonomy. Pinned article explicitly connects emancipo through mancipo to manceps (manus + capio); e(x)- is later.',()),
94:('it',417958,(0,),22,('latin-pivot:manufactura','factura:lexical_compound'),'Archive production/manufacturing is exact native process slot. Treccani and pinned article name Medieval Latin manufactura via manu facere, same historical branch as exact English manufacture.',()),
96:('it',406713,(0,),65,S0,'The archived handwritten adjective, distinct from the manuscript noun. Pinned history explicitly states Latin manu scriptus, same compound formative as approved French manuscrit.',()),
97:('it',134192,(),102,('latin-pivot:manuopero','operari:lexical_compound'),'Treccani manovra 1–2 describes the archived operational/vehicular manoeuvre. Pinned noun article supplies the earlier French manoeuvre ← Medieval Latin manuopera route, but its military/financial slots are not used to verify this gloss.',()),
99:('it',448358,(0,),95,M0,'Archived handling/processing involving manual operations, not genetic engineering. Pinned native manipolare origin preserves earlier manipulus.',()),
100:('it',417379,(0,),95,M0,'Exact adjective one that manipulates, not occupational or scheming noun slots. Explicitly derived from manipolare, whose earlier manipulus is established.',()),
101:('it',101107,(0,),98,A0,'Exact hand-operated adverb. The article explicitly derives it from manuale + -mente, with earlier Latin -alis documented for manuale.',()),
103:('it',52379,(0,),73,('latin-pivot:manuarius','-arius'),'Archive manner/way; article explicitly loans Old French maniere, whose branch is already linked to historical manuarius and first -arius in French.',()),
105:('it',49506,(0,),None,('native-suffix:denominal-verb:-eggiare','-eggiare'),'Exact manipulating by hand; Treccani explicitly derives maneggiare from mano, independently corroborating native denominal -eggiare.',()),
106:('it',456628,(0,),107,M1,'Release from another person’s constraint; Treccani and pinned article identify Latin emancipare through mancipare and manu capere. Earlier capio compound precedes e-.',()),
}
b=Batch(Path(sys.argv[1])); s={lang:source(T/(lang+'.gz'),{z[1] for z in spec.values() if z[0]==lang and z[1]},pin[lang]) for lang in pin}
def proof(lang,line,slots):
 j,h,k=s[lang][line]
 ss={n:j['senses'][n] for n in slots}
 assert j['lang_code']==lang and all(not (d.get('form_of') or d.get('alt_of')) and d['glosses'] for d in ss.values())
 assert not slots or j.get('etymology_texts')
 return dict(source_edition_sha256=pin[lang],original_line=line,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:a['glosses'] for n,a in ss.items()})
for n,(lang,line,slots,w,(key,comp),reason,parents) in spec.items():
 wd=b.archive(n)['word']; pr=proof(lang,line,slots) if line else {}
 assert not line or pr['lemma']==wd
 pr.update(reason=reason,publisher=({'es':'https://dle.rae.es/','it':'https://www.treccani.it/vocabolario/'}[lang]+wd),
 publisher_sense={85:'1a',86:'1',87:'1',97:'1–2'}.get(n),
 parent_articles=[proof(lang,pl,next(q[2] for q in spec.values() if q[1]==pl)) for pl in parents])
 b.use(n,'manu:'+lang+':'+key,comp,pr,witness=w,base=(92 if n==105 else 76) if False else None)
b.write(sys.argv[2],18)
