"""Resolve nine independently discovered new target senses, not a bulk rejection of all 327 similar-word leads."""
import json,gzip,sys,pathlib,sqlite3,shutil,hashlib,zipfile,ast,re,unicodedata
from associative_candidate_selector import select
from associative_selector_native import store_result
from prepare_shared_candidate_inputs import key
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='866da3d770a0e3e5e3613b4f23b47f817c2a7f24e8326dbce3f8b76dd0e6b807' and not pathlib.Path(dst).exists()
cases={'00056087-n':'эмиграция как отъезд переселенцев, не коллектив эмигрантов','00464894-n':'гольф как игра с лунками, не площадка либо предмет одежды','04497962-n':'тоннель как физический (обычно подземный) проход, не сеть передачи данных','06622709-n':'телеграмма как сообщение, переданное телеграфом, не приложение или разновидность кабеля','06660520-n':'эмбарго как установленное властями ограничение торговли, не судебное наложение ареста на имущество','07487375-n':'ностальгия как тоска по прошлому, не только тоска по родине','08180639-n':'пролетариат как социальный класс наёмных работников, не отдельный работник','10199489-n':'иммигрант как лицо, приехавшее в страну для проживания, не любой временный посетитель','06037666-n':'биология как наука о живых организмах, не свойства или история одного вида'}
pool=json.load(gzip.open('r82-alt-earlier-type.private.gz'));assert len(pool)==327
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));c.execute('create table selection_alt_verified_whole_word(target text,lang text,source_word text,comparison_word text,comparison_width int,distance int,formal_pass int,review text,primary key(target,lang)) without rowid')
for t,note in cases.items():
 f,L=pool[t];assert f in L.values() and len(L)==6
 assert c.execute("select earlier_scope from selection_alt_scope_queue where target=?",(t,)).fetchone()==('outside_prior_union',)
 for lang,w in L.items():
  d,wl,ok=calc(f,w);assert ok
  u=dict(en='Princeton WordNet3',de='OdeNet 1.4 via ILI',es='MCR Spanish WordNet 3.0',fr='WOLF via OMW1.4',it='MultiWordNet Italian via OMW1.4',ru='RuWordNet 2021 interlingual index')[lang]
  c.execute('insert into selection_alt_verified_whole_word values(?,?,?,?,?,?,?,?)',(t,lang,w,f,wl,d,ok,note+'; national directly aligned lexical source '+u+' #'+t+'; RAE/ASALE https://dle.rae.es/'+L['es']))
 assert c.execute('select sum(formal_pass) from selection_alt_verified_whole_word where target=?',(t,)).fetchone()==(6,)
 case={'id':'r83:type3:'+t,'target':t,'earlier_type':{'type':3,'exact_scope_ref':'selection_alt_verified_whole_word:'+t},'countries':{}};store_result(c,case,select(case))
 c.execute("update selection_alt_scope_queue set method_gate='stop_exact_previously_substantiated_type' where target=?",(t,))
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(171,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('9 targets, 54 national verified cells; SHA',sha(dst))
