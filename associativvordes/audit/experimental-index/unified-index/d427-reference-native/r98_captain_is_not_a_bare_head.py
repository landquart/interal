"""Reproduce every original national source path. Rejection is of assigning a maritime office to the bare HEAD etymon, never of the derivational relationship itself."""
import json,sqlite3,sys,pathlib,hashlib,shutil,zipfile
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
t='09892831-n';src,dst,ref=sys.argv[1:];assert sha(src)=='2fae94ffd31aed4cc83a37c48dec340ffd234d1fa9d98cdcc1d44c81a85434af' and not pathlib.Path(dst).exists()
assert sha('etymdb_values.csv')=='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54' and sha('etymdb_links_info.csv')=='d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10'
rows=json.load(open('r19-named-donors.json'))['ordinary'];r=next(q for q in rows if q['target_synset']==t and q['donor_id']==1072);assert r['donor_form']=='caput' and set(r['language_paths'])=={'en','es','it'}
edges={i for v in r['language_paths'].values() for i in v['path']};idx={}
for i,line in enumerate(open('etymdb_links_info.csv'),1):
 if i in edges:
  rel,a,b=line.strip().split('\t')[:3];idx[i]=(rel,int(a),int(b))
need={k for _,a,b in idx.values() for k in (a,b)};S={}
for line in open('etymdb_values.csv'):
 x=line.rstrip().split('\t');k=int(x[0])
 if k in need:S[k]=(x[1],x[3],x[4] if len(x)>4 else '')
wn=zipfile.ZipFile('wordnet.zip')
enlines={x[:8]:x for x in wn.read('wordnet/data.noun').decode().splitlines() if x[:8].isdigit()};assert 'the naval officer in command of a military ship' in enlines[t[:8]] and 'the post of captain' in enlines['00589769']
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));c.execute('create table selection_title_vs_etymon(target text,origin_id int,lang text,source_word text,intervening_title text,all_reference_edges text,scope_result text,primary key(target,origin_id,lang)) without rowid')
for l,v in sorted(r['language_paths'].items()):
 e=[idx[k] for k in v['path']];assert all(x[2]==y[1] for x,y in zip(e,e[1:])) and e[-1][2]==1072 and S[1072][1:] == ('caput','head')
 rel,title,old=e[-1];assert S[title][0]=='la-lat' and S[title][1] in ('capitāneus','capitaneus') and v['derivative_synset']=='00589769-n' and v['role']=='parent'
 note='Specific office of commander is a meaning of the independently formed professional title capitaneus and its national continuations, not a bare meaning of caput in these cited records. Historical morphological route is retained, independently supported by Heidelberg Academy Deutsches Rechtswörterbuch https://drw.hadw-bw.de/drw-cgi/zeige?index=lemmata&term=kapitaen and RAE https://dle.rae.es/capitán ; Princeton 09892831-n (serving officer) is not 00589769-n (post). No arbitrary modern Interal -an stripping and no transfer of the earlier airship or military-rank vote. Potential derivatives in an actual HEAD family are a separate question, not rejected for semantic shift.'
 c.execute('insert into selection_title_vs_etymon values(?,?,?,?,?,?,?)',(t,1072,l,S[e[0][1]][1],S[title][1],json.dumps(v['path']),note))
v='current_candidate_source_disposition';before=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute(before.replace(v,'r97_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='09892831-n' and p.donor_language='la' and p.donor_form='caput' then 'R98_national_office_at_independently_formed_title_not_an_extra_bare_HEAD_family' else p.latest_disposition end latest_disposition from r97_current_source_status p")
# Keep outside alternative sources (including direct captain forms) if any; only this ancestor path has been closed.
c.execute("update selection_expensive_work set work='review_title_not_this_bare_ancestor' where target=? and origin_id=1072",(t,))
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(6,)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(176,)
for tb in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tb+' except select * from main.'+tb).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('R19 6; sha',sha(dst))
