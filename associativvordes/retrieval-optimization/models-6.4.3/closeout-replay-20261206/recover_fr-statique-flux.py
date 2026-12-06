from recover import *
pin='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c';q=Path(sys.argv[1]);b=Batch(q)
p={d['scope']:d for d in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
cases={
11177:(311817,1,'statique','st:fr:greek-pivot:statikos','-ikos:adjectival',11162,'https://www.dictionnaire-academie.fr/article/A9S2810',['https://www.cnrtl.fr/etymologie/statique','https://www.larousse.fr/dictionnaires/francais/statique/74511','https://dictionary.obspm.fr/terms/static/'],'Exact immobile adjective, not technical noun branch or linguistic programming sense. Pinned exact literal slot, Académie scientific Greek statikos via Latin statica, TLFi independently documents adj. extensions before 1907 from exact same borrowed scientific term with primary Stevin reference, and Larousse explicitly combines literal immobility and Greek statikos. Learned Greek adjective first -ikos, same normalized historical stage as already bound German Statik; no semantic copy or Indo-European-only deduction.'),
4362:(9819,0,'flux','flu:fr:latin-pivot:fluxus','-tus:deverbal_flow_noun',4386,'https://www.dictionnaire-academie.fr/article/A9F1101',['https://www.cnrtl.fr/etymologie/flux','https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n18468/'],'Exact ordinary flow noun (Russian potok), not medical discharge, soldering flux, tide or digital data transfer. Académie exact physical fluid displacement attests Latin fluxus noun from supine of fluere; TLFi confirms distinct noun and its water-flow label. Lewis–Short separately labels fluxus, -us m. (air/fluid current), not fluxus adjective or distinct fluctus. Earliest fluxus deverbal noun normalized to existing independently proven Italian recipient, with no transfer of scope or frequency.')}
a=source(T/'fr.gz',{x[0] for x in cases.values()},pin)
for n,(i,slot,word,key,comp,w,web,links,why) in cases.items():
 j,h,k=a[i];assert (j['word'],j['lang_code'])==(word,'fr')
 s=j['senses'][slot];assert s['glosses'] and not (s.get('form_of') or s.get('alt_of'))
 d=p[I(n)]; assert d['language']=='fr' and d['word']==word and not d['protected']
 b.use(n,key,comp,dict(publisher=web,documentary_locators=links,source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=word,source_pos=j['pos'],stated_etymology=j['etymology_texts'],sense_slots={slot:s['glosses']},reason=why),witness=w)
b.write(sys.argv[2],len(cases))
