"""Remaining Spanish exact native senses corroborated with independent lexicographic evidence."""
from recover import *
q,raw,out=map(Path,sys.argv[1:]);B=Batch(q)
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
rx,hh,tt=source(raw,{92108},pin)[92108]
D='https://dle.rae.es/'
spec={
705:('aud','1. m. y f. Medicina Especialista en audiología.','native-compound:audiologie','-logie:lexical_compound',698,
 (D+'audiólogo',D+'audiología','https://dtme.ranm.es/dtm/ver.php?cual=0&id=130235'),
 'Exact specialist in audiology. The RAE definition fixes the discipline/audio-logy branch rather than an accidental match to audible. Same first learned lexical component log- whether audio combined with -logo directly or professional naming derives from the existing audiología noun.'),
13128:('carn','мясные отходы, приманка','native-suffix:appreciative:-aza','-aza',None,
 (D+'carnaza','https://www.asale.org/damer/carnaza','https://revistaselectronicas.ujaen.es/index.php/RILEX/article/download/4375/3728/15614#page=16'),
 'The frozen gloss names bait and meat scraps; RAE and ASALE directly document both Spanish uses. Original lexical study identifies -aza in this technical scrapped-meat word, not the unrelated figurative person adjective in the captured native data.'),
7046:('ment','mentalism','latin-pivot:mentalis','-alis',7044,
 (D+'mentalismo',D+'mental','https://www.cnrtl.fr/definition/mentalisme','https://www.treccani.it/vocabolario/mentalismo/'),
 'Frozen broad mentalism is exactly the Spanish academy philosophical category or its later analogous activity. Spanish mental plus -ismo, or the international learned nomenclature borrowing directly from French, still derives from the existing Latin mentalis; no meaning-specific frequency transfer.'),
7047:('ment','mentalist','latin-pivot:mentalis','-alis',7044,
 (D+'mentalista',D+'mentalismo',D+'mental','https://www.cnrtl.fr/definition/mentalisme'),
 'Spanish mentalista definition explicitly derives the meaning from mentalismo. Both mental- plus -ista and the same derivative through mentalismo follow existing Latin mentalis. Random spellings or belief in the activity are irrelevant.'),
4381:('flu','Descendimiento de las mareas','prefix:back:re','re-',None,
 (D+'reflujo','https://lalengua.es/d/barcia/reflujo','https://lalengua.es/d/echegaray/refluir'),
 'Exact falling tide, not gastric reflux. Barcia gives both this exact sense and formation on Spanish refluir. Echegaray gives Latin refluere as re- plus fluere; the later noun inherits exact re-. A French re+flux analysis is not copied.'),
}
for n,(f,g,m,c,w,docs,why) in spec.items():
    d=B.archive(n);assert d['gloss']==g and d['language']=='es'
    proof={'publisher':docs[0],'source_documents':docs,'reason':why}
    if n==4381:
        assert rx['word']=='reflujo' and rx['lang_code']=='es' and rx['pos']=='noun' and rx['senses'][0]['glosses']==[g]
        proof.update(source_edition_sha256=pin,original_line=92108,raw_sha256=hh,trimmed_raw_sha256=tt,sense_slots={0:[g]})
    B.use(n,f+':es:'+m,c,proof,witness=w)
B.write(out,len(spec))
