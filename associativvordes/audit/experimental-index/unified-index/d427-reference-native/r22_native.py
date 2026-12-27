"""Install derivative-first exact source pointers on the same research SQLite. No normative root or countable chain is added."""
import sqlite3,json,gzip,sys,pathlib,shutil,hashlib
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(source,out,r):
 assert sha(source)=='fb6ab47f82cbc12d44557a97169fc2811c9118b227e1c6689a1bb7c81cc14257'
 assert not pathlib.Path(out).exists()
 b=json.loads(gzip.decompress(pathlib.Path(r).read_bytes()));assert len(b['rows'])==6408 and b['tested_target_count']==29223 and b['source_pointer_count']==53241
 with open(source,'rb') as a,open(out,'xb') as f:shutil.copyfileobj(a,f)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 d.execute('create table r22_derivative_first(target_synset text,origin_id int,origin_language text,origin_form text,lexical_routes text,primary key(target_synset,origin_id)) without rowid')
 for x in b['rows']:d.execute('insert into r22_derivative_first values(?,?,?,?,?)',(x['target'],x['origin_id'],x['origin_language'],x['origin_form'],json.dumps(x['checked_l'],sort_keys=True)))
 q=d.execute("select lexical_routes from r22_derivative_first where target_synset='05311054-n' and origin_id=107633").fetchone();assert q and set(json.loads(q[0]))=={'de','en','es','fr'}
 d.execute('create table r22_checked_source_error(target_synset text,donor_language text,donor_form text,source_id int,evidence text not null,decision text not null,primary key(target_synset,donor_language,donor_form),foreign key(target_synset,donor_language,donor_form) references r21_source_sense(target_synset,donor_language,donor_form)) without rowid')
 d.execute('insert into r22_checked_source_error values(?,?,?,?,?,?)',('05254795-n','la','pīlum',152072,json.dumps({'distinct_attested_hair_lexeme':75426,'ambiguous_source_key':428,'incorrect_for_this_sense_edge':673243,'R19_source_paths':{'es':[377727,673243],'fr':[723653,673243],'it':[112604,673243]},'national_checks':{'en':'hair, pile: separate dictionary etymologies of pile concerning fine hair vs stake','de':'Haar; Duden epilieren explicitly derives the hair element from pilus','fr':'poil; CNRTL explicitly gives pilus for this meaning','es':'pelo, from pilus, not the projectile','it':'pelo/peloso, Treccani gives pilus','ru':'волосы/волосяной покров; no Russian witness for R19 spear path'},'sources':['https://cld.bbaw.de/lemma/lat/pilum','https://www.collinsdictionary.com/dictionary/english/pile','https://www.duden.de/rechtschreibung/epilieren','https://www.cnrtl.fr/etymologie/poil','https://dle.rae.es/pelo','https://www.treccani.it/vocabolario/peloso/']},ensure_ascii=False,sort_keys=True),'reject_the_exact_javelin_donor_route_for_hair; retain_distinct_hair_pilus_review; never_reject_all_related_words'))
 assert d.execute('select count(*) from (select distinct target_synset,origin_language,origin_form from r22_derivative_first)').fetchone()==(5866,)
 assert d.execute('select count(distinct target_synset) from r22_derivative_first').fetchone()==(2886,)
 assert d.execute('select count(*) from family').fetchone()==(137,) and d.execute('select count(*) from entry').fetchone()==(8279,)
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();d.close();print('R22',sha(out))
if __name__=='__main__':run(*sys.argv[1:])
