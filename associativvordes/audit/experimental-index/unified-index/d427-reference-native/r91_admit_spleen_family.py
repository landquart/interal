"""One independently recovered ordinary profile from reverse pertainym. No automatic membership of historically distant forms or translations of the Greek anatomical nomenclature."""
import hashlib,pathlib,json,gzip,sqlite3,sys,shutil
from associative_candidate_selector import LANGS,select
from associative_selector_native import admit,store_result
T='05333467-n';FID='candidate:grc:splen:PWN30:'+T
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
def profile(r):
 def h(l,w):
  vals=[float(v[2]) for a in r['files'] if a['language']==l for v in a['hits'].get(w.lower(),[])];return max(vals) if vals else None
 countries={l:{'required_pos':['n'],'pos_applicability_ref':'The lymphoid organ itself, not the action of removal, illness or emotional state; there is no standalone action equivalent to this organ (§27–28).','operands':{}} for l in LANGS}
 table={
 'en':(['spleen','splen','lien'],'splenic','PWN3 05333467-n headwords spleen/lien; direct source slots in 02801156-a splenic → spleen. All observed maxima even for unseparated homographic readings fall below threshold.','Of the spleen, not spleen as resentment.','splen- + -ic'),
 'de':(['Splen','Spleen'],'Splenomegalie','Duden documents German medical bare Splen = Milz: https://www.duden.de/rechtschreibung/Splen ; Spleen can be tested conservatively without assigning its nonanatomical readings. Milz is not a present splen- form. Duden independent derived entry https://www.duden.de/rechtschreibung/Splenomegalie','Enlargement of the spleen, not the organ itself.','splen-o- + -megalie'),
 'fr':(['spleen','splen'],'splénique','Académie française https://www.dictionnaire-academie.fr/article/A9S2662 distinguishes the modern noun spleen (melancholy) from the English/Greek etymological gloss rate. The French anatomical noun is rate; splén(o)- a learned bound stem. https://www.dictionnaire-academie.fr/article/A9S2669 documents the independent national derivative.','Relatif à la rate.','splén- + -ique'),
 'es':(['esplín','spleen'],'esplénico','RAE, https://dle.rae.es/esplín (Spanish noun means melancholy, although English source also means spleen), https://dle.rae.es/bazo (national noun for the organ), and https://dle.rae.es/esplénico (national derivative explicitly linked to Greek splēn), Universidad de Salamanca https://dicciomed.usal.es/lexema/bazo (esplen- as lexeme not an anatomical bare headword).','Relativo al bazo.','esplen- + -ico')}
 entries={}
 for l,(names,w,s,note,model) in table.items():
  opts=[]
  for base in names:
   cap=h(l,base);assert cap is not None and cap<3,(l,base,cap)
   opts.append({'ref':s,'same_root_form':True,'no_extra_lexical_affix':True,'exact_primary_meaning':None,'right_pos':None,'frequency':{'mode':'lemma_ceiling','ref':'r91-scoped-rank-receipts.json.gz:'+l+':'+base,'ipm':cap}})
  countries[l]['operands']['n']={'options':opts,'alternatives_exhausted_ref':s+' Competing roots/modern unrelated national spellings, and mere Latin nomenclature, are not extra splen- primary words. No rank absence used as zero.'}
  assert h(l,w)>0
  i='r91:member:'+l+':'+w;d=dict(id=i,national_lexeme_ref=s,etymology_ref=s+'; Greek σπλήν, gen. σπληνός, independent noun. ES RAE https://dle.rae.es/esplénico ; FR A9S2669.',preserved_base_ref=model,relation_of_meanings_ref=note)
  countries[l]['derivatives']=[d];entries[i]=dict(word=w,lexeme='R91:'+l+':'+w,sense='R91:'+l+':'+w+':spleen',gloss=note,model=model,chain=['σπλήν','splen-',w])
 countries['it']['pos_applicability_ref']+=' Treccani https://www.treccani.it/vocabolario/splene/ confirms standalone uncommon Italian splene. No exact frequency observation for splene among these lists; cannot turn that into zero or use the frequency of milza as its substitute.'
 countries['ru']['pos_applicability_ref']+=' Classical correspondence of селезёнка should not be equated automatically with preservation of splen-; rule not inferred from vague similarity. No derivative inserted before national proof.'
 q=dict(id=FID,target=T,boundary={'state':'pass','proof':'Greek σπλήν / σπληνός, the spleen organ, independent noun; modern Greek combining forms not added suffixes on the proposed splen-. National English splenic supplied by exact lexical-slot reverse generator; not a root obtained by stripping letters.'},countries=countries)
 info=dict(form='splen',meaning='селезёнка как орган, не уныние или раздражение',root_source='Greek noun σπλήν, σπληνός; RAE esplénico, Duden Splen, Académie française splénique.',scope_proof='Common body organ not restricted to a specialist practice, unlike a particular operation or technical disease; common national words spleen/Milz/rate/bazo/milza/селезёнка are not a five-country same whole form. Latin nomenclature lien/lienis is not a national synonym just because it is printed in a Latin column. French lien (bond) is not the organ; Spanish esplín and French spleen are moods; Duden Splen and Italian splene are actual national organ words and explicitly preserved for checking. No confirmed common inherited form with conserved reflex across six.',discovery_proof='R75 independent reverse exact 02801156-a splenic → 05333467-n spleen, separately from lienal → lien. No prior reference/owner exclusion splen.',entries=entries)
 return q,info
if __name__=='__main__':
 src,dst,ref=sys.argv[1:];assert sha(src)=='88f6310bc1400d669db9502419970dffed4e3e0270281aeca6e14f91ff66168a' and not pathlib.Path(dst).exists();r=json.load(gzip.open('r91-scoped-rank-receipts.json.gz'));q,i=profile(r)
 shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));assert c.execute("select 1 from candidate_selector_blind_reverse where target=? and child='02801156-a' and en_lemma='splenic'",(T,)).fetchone()
 v,created=admit(c,q,i);assert created and v['status']=='ordinary' and v['nonfull_with_derivative']==4 and v['full']==0
 store_result(c,q,v);c.execute("update candidate_selector_blind_reverse set action='new_native_ordinary_candidate' where target=? and en_lemma='splenic'",(T,));assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(173,)
 assert c.execute("select count(*) from entry where id like 'r91:member:%'").fetchone()==(4,)
 for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
 c.commit();c.close();print('ordinary: 4; SHA',sha(dst))
