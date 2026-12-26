import json,sqlite3,sys
def apply(db,data):
 c=sqlite3.connect(db);c.execute('pragma foreign_keys=on');c.execute('begin');c.execute('create table hybrid_independent_input(donor_lang text,donor text,target_synset text,child_v5_family text,child_synset text,en_child text,en_parent text,earlier_route text,direct_form_locators text,independent_derivative_leads text, primary key(donor_lang,donor,target_synset,child_v5_family,child_synset,en_child,en_parent,earlier_route)) without rowid')
 for l,w,ps,f,cs,ew,ep,route,di,der in json.load(open(data)):
  assert der and all(len(set(di)-{l2})>=4 for l2 in der)
  c.execute('insert into hybrid_independent_input values(?,?,?,?,?,?,?,?,?,?)',(l,w,ps,f,cs,ew,ep,route,json.dumps(di,ensure_ascii=False),json.dumps(der,ensure_ascii=False)))
 assert c.execute('select count(*) from hybrid_independent_input').fetchone()==(211,)
 assert c.execute('select count(*) from reviewed_derivative_route').fetchone()==(8188,)
 assert c.execute('select count(*) from entry').fetchone()==(8271,)
 assert not c.execute('pragma foreign_key_check').fetchall()
 c.commit()
if __name__=='__main__':apply(*sys.argv[1:])
