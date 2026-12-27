"""Replay R20 directly onto the exact R17 native SQLite, keeping R19 retrieval separate from reviewed decisions."""
import argparse,hashlib,json,pathlib,shutil,sqlite3
H=pathlib.Path(__file__).parent
BASE='358f3dbe4be1ec3f19e1c9c15bfb914a41303d5e32b6115f5e8bcd24ebc8d36f'
F='method:p28:atom'
# Diverse identical-looking national words may have different senses: retain the exact attested reading.
R=[
 ('de','Atom','atomar','adjective','-ar',0,'относящийся к атому как единице химического элемента','https://grammis.ids-mannheim.de/affixe/299388','https://www.duden.de/rechtschreibung/atomar'),
 ('en','atom','heteroatom','noun','hetero-',13971,'атом другого элемента, замещающий углерод в органической структуре (оговорённое химическое значение)','https://goldbook.iupac.org/terms/view/D01699','https://goldbook.iupac.org/terms/view/H02790'),
 ('de','Atom','Heteroatom','noun','hetero-',4635,'атом другого элемента на месте углеродного атома в органическом соединении','https://www.duden.de/rechtschreibung/Heteroatom','https://www.duden.de/rechtschreibung/Atom'),
 ('fr','atome','hétéroatome','noun','hétéro-',10097,'атом элемента, отличного от углерода и водорода, в органическом соединении','https://www.larousse.fr/dictionnaires/francais/h%C3%A9t%C3%A9roatome/39754','https://www.larousse.fr/dictionnaires/francais/atome'),
 ('es','átomo','heteroátomo','noun','hetero-',7893,'атом иного элемента, чем углерод, в кольце гетероциклического соединения; не любой компонент кольца','https://amyd.quimica.unam.mx/pluginfile.php/5376/mod_resource/content/156/CURSO.pdf','https://amyd.quimica.unam.mx/pluginfile.php/14350/mod_resource/content/1/Nomenclatura%20I.pdf'),
 ('it','atomo','eteroatomo','noun','etero-',11863,'атом, отличный от углерода, входящий в кольцо циклического органического соединения','https://www.treccani.it/vocabolario/eteroatomo/','https://www.treccani.it/vocabolario/atomo/')]
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def key(*a):return hashlib.sha256(json.dumps(a,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def apply(db,out,pilot,attest):
 assert sha(db)==BASE and not pathlib.Path(out).exists()
 review=json.load(open(pilot));receipts=json.load(open(attest));assert len(review['rows'])==24 and review['language_cells']==144
 with open(db,'rb') as a,open(out,'xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 d.execute('create table r20_candidate_review(donor text,target_synset text,source_ids text not null,decision text not null,note text not null,primary key(donor,target_synset)) without rowid')
 d.execute('create table r20_language_review(donor text,target_synset text,language text,source_target_count integer,reviewed_slot integer,slot_disposition text,derivative_rows text not null,frequency_addresses text not null,primary key(donor,target_synset,language),foreign key(donor,target_synset) references r20_candidate_review) without rowid')
 d.execute('create table r20_entry_evidence(member text primary key,family text references family,language text,word text,formation text,word_pos text,source_urls text,source_row integer,source_line_sha256 text,search_id integer,search_path text,git_blob text,source_lexeme_id text not null,gate_disposition text not null) without rowid')
 d.execute('create table r20_frequency_address(language text,word text,search_id integer,search_path text,git_blob text,source_ipm text not null,primary key(language,word)) without rowid')
 for a in review['rows']:
  sk=a['donor'],a['target'];d.execute('insert into r20_candidate_review values(?,?,?,?,?)',(*sk,json.dumps(a['origin_ids']),a['witness_verdict'],a['review']))
  for l,v in sorted(a['languages'].items()):d.execute('insert into r20_language_review values(?,?,?,?,?,?,?,?)',(*sk,l,v['national_target_lexicon_entries'],v['reviewed_target_slot'],v['reviewed_target_interpretation'],json.dumps(v['matched_derivative_routes'],sort_keys=True),json.dumps(v['frequency_addresses'],ensure_ascii=False)))
 d.execute('create table r20_national_lexical_source(donor text,target_synset text,language text,lemma text,source text,reading_review text,disposition text,primary key(donor,target_synset,language),foreign key(donor,target_synset,language) references r20_language_review) without rowid')
 for a in review['rows']:
  for l,v in a['languages'].items():
   if 'national_source_recheck' in v:
    x=v['national_source_recheck'];d.execute('insert into r20_national_lexical_source values(?,?,?,?,?,?,?)',(a['donor'],a['target'],l,x['lemma'],x['ref'],x['reading_review'],x['disposition']))
 assert d.execute('select count(*) from r20_national_lexical_source').fetchone()==(21,)
 d.execute('create table r20_french_scope_correction(donor text,target_synset text,language text,proof text not null,foreign key(donor,target_synset,language) references r20_language_review,primary key(donor,target_synset,language)) without rowid')
 for a in review['rows']:
  for l,v in a['languages'].items():
   if 'adjudicated_replacement' in v:d.execute('insert into r20_french_scope_correction values(?,?,?,?)',(a['donor'],a['target'],l,json.dumps(v['adjudicated_replacement'],ensure_ascii=False,sort_keys=True)))
 d.execute('create table r20_frequency_upper_bound(language text,word text,maximum_observed_ipm real,primary_noun_threshold real,admission_supported integer check(admission_supported=0),primary key(language,word),foreign key(language,word) references r20_frequency_address) without rowid')
 def check_addr(v):
  start,n,b=d.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(v['language'],v['path'])).fetchone()
  assert start<=v['ordinal']<start+n and v['git_blob']==b
 for k,v in sorted(review['frequency_addresses'].items()):
  check_addr(v);assert k==v['language']+':'+v['word'] and all(x[1]>0 for x in v['positive_ipm'])
  d.execute('insert into r20_frequency_address values(?,?,?,?,?,?)',(v['language'],v['word'],v['ordinal'],v['path'],v['git_blob'],json.dumps(v['positive_ipm'],ensure_ascii=False)))
 for k,v in sorted(review['upper_bound_decisions'].items()):
  l,w=k.split(':',1);d.execute('insert into r20_frequency_upper_bound values(?,?,?,?,0)',(l,w,v['max_observed_lemma_ipm'],v['threshold_noun']))
 added=[]
 for l,base,w,pos,af,line,gloss,u,v in R:
  rid=l+':'+w.lower()
  a=receipts[rid];assert a['word']==w.lower() and a['language']==l and a['source_row']==line
  if a.get('ordinal') is not None:check_addr(a)
  assert d.execute('select 1 from family where id=? and form=?',(F,'atom')).fetchone()
  assert not d.execute('select 1 from entry e join model m on e.model=m.id where m.family=? and m.language=? and e.word=?',(F,l,w)).fetchone()
  mid='r20:reading:'+key(F,l,w,gloss);lex='r20:lexeme:'+key(l,w,pos);sid='r20:scope:'+key(l,w,gloss)
  gate='no_associative_chain_full_primary' if l=='fr' else 'do_not_count_chain_primary_status_not_established'
  d.execute('insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition,source_row) values(?,?,?,?,?,?,?,?,?,?,?)',(mid,F,l,lex,w,pos,sid,gloss,'verified_derivative_evidence',gate,line or None))
  d.execute('insert into r20_entry_evidence values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(mid,F,l,w,af,pos,json.dumps([u,v],ensure_ascii=False),line or None,a.get('morphynet_line_sha256'),a.get('ordinal'),a.get('path'),a.get('git_blob'),lex,gate))
  added.append((l,w))
 assert len(added)==len(receipts)==6
 d.execute('create table r20_atom_national_gate(family text references family,language text,applicable_pos text,primary_scope text,chain_countable integer check(chain_countable in(0,1)),status text,reason text,primary key(family,language)) without rowid')
 for l in ['de','en','es','fr','it','ru']:
  primary=d.execute("select member from recovery_primary_receipt where family=? and language=? and lower_ipm>=3",(F,l)).fetchall()
  assert len(primary)==(1 if l=='fr' else 0)
  d.execute('insert into r20_atom_national_gate values(?,?,?,?,?,?,?)',(F,l,'noun',primary[0][0] if primary else None,0,'full_primary' if primary else 'incomplete_not_established','p28_atom_object_requires_noun_only; positive FR lower bound >=3' if primary else 'No proof of absence from missing registered primary; source derivative evidence does not establish a countable national chain'))
 d.execute("""create view r20_atom_readings as select m.family,m.language,e.word,e.sense,e.chain,e.first_component,'preexisting_binding' kind,g.status,g.chain_countable from entry e join model m on m.id=e.model join r20_atom_national_gate g on g.family=m.family and g.language=m.language union all select t.family,t.language,h.word,h.sense,json_array(case t.language when 'en' then 'atom' when 'de' then 'Atom' when 'fr' then 'atome' when 'es' then 'átomo' when 'it' then 'atomo' end,h.word),t.formation,'reviewed_derivative',g.status,g.chain_countable from r20_entry_evidence t join history h on t.member=h.id join r20_atom_national_gate g on g.family=t.family and g.language=t.language union all select h.family,h.language,h.word,h.sense,null,null,'primary',g.status,g.chain_countable from history h join r20_atom_national_gate g on g.family=h.family and g.language=h.language where h.role='primary'""")
 assert d.execute('select count(*) from entry').fetchone()==(8279,)
 assert d.execute('select count(*) from r20_atom_readings').fetchone()==(12,)
 assert d.execute('select count(*) from family').fetchone()==(137,)
 assert d.execute("select count(*) from membership_register where kind='primary'").fetchone()==(171,)
 assert d.execute('select count(*) from r20_language_review').fetchone()==(144,)
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();q=d.execute('select count(*) from model').fetchone()[0];d.close();print('R20',sha(out),'models',q,'added',added)
if __name__=='__main__':
 import sys;apply(*sys.argv[1:])
