from recover import *
pin='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c';q=Path(sys.argv[1]);b=Batch(q)
p={d['scope']:d for d in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
cases={
10735:(311109,0,'simulateur','simil:fr:latin-pivot:simulo','-ō:deadjectival_verb',10745,'https://www.dictionnaire-academie.fr/article/A9S1703',['https://www.dictionnaire-academie.fr/article/A9S1705','https://www.cnrtl.fr/definition/simuler','https://examen-francais-quebec.usito.usherbrooke.ca/d%C3%A9finitions/simulateur','https://www.alatius.com/ls/index.php?met=up&ord=simulare'],'Frozen Spanish translation simulador potentially spans person simulating and technical emulator; lock both independent literal French article rows, no claim of sense identity. Canonical Académie clearly derives Latin simulator from simulatum of simulare; separately Academy dates simulare from similis and Lewis–Short directly labels classical simulo (variant similo) [similis]. Exact technical French actor/device depends on simuler, independently registered by TLFi. If technical simulator enters via English, English scope 10716 and approved canonical recipient 10745 both already trace the same Latin simulo first -ō. Earlier -ō is invariant across both proven interpretations of archive gloss, not the independently documented Late Latin similare of sembler. No transfer or promotion of Spanish simular and no claim that trainer, sporting ergometer, or practice-sword subreadings share exact scope.')}

a=source(T/'fr.gz',{311109,311110},pin)
var=a[311110];assert var[0]['senses'][0]['glosses']==['Appareil qui permet de simuler un système quelconque.']
for n,(i,slot,word,key,comp,w,web,links,why) in cases.items():
 j,h,k=a[i];assert (j['word'],j['lang_code'])==(word,'fr')
 s=j['senses'][slot];assert s['glosses'] and not (s.get('form_of') or s.get('alt_of'))
 d=p[I(n)]; assert d['language']=='fr' and d['word']==word and not d['protected']
 b.use(n,key,comp,dict(publisher=web,documentary_locators=links,source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=word,source_pos=j['pos'],stated_etymology=j['etymology_texts'],distinguished_equipment_locus={'line':311110,'raw_sha256':var[1],'trimmed_raw_sha256':var[2],'gloss':var[0]['senses'][0]['glosses']},sense_slots={slot:s['glosses']},reason=why),witness=w)
b.write(sys.argv[2],len(cases))
