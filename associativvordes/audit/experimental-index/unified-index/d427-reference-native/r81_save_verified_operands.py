"""Preserve nationally verified operands immediately; do not upgrade insufficient observations to a class."""
import sqlite3,sys,shutil,json,pathlib,hashlib,gzip
from r81_sexus_profile import build
from associative_candidate_selector import select
from associative_selector_native import store_result
src,dst,ref=sys.argv[1:];sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert sha(src)=='9363da203e4a028baaed279afa6daa5b4e1724d67dd34c5f94ae5ababbf58fe6' and not pathlib.Path(dst).exists()
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));measures=json.load(open('r81-national-measurements.json'))
c.execute('create table r81_verified_national_operand(target text,lang text,lemma text,speech_category text,verified_lower real,receipt text,primary key(target,lang)) without rowid')
for k,m in measures.items():
 fam,l=k.split('/');t={'syllable':'06304671-n','sex':'05006898-n'}[fam];w=m['lemma'].split('/')[0];assert m['lower']>=3
 c.execute('insert into r81_verified_national_operand values(?,?,?,?,?,?)',(t,l,w,'n',m['lower'],json.dumps(m,ensure_ascii=False,sort_keys=True)))
 if fam=='syllable':c.execute('insert into r58_syllabe_scope values(?,?,?,?,?)',(t,l,w,'primary_N_threshold_confirmed_no_EN_derivatives',json.dumps(m,ensure_ascii=False,sort_keys=True)))
case,info=build(measures,json.load(gzip.open('r75-checked-ranks.json.gz')));result=select(case);assert result['full']==3 and result['nonfull_with_derivative']==1 and result['status'] not in ('hybrid','ordinary')
# Milestone ID for reproducible historic output; keep canonical future positive ID free.
case['id']='r81:operands:'+case['target'];store_result(c,case,result)
assert c.execute('select count(*) from unified_index_family_catalog').fetchone()==(171,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
