from recover import *
pin='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c';q=Path(sys.argv[1]);b=Batch(q)
p={d['scope']:d for d in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
cases={
4369:(308130,0,'reflux','flu:fr:latin-pivot:fluxus','-tus:deverbal_flow_noun',4386,'https://www.dictionnaire-academie.fr/article/A9R1219',['https://www.dictionnaire-academie.fr/article/A6R0684','https://www.cnrtl.fr/etymologie/reflux','https://www.dictionnaire-academie.fr/article/A9F1101'],'Exact ebb tide as water withdraws after the rising tide; the oldest modern Académie definition is verbatim the archived marine reading, not gastrointestinal reflux or chemistry. TLFi attests 1520 exact marine case and explicitly derives from flux with later re-, and modern Académie independently confirms French reflux derived from flux. Frozen exact row repeats same derive statement. Académie flux treats its prior Latin fluxus noun from fluere, and Lewis–Short separately verifies distinct fluxus -us action noun. Earliest fluxus precedes re- in this particular French word, without copying separate Spanish/Italian/Latin reflex or any neighboring sense.')}

a=source(T/'fr.gz',{x[0] for x in cases.values()},pin)
for n,(i,slot,word,key,comp,w,web,links,why) in cases.items():
 j,h,k=a[i];assert (j['word'],j['lang_code'])==(word,'fr')
 s=j['senses'][slot];assert s['glosses'] and not (s.get('form_of') or s.get('alt_of'))
 d=p[I(n)]; assert d['language']=='fr' and d['word']==word and not d['protected']
 b.use(n,key,comp,dict(publisher=web,documentary_locators=links,source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=word,source_pos=j['pos'],stated_etymology=j['etymology_texts'],sense_slots={slot:s['glosses']},reason=why),witness=w)
b.write(sys.argv[2],len(cases))
