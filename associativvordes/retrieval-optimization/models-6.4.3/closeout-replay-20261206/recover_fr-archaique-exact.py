from recover import *
pin='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c';q=Path(sys.argv[1]);b=Batch(q)
p={d['scope']:d for d in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
cases={
1929:(260172,0,'archaïque','archa:fr:greek-pivot:archaizo','-izō:deadjectival_verb',1930,'https://www.dictionnaire-academie.fr/article/A9A2394',['https://www.cnrtl.fr/etymologie/archa%C3%AFque','https://www.cnrtl.fr/etymologie/archa%C3%AFsme','https://atticism.eu/corpus/item/view?id=5730d5d0-4cfc-48ce-8e2b-21f25485bcb8'],'Exact old/ancient-looking adjective, not technical Ancient Greek period label or exclusively obsolete speech. Académie française directly derives French archaïque from archaïsme; TLFi confirms that same source and documents the exact literal ancien sense with Gautier 1852. Frozen native article independently identifies suffix substitution on archaïsme and mentions late Latin archaicus ← Greek archaikos only as parallel, not as the French donor. The independently bound historical French archaïsme witness already establishes earlier Greek archaizo first -izō, retained before French substitution. Do not copy direct -ikos from independently borrowed English/Spanish adjective.')}

a=source(T/'fr.gz',{x[0] for x in cases.values()},pin)
for n,(i,slot,word,key,comp,w,web,links,why) in cases.items():
 j,h,k=a[i];assert (j['word'],j['lang_code'])==(word,'fr')
 s=j['senses'][slot];assert s['glosses'] and not (s.get('form_of') or s.get('alt_of'))
 d=p[I(n)]; assert d['language']=='fr' and d['word']==word and not d['protected']
 b.use(n,key,comp,dict(publisher=web,documentary_locators=links,source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=word,source_pos=j['pos'],stated_etymology=j['etymology_texts'],sense_slots={slot:s['glosses']},reason=why),witness=w)
b.write(sys.argv[2],len(cases))
