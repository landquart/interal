"""One real blood family, six national models, one linked UK spelling alias. Strictly separates the pigment from the circulating fluid and the two Greek stem allomorphs from two roots."""
import sqlite3,json,gzip,pathlib,sys,shutil,hashlib,copy
from associative_candidate_selector import LANGS
from admit_with_frequency import admit_complete,fill
T='05399847-n';FID='candidate:grc:haima:PWN30:'+T
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
ROOT='Greek αἷμα, gen. αἵματος, independently attested noun for blood. Documented hem(o)-/hemat(o)- stem allomorphs, not two candidate families. Treccani https://www.treccani.it/vocabolario/emato/ ; Greek combining forms https://samples.jblearning.com/9781284484120/9781284484137_CH01_Secured.pdf p.5.'
C={
 'en':('blood','heme / haem','hematology','American Society of Hematology https://www.hematology.org/education/patients/blood-basics ; chem. heme is the iron-containing prosthetic group, not whole blood. Source 05399847-n, distinct lexical pointers hemic/haemic/hematic/haematic to blood.'),
 'de':('Blut','Häm','Hämatologie','Duden https://www.duden.de/rechtschreibung/Haem explicitly pigment component vs whole Blut; https://www.duden.de/rechtschreibung/Haematologie verifies the blood discipline.'),
 'fr':('sang','hème','hématologie','Académie française https://www.dictionnaire-academie.fr/article/A9H0415 : hème, a pigment, not the fluid. Université Lyon 1 terminology https://clarolineconnect.univ-lyon1.fr/clarolinepdfplayerbundle/pdf/4446341 separates the learned combining stem from standalone sang.'),
 'es':('sangre','hemo','hematología','Clínica Universidad de Navarra https://www.cun.es/diccionario-medico/terminos/grupo-hemo distinguishes hemo substance from blood. RAE https://dle.rae.es/hematología gives the actual medical science referring to blood.'),
 'it':('sangue','eme','ematologia','Treccani https://www.treccani.it/vocabolario/emato/ labels Greek emat(o)- a combining element; https://www.treccani.it/vocabolario/ematologia/ explicitly segments emato- + -logia; https://www.treccani.it/vocabolario/eme/ identifies eme as a pigmented molecule, not blood.'),
 'ru':('кровь','гем','гематология','RuWordNet 8243-N кровь vs 8642-N гематология; Russian national term гем denotes the iron-containing pigment group rather than all of the circulating tissue. https://bigenc.ru/search?q=гем ; Russian technical гем-/гемат- is bound, not a bare current national noun for blood.')}
def make(rank):
 cs={};entries={}
 for l,(base,other,w,s) in C.items():
  opts=[dict(ref=s+': '+base,same_root_form=False,right_pos=True,exact_primary_meaning=True),dict(ref=s+': '+other,exact_primary_meaning=False,right_pos=True)]
  cs[l]=dict(required_pos=['n'],pos_applicability_ref='Fluid that circulates through the body. Verb blood/saigner describes an action involving it, not the fluid. N only as for atom.',operands={'n':{'options':opts,'alternatives_exhausted_ref':s+' Greek word in an etymology or medical combining element hem(at)- is not itself a primary noun. No missing frequency filled with zero.'}})
  assert any(r['language']==l and r['hits'].get(w.lower()) for r in rank['files'])
  k='r94:member:'+l+':'+w;cs[l]['derivatives']=[dict(id=k,national_lexeme_ref=s,etymology_ref=ROOT+' '+s,preserved_base_ref='hemat- / Hämat- / hémat- / emat- / гемат-, documented local spelling/phonetics.',relation_of_meanings_ref='The study of blood; the discipline does not mean the blood itself.')]
  entries[k]=dict(word=w,lexeme='R94:'+l+':hematology',sense='R94:'+l+':study_of_blood',gloss='гематология: наука о крови',model='hemat-o- + national -logy',chain=['αἷμα / αἵματος','hemat-',w])
 q=dict(id=FID,target=T,boundary={'state':'pass','proof':ROOT+' The oblique stem used in the six included formations is hemat-, not an Interal lexical suffix cut off a noun. No claim that every compound uses the long alternant.'},countries=cs)
 info=dict(form='hemat',meaning='кровь как циркулирующая жидкая ткань, не гем или кровопролитие',root_source=ROOT,scope_proof='General tissue, not the discipline, and not a specialist community borrowing; compare modern blood/Blut/sang/sangre/sangue/кровь. The similarly spelled hème/Häm/hemo/eme/гем and English heme/haem refer instead to the pigment. Neither the general whole-word test nor an inherited close six-country root follows. Cases for hemorrhage, bloodshed, descent or pigment are not imported.',discovery_proof='Independent reverse generators: multiple word-slot adjective→blood links (hemic/haemic/hematic/haematic). Check official scopes before admission.',entries=entries,frequency_aliases=[dict(entry='r94:member:en:hematology',lang='en',word='haematology',proof='British spelling of the same discipline/lexeme, not a seventh chain or a second etymon: Cambridge https://dictionary.cambridge.org/dictionary/english/haematology ; both spellings actually in approved national source lists.')])
 return q,info
if __name__=='__main__':
 src,dst,ref=sys.argv[1:];assert sha(src)=='ab3716d3a840cf15e754808aa0a2677a179a0752dd266e63cc7ce3d82fdc6a3c' and not pathlib.Path(dst).exists();assert sha('r94-verified-frequency.json.gz')=='b1949621c5f7f3f242b3816e8a8168e5836f45be71fefbfded09c4fe2387affc'
 inv=json.load(open('r94_batch_members.json'));p=json.load(gzip.open('r94-verified-frequency.json.gz'));q,i=make(p)
 shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));c.execute('create table native_orthographic_lexeme_variant(family_id text references family,entry_id text references entry,lang text,word text,proof text,primary key(family_id,lang,word)) without rowid')
 assert c.execute("select count(*) from candidate_selector_blind_reverse where target=? and en_lemma in ('hematic','haematic','hemic','haemic')",(T,)).fetchone()==(4,)
 # On a wrong blob EVERYTHING for this family must roll back, not just the frequency into a side table.
 poor=copy.deepcopy(p);poor['files'][0]['git_blob']='stale-source'
 try:admit_complete(c,q,i,inv,poor);raise AssertionError('stale packet accepted')
 except ValueError:pass
 assert not c.execute('select 1 from family where id=?',(FID,)).fetchone()
 invalid=copy.deepcopy(inv);invalid['en'].append('not-searched')
 try:admit_complete(c,q,i,invalid,p);raise AssertionError('unbound inventory accepted')
 except ValueError:pass
 assert not c.execute('select 1 from family where id=?',(FID,)).fetchone()
 r,ok,coverage=admit_complete(c,q,i,inv,p);assert ok and r['status']=='ordinary' and r['nonfull_with_derivative']==6 and coverage['lemmas']==7
 assert not fill(c,FID,inv,p)['added_list_cells']
 assert c.execute('select count(*) from native_orthographic_lexeme_variant where family_id=?',(FID,)).fetchone()==(1,)
 assert c.execute("select count(*) from entry where id like 'r94:member:%'").fetchone()==(6,)
 c.execute("update candidate_selector_blind_reverse set action='new_native_ordinary_candidate' where target=? and en_lemma in ('hematic','haematic','hemic','haemic')",(T,))
 assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(175,)
 assert not c.execute('select 1 from unified_index_native_frequency_work_status where expected_lists!=checked_lists').fetchone()
 for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
 c.commit();c.close();print('ordinary:6; coverage',coverage,'sha',sha(dst))
