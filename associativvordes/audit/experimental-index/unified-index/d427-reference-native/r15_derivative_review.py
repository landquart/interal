"""Append only scoped derivatives whose first significant model element is clear.
No primary frequency or associative strength is assigned to these words.
"""
import argparse,hashlib,json,pathlib,shutil,sqlite3
from family_primary import sid
HERE=pathlib.Path(__file__).parent
BASE='33fb825912381766fced8dc3879c782e85f5accfc62c6a9cdbafe816661a8928'
MORPH={'de':('deu.derivational.v1.tsv','21a5fb2432e14fd995cc3ce1b44fef0f975c25c2e8368232df006395cf97033c'),'ru':('rus.derivational.v1.tsv','ad3c778df01ee168cb5fbebc25ef9d02195ce2337feb29e8b70405af4a6419a0')}
D='candidate:la:definio:PWN30:00957378-v';I='candidate:la:investio:PWN30:02271137-v'
# Dictionary evidence and specific semantic scope, not generic spelling matches.
ROWS=[
(D,'de','definierbar','definieren','J','-bar',21942,'admit','способный быть определённым (о слове или термине)', ['https://www.duden.de/rechtschreibung/definierbar','https://www.duden.de/rechtschreibung/definieren','https://bonn.leibniz-lib.de/dateien/atoms/files/waegele_2000_phylogenetische_systematik.pdf#page=18'],['definieren','definierbar']),
(D,'de','undefinierbar','definierbar','J','un-',8987,'await_model_rule','невозможность определить; второй формант после -bar', ['https://www.duden.de/rechtschreibung/undefinierbar','https://wittgensteinnachlass.com/ts-211/'],['definieren','definierbar','undefinierbar']),
(I,'ru','инвестирование','инвестировать','N','-ание',20258,'admit','непосредственное действие по вложению капитала', ['https://ruslang.ru/sites/default/files/doc/normativnyje_slovari/slovar_inostr_slov.pdf#page=732'],['инвестировать','инвестирование']),
(I,'ru','проинвестировать','инвестировать','V','про-',63040,'await_significant_formative','совершение акта вложения капитала; требуется разграничить вид и самостоятельный значимый формант', ['https://ru.wiktionary.org/wiki/проинвестировать','https://ruslang.ru/sites/default/files/doc/normativnyje_slovari/slovar_inostr_slov.pdf#page=732'],['инвестировать','проинвестировать'])]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(src,out,evidence):
 if sha(src)!=BASE:raise ValueError('expected R14 public native checkpoint')
 records=json.loads(evidence.read_bytes()); assert len(records)==4
 with src.open('rb') as a,out.open('xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate');d.execute('create table r15_derivative_review(family text references family,language text,word text,parent text,pos text,formative text,status text,scope text,links text,chain text,source_sha text,source_line integer,source_line_sha text,search_ordinal integer,search_path text,search_blob text,member text references entry,primary key(family,language,word)) without rowid')
 for row,r in zip(ROWS,records):
  f,l,w,parent,pos,af,line,status,scope,links,chain=row;assert r['language']==l and r['word']==w and r['source_line']==line and r['source_sha']==MORPH[l][1]
  i,p,h=r['search_ordinal'],r['search_path'],r['search_blob'];first,n,b=d.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(l,p)).fetchone();assert first<=i<first+n and b==h
  mid=None
  if status=='admit':
   model='r15:model:'+sid(f,l,af);mid='r15:binding:'+sid(f,l,w,pos,scope);lex='r15:lexeme:'+sid(l,w,pos);sense='r15:scope:'+sid(l,w,pos,scope)
   d.execute('insert or ignore into model values(?,?,?)',(model,f,l));d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,model,lex,sense,w,scope,'R15:specific_national_dictionary_and_morphynet',model,af,json.dumps(chain,ensure_ascii=False)))
  d.execute('insert into r15_derivative_review values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(f,l,w,parent,pos,af,status,scope,json.dumps(links,ensure_ascii=False),json.dumps(chain,ensure_ascii=False),r['source_sha'],line,r['source_line_sha'],i,p,h,mid))
 assert d.execute('select count(*) from entry').fetchone()[0]==8261
 assert d.execute('select count(*) from membership_register where kind="primary"').fetchone()[0]==171
 assert not d.execute('pragma foreign_key_check').fetchall();assert d.execute('pragma integrity_check').fetchone()==('ok',)
 d.commit();print(sha(out));d.close()
def capture(out):
 addresses={(l,w):(i,p,h) for l,w,i,p,h in json.loads((HERE/'r15-search-addresses.json').read_text())};records=[]
 for f,l,w,parent,pos,af,line,status,scope,links,chain in ROWS:
  path,pin=MORPH[l];p=HERE/path;assert sha(p)==pin;raw=p.read_bytes().splitlines()[line-1];data=raw.decode('utf-8').split('\t');assert data[0]==parent and data[1]==w and data[3]==pos and data[4]==af.strip('-'),data
  i,p,h=addresses[l,w];file=HERE/'search-cache'/p.replace('/','_');b=file.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h;first=int(p.split('/')[-1].split('.')[0])*2048;entry=json.loads(b)['entries'][i-first];assert entry[0]==w
  records.append(dict(language=l,word=w,source_sha=pin,source_line=line,source_line_sha=hashlib.sha256(raw).hexdigest(),search_ordinal=i,search_path=p,search_blob=h))
 out.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('destination',type=pathlib.Path);p.add_argument('--capture',action='store_true');p.add_argument('--receipt',type=pathlib.Path,default=HERE/'r15-evidence.json');a=p.parse_args();
 if a.capture:capture(a.receipt)
 main(a.source,a.destination,a.receipt)
