"""Resolve exact hydrological effluente; no wastewater reading or frequency transfer."""
from recover import Batch,Path,I,C
import sys
n=4389
b=Batch(Path(sys.argv[1]))
a=b.archive(n)
assert a['word']=='effluente' and a['gloss']=='Défluent.'
b.use(n,'flu:it:prefix:out:ex','ex-',{
 'publisher':'https://www.geologiveneto.it/wp-content/uploads/2020/10/Quaderno2_Regione-veneto_completo.pdf#page=139',
 'source_documents':[
  'https://www.geologiveneto.it/wp-content/uploads/2020/10/Quaderno2_Regione-veneto_completo.pdf#page=139',
  'https://almanacco.cnr.it/it/articolo/2767/spiegata-l-alluvione-di-new-orleans',
  'https://www.treccani.it/vocabolario/effluente/',
  'https://www.nature.com/articles/ngeo1615',
 ],
 'exact_recipient_pos':'noun',
 'atlas_page':'Allegato C, printed p.10, file p.139',
 'reason':'Exact distributary as a course branching out of a river at a bifurcation, not sewage, hydrographic lake outlet, or a participle token. Veneto region geologist glossary gives effluente/distributario/defluente as synonyms in that exact head. Independent CNR coauthor of the Nature Geoscience study calls Atchafalaya the Mississippi’s effluente. Treccani establishes the historical form for the shared recipient head: Latin effluens, participle of effluere, from earlier ex- plus fluere. The specialist senses do not require any alternative historical stem.',
 'recipient_occurrence':{'speaker':'Federico Falcini (ISAC-CNR)','year':2012,'example':'il suo effluente Atchafalaya River'},
 'cross_language_witness_use':'French 4365 is morphological comparison only; its sense is not copied into Italian.'
},witness=4365)
b.write(sys.argv[2],1)
