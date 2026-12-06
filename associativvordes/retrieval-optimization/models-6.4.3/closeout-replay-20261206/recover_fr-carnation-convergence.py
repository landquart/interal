from recover import *
pin='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c';q=Path(sys.argv[1]);b=Batch(q)
d=next(x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')) if x['scope']==I(13116))
j,h,k=source(T/'fr.gz',{232885},pin)[232885]
assert j['word']=='carnation' and j['pos']=='noun' and j['lang_code']=='fr' and j['senses'][0]['glosses']==['Teint d’une personne.']
assert len(d['exact_article_loci'])==1 and d['exact_article_loci'][0][3:]==[k,0]
b.use(13116,'carn:fr:italian-pivot:carnagione','-agione:denominal_appearance_noun',dict(
publisher='https://www.dictionnaire-academie.fr/article/A9C0858',documentary_locators=['https://www.cnrtl.fr/etymologie/carnation','https://www.treccani.it/vocabolario/carnagione1/','https://stampa.lei-digitale.it/pdf/LEI%20XII%20%28%2Acardeus%20-%20katl-%29.pdf#page=116','https://examen-francais-quebec.usito.usherbrooke.ca/d%C3%A9finitions/carnation'], original_planner_locus=d['exact_article_loci'][0],source_edition_sha256=pin,original_line=232885,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],sense_slots={0:j['senses'][0]['glosses']},stated_etymology=j['etymology_texts'],
reason='Exact French skin complexion, not painting technique, heraldic coloring, flower, or Italian homonymous mineral. Académie française identifies adaptation of exact Italian complexion noun carnagione from carne. Treccani’s numbered exact noun 1 independently derives it from carne (separate mineral noun 2), and TLFi specifies first Italian -agione (< Latin -atione) and medieval same-meaning Velluti attestation, directly corroborated by the LEI 1367–70 case and earlier Milanese/Venetian. The frozen text treats Latin carnatio as influence on later French remodeling (-ation), not the separate source of the documented complexion noun; preserve this possible analogical influence without erasing independently proven earliest -agione.'))
b.write(sys.argv[2],1)
