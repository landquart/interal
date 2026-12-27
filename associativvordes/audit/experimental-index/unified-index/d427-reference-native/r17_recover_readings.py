"""Recover 12 published R6 bindings using independently re-addressed dictionary articles;
restore the 15 omitted R8 derivational paths from identical pinned MorphyNet files.
Original private article ordinals are not asserted; primary membership and protected IDs unchanged.
"""
import argparse,hashlib,json,pathlib,shutil,sqlite3,urllib.parse,zipfile,unicodedata
from family_primary import sid
from complete_screen import SEM
HERE=pathlib.Path(__file__).parent
BASE='511b48f136a249fa99e0ac8606e9823417bc7f316f4ec415f934bc482ae24669'
WN='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59';OMW='3b941e664852f3297b6040236626065796a2aaf7d7f9eec8779a3beaa1096c2d'
MORPH={'en':('eng','5920edacc1888b14464fc5cd96beea0a721221d56d1dc0e49de22f4c7c537c50'),'fr':('fra','eaf40688e3175f21d05ee89fe3669d6f3b224e6a99b43260e24e0e1744563447'),'it':('ita','b0988c57afdaef185bf6d9e557f994d9c960b634eb6cf9f5040c1de02f66ed99'),'es':('spa','1f1d98ec6ffa7ba1ef55dcae1db3d98931f749db5390c810887c71f80a20d519')}
LS={'en':'English','fr':'French','es':'Spanish','it':'Italian'}
OMWPATH={'fr':'omw-1.4/fra/wn-data-fra.tab','it':'omw-1.4/ita/wn-data-ita.tab','es':'omw-1.4/mcr/wn-data-spa.tab'}
# Exact dictionary reading reviewed against published R6 WordNet/OMW ID, not arbitrary first dictionary sense.
SENSE={('en','astral'):0,('fr','astral'):0,('it','astrale'):0,('en','fraternal'):0,('fr','fraternel'):0,('it','fraterno'):0,('en','linear'):1,('fr','linéaire'):0,('it','lineare'):0,('en','marine'):0,('es','marino'):0,('fr','marin'):1}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads((HERE/p).read_bytes())
def norm(x):return ''.join(ch for ch in unicodedata.normalize('NFD',x.lower()) if not unicodedata.combining(ch))
def capture(out):
 assert sha(HERE/'wordnet.zip')==WN and sha(HERE/'omw-1.4.zip')==OMW
 wz=zipfile.ZipFile(HERE/'wordnet.zip');om=zipfile.ZipFile(HERE/'omw-1.4.zip');adjs=wz.read('wordnet/data.adj').decode().splitlines();vol={l:om.read(p).decode().splitlines() for l,p in OMWPATH.items()};rr6=[];rr8=[]
 lat={donor:lt for (donor,_,lt) in SEM}
 for i,f,l,w,s,m,af in load('r6-records.json')['r6']:
  syn=s.split(':')[-2];offset=syn.split('-')[0];row,=[x for x in adjs if x.startswith(offset+' ')];assert row
  if l=='en':
   cells=row.split('|',1)[0].split();n=int(cells[3],16);assert w in [cells[4+2*k] for k in range(n)];anchor={'sha256':WN,'file':'wordnet/data.adj','offset':offset}
  else:
   hits=[n for n,x in enumerate(vol[l],1) if x.startswith(syn+'\t') and x.split('\t')[-1]==w];assert len(hits)==1;anchor={'sha256':OMW,'file':OMWPATH[l],'line':hits[0]}
  path=HERE/'r6-article-local'/(l+'_'+w+'.jsonl');a=[json.loads(x) for x in path.read_bytes().splitlines() if x.strip()];n,obj=next((n,x) for n,x in enumerate(a) if x.get('word')==w and x.get('pos')=='adj');si=SENSE[l,w];assert obj['senses'][si].get('glosses');donor=f.split(':')[2];lt=lat[donor];assert norm(lt) in norm(obj.get('etymology_text','')) or (donor=='frater' and 'fraternus' in norm(obj.get('etymology_text','')))
  q=urllib.parse.quote;url=f'https://kaikki.org/dictionary/{LS[l]}/meaning/{q(w[0])}/{q(w[:2])}/{q(w)}.jsonl';rr6.append(dict(member=i,family=f,language=l,word=w,sense=s,model=m,first_component=af,url=url,article_sha=sha(path),article_ordinal=n,sense_ordinal=si,wordnet_anchor=anchor,chain=[donor,lt,w]))
 c=sqlite3.connect(HERE/'d427-r13.sqlite');morph={}
 for l,(lang,pin) in MORPH.items():
  p=HERE/(lang+'.derivational.v1.tsv');assert sha(p)==pin;morph[l]=p.read_bytes().splitlines()
 for i,f,l,w,s,m,af in load('r8-records.json')['added']:
  parent,=c.execute('select lemma from d427_r11_primary_verdict where family=? and language=?',(f,l)).fetchone();hits=[]
  for n,b in enumerate(morph[l],1):
   v=b.decode().split('\t')
   if len(v)==6 and v[:4]==[parent,w,'V','N'] and v[5]=='suffix':hits.append((n,b,v[4]))
  n,b,form=hits[0];assert len(hits)==1;rr8.append(dict(member=i,family=f,language=l,parent=parent,word=w,chain=[parent,w],morphynet_sha=MORPH[l][1],morphynet_line=n,morphynet_line_sha=hashlib.sha256(b).hexdigest(),recorded_affix=af,source_affix=form))
 out.write_text(json.dumps({'R6':rr6,'R8':rr8},ensure_ascii=False,indent=2)+'\n')
def main(src,out,receipt):
 assert sha(src)==BASE
 evidence=json.loads(receipt.read_bytes());assert len(evidence['R6'])==12 and len(evidence['R8'])==15
 with src.open('rb') as a,out.open('xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate');d.execute('create table r17_recovery_evidence(member text primary key references entry,revision text,source_json text,lexeme_readdressed integer not null)')
 for r in evidence['R6']:
  i,f,l,w,s,m,af=[r[k] for k in ['member','family','language','word','sense','model','first_component']];expect=d.execute('select family,language,word,sense,model,first_component,native_entry_restored from recovery_binding_receipt where id=?',(i,)).fetchone();assert expect==(f,l,w,s,m,af,0);assert r['wordnet_anchor']['sha256']==(WN if l=='en' else OMW)
  # The old private lexeme ID is not in the published delta. Mint a current source-backed lexical ID only; retain original membership, model, family and meaning IDs.
  lex='r17-readdressed-lexeme:'+sid(l,w,r['article_sha'],r['article_ordinal']);d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(i,m,lex,s,w,None,'R17:documented_R6_readdressed',m,af,json.dumps(r['chain'],ensure_ascii=False)));d.execute('insert into r17_recovery_evidence values(?,?,?,1)',(i,'R6',json.dumps(r,ensure_ascii=False,sort_keys=True)))
 for r in evidence['R8']:
  i=r['member'];assert d.execute('select word,first_component,chain from entry where id=?',(i,)).fetchone()==(r['word'],r['recorded_affix'],None);assert r['morphynet_sha']==MORPH[r['language']][1]
  d.execute('update entry set chain=? where id=?',(json.dumps(r['chain'],ensure_ascii=False),i));d.execute('insert into r17_recovery_evidence values(?,?,?,0)',(i,'R8',json.dumps(r,ensure_ascii=False,sort_keys=True)))
 d.execute('create view recovery_binding_current as select r.*,case when e.member is not null then 1 else r.native_entry_restored end current_native_entry from recovery_binding_receipt r left join r17_recovery_evidence e on e.member=r.id')
 assert d.execute('select count(*) from entry').fetchone()==(8279,);assert d.execute('select count(*) from model').fetchone()==(4081,);assert d.execute('select count(*) from membership_register where kind="primary"').fetchone()==(171,)
 assert d.execute('select sum(current_native_entry) from recovery_binding_current').fetchone()==(83,);assert not d.execute('pragma foreign_key_check').fetchall();assert d.execute('pragma integrity_check').fetchone()==('ok',)
 d.commit();print(sha(out));d.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('destination',type=pathlib.Path);p.add_argument('--capture',action='store_true');p.add_argument('--receipt',type=pathlib.Path,default=HERE/'r17-evidence.json');a=p.parse_args();
 if a.capture:capture(a.receipt)
 main(a.source,a.destination,a.receipt)
