"""Append six specific national readings; no associative score or primary claim."""
import argparse,hashlib,json,pathlib,shutil,sqlite3
from family_primary import sid
HERE=pathlib.Path(__file__).parent
BASE='add82197f89e61e970d6bd63eac2d6d260fc1c1fa305c6897ee4950a93346d38'
D='candidate:la:definio:PWN30:00957378-v';I='candidate:la:investio:PWN30:02271137-v'
# Original national spelling and source-documented path; normalized address is a separate field.
ROWS=[
(D,'de','undefinierbar','J','-bar','не поддающийся определению (в отношении термина)', ['https://www.duden.de/rechtschreibung/undefinierbar','https://www.duden.de/rechtschreibung/definierbar','https://www.duden.de/rechtschreibung/definieren','https://wittgensteinnachlass.com/ts-211/'],['definieren','definierbar','undefinierbar'],'MorphyNet DE lines 21942, 8987; p.29 first significant suffix remains -bar; no new model'),
(D,'de','Definition','N','-ition','определение значения термина', ['https://www.duden.de/rechtschreibung/Definition','https://cld.bbaw.de/lemma/lat/definitio'],['definire','definitio','Definition'],'Duden attests Latin loan; Lewis & Short confirms derivation from definio'),
(I,'de','Investition','N','-ition','вложение капитала в экономические активы', ['https://www.duden.de/rechtschreibung/Investition','https://www.duden.de/rechtschreibung/investieren'],['investieren','Investition'],'Duden Herkunft: zu investieren (a)'),
(I,'de','Investment','N','-ment','капиталовложение, финансовая инвестиция', ['https://www.duden.de/rechtschreibung/Investment'],['invest','investment','Investment'],'Duden English loan with derivational source to invest'),
(I,'de','investiv','J','-iv','предназначенный для вложения средств в экономические активы', ['https://www.duden.de/rechtschreibung/investiv','https://www.duden.de/rechtschreibung/investieren'],['investieren','investiv'],'Duden explicitly relates to investieren'),
(I,'ru','инвестиция','N','-иция','вложение капитала в предприятие или отрасль', ['https://ruslang.ru/sites/default/files/doc/normativnyje_slovari/slovar_inostr_slov.pdf#page=732','https://www.duden.de/rechtschreibung/Investition'],['investieren','Investition','инвестиция'],'Normative Russian Dictionary of Foreign Words relates Russian noun to German Investition; preserve borrowed suffix adaptation')]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(src,out,receipt):
 assert sha(src)==BASE
 addresses={(l,w):(i,p,h) for l,w,i,p,h in json.loads(receipt.read_bytes())}
 with src.open('rb') as a,out.open('xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate');d.execute('create table r16_native_evidence(member text primary key references entry,family text references family,language text,word text,scope text,model_element text,source_urls text,source_note text,search_ordinal integer,search_path text,search_blob text)')
 for f,l,w,pos,af,scope,links,chain,note in ROWS:
  i,p,h=addresses[l,w.lower()];first,n,b=d.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(l,p)).fetchone();assert first<=i<first+n and b==h
  if w=='undefinierbar':
   model,=d.execute("select m.id from model m join entry e on e.model=m.id where m.family=? and m.language=? and e.word='definierbar' and e.first_component='-bar'",(f,l)).fetchone()
  else:
   assert not d.execute('select 1 from entry e join model m on e.model=m.id where m.family=? and m.language=? and e.word=?',(f,l,w)).fetchone()
   model='r16:model:'+sid(f,l,af);d.execute('insert or ignore into model values(?,?,?)',(model,f,l))
  mid='r16:binding:'+sid(f,l,w,pos,scope);lex='r16:lexeme:'+sid(l,w,pos);sense='r16:scope:'+sid(l,w,pos,scope)
  d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,model,lex,sense,w,scope,'R16:specific_source_documented_formation',model,af,json.dumps(chain,ensure_ascii=False)))
  d.execute('insert into r16_native_evidence values(?,?,?,?,?,?,?,?,?,?,?)',(mid,f,l,w,scope,af,json.dumps(links,ensure_ascii=False),note,i,p,h))
 # The old review now has its exact later binding in the native model; keep the historical R15 row unchanged and show current status by a view.
 d.execute("create view r15_16_derivative_status as select r.*, coalesce(e.member,r.member) current_member, case when e.member is not null then 'admit_same_model' else r.status end current_status from r15_derivative_review r left join r16_native_evidence e on e.family=r.family and e.language=r.language and e.word=r.word")
 assert d.execute('select count(*) from entry').fetchone()==(8267,);assert d.execute('select count(*) from model').fetchone()==(4081,)
 assert d.execute('select count(*) from membership_register where kind="primary"').fetchone()==(171,)
 assert not d.execute('pragma foreign_key_check').fetchall();assert d.execute('pragma integrity_check').fetchone()==('ok',)
 d.commit();print(sha(out));d.close()
def capture(out):
 a=json.loads((HERE/'r15-search-addresses.json').read_text())+json.loads((HERE/'r16-search-addresses-fast.json').read_text());m={(l,w):(i,p,h) for l,w,i,p,h in a};r=[]
 for _,l,w,*_ in ROWS:
  i,p,h=m[l,w.lower()];data=(HERE/'search-cache'/p.replace('/','_')).read_bytes();assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==h;first=int(p.split('/')[-1].split('.')[0])*2048;entry=json.loads(data)['entries'][i-first];assert entry[0]==w.lower();r.append((l,w.lower(),i,p,h))
 out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('destination',type=pathlib.Path);p.add_argument('--capture',action='store_true');p.add_argument('--receipt',type=pathlib.Path,default=HERE/'r16-evidence.json');a=p.parse_args();
 if a.capture:capture(a.receipt)
 main(a.source,a.destination,a.receipt)
