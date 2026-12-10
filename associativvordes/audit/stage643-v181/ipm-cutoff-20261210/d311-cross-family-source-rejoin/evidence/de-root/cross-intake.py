"""Reconcile both raw hashes and prove a distinct root-relative component without new admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'native.json').read_text())
table='stage643_v181_reconciled_census'
def load(cid,line,k,ref,fam):
 body=raw['raw'][str(line)]
 x=json.loads(body); assert x['lang_code']=='de' and x['word']+'\t'+x['pos']==ref
 y=x['senses'][k]
 p,=db.execute('select payload from '+table+' where id=?',(cid,)).fetchone()
 v=json.loads(p); s=v['slots'][k]
 assert s['source']==[raw['source_sha'],line,k,H(body.rstrip('\r\n')),None] and s['glosses'] in (y['glosses'],y.get('raw_glosses'))
 assert v['reference']==ref and v['family']=='et11:family:'+fam and s['status']=='undecided' and not s['holds']
 assert db.execute('select development_overlay,exact_whole_slot_model from stage643_v310_effective_scope_formation where census_id=? and source_slot=?',(cid,k)).fetchone()==(None,None)
 return v,s,H(p),body,x
cid='4fc9ac14582cfc667ce6ab1391094abc1c2c40fca6662ba978338ea1121d767f'
ref='Intensivstation\tnoun'
j,s,ch,b,x=load(cid,107588,0,ref,'st')
ikey='s642:membership:ad9e3a563659dbfbbbbae29f6cc452d720f782e95672ff9df0e9ad300ba1db78'
OLD='stage643:model:tend:de:latin-pivot:intensivus'
ST='stage643:model:st:de:latin-pivot:statio'
new='et11:membership:11157'
old,=db.execute('select payload from membership where id=?',(ikey,)).fetchone()
oi=json.loads(old)
assert oi['family']=='et11:family:tend' and oi['documented_model']==OLD
assert db.execute('select model_id from binding where membership_id=?',(ikey,)).fetchone()==(OLD,)
source=oi['source']['published_binding']; r=source['source_locus']
assert r==['de',raw['source_sha'],107588,H(b),0] and H(b)!=s['source'][3]
assert [source['source_reading']]==s['glosses'] and source['source_formation']==['Determinativkompositum aus dem Adjektiv intensiv und dem Substantiv Station']
m,=db.execute('select payload from model where id=?',(ST,)).fetchone()
a,=db.execute('select payload from membership where id=?',(new,)).fetchone()
aa=json.loads(a)
assert aa['word']=='Station' and aa['documented_model']==ST and aa['documented_first_component']=='-tio'
assert db.execute('select model_id from binding where membership_id=?',(new,)).fetchone()==(ST,)
row=dict(reference=ref,census=cid,census_SHA=ch,source_readings=[s['source']],source_glosses=[s['glosses']],new_full_formation_slots=[0],
 proposed_model=ST,model_SHA=H(m),existing_model_anchor={'scope':new,'sense':aa['sense'],'name':aa['word'],'gloss':aa['gloss'],'SHA':H(a)},
 canonically_admitted=False,admitted_other_family={'scope':ikey,'SHA':H(old),'model':OLD,'original_full_line_SHA':H(b),'normalized_raw_line_SHA':H(b.rstrip('\r\n')),'no_change':True},
 analysis='Duden identifies Intensivstation as a hospital ward and Station as a hospital department under the one statio borrowing. The court decision confirms the specialized Station reading. Earlier intake pins the precisely identical native compound with two constituents; matching full-line and no-LF fingerprints verifies identity, but the current ST proof follows Station, not the previously admitted TEND reading through intensiv. The rail anchor establishes model authority only, not meaning/frequency equivalence.',
 source_links=['https://www.duden.de/rechtschreibung/Intensivstation','https://www.duden.de/rechtschreibung/Station','https://www.bundesarbeitsgericht.de/entscheidung/4-abr-8-18/'])
ic='7c70467d6078f1c4640f685a217f548841b13ccb1b9e63096e2277610c6f4c01'
z,sl,zh,_,_=load(ic,442867,0,'insolvent\tadj','solu')
hold,=z['all_prior_source_roles']
f,=db.execute('select payload from '+hold['table']+' where model=? and reference=? and reading=?',(hold['model'],z['reference'],hold['key'])).fetchone()
assert H(f)==hold['sha256']
bounded=dict(census=ic,census_SHA=zh,source=sl['source'],glosses=sl['glosses'],prior_hold_lock=hold,
 analysis='The current statute verifies the ongoing inability to make due payments as a lexical/semantic check. Duden had already supplied a direct adjective path. The earlier Pfeifer loan chronology and opposite first-component scenario remain unresolved; the legal text does not select historical direction. Preserve both scenarios and prior ranked role unchanged.',
 links=['https://www.gesetze-im-internet.de/inso/__17.html','https://www.gesetze-im-internet.de/inso/__19.html','https://www.duden.de/rechtschreibung/insolvent','https://lautwandel.de/lemma/insolvent/pfeifer_etym?formid=PF_insolvent'])
rt,=json.loads((d/'reaktion-native.json').read_text())['records']
assert rt['reference']=='Reaktionsfähigkeit\tnoun' and rt['source'][1:3]==[969577,0]
rp,=db.execute('select payload from '+table+' where id=?',(rt['census'],)).fetchone()
rr=json.loads(rp); rs=rr['slots'][0]
assert rr['reference']==rt['reference'] and rr['family']=='et11:family:ag' and rs['source']==rt['source'] and rs['glosses']==rt['gloss'] and rs['status']=='undecided' and not rs['holds']
LOOK='stage643_v310_effective_scope_formation'
assert db.execute('select development_overlay,exact_whole_slot_model from '+LOOK+' where census_id=? and source_slot=0',(rt['census'],)).fetchone()==(None,None)
pos,rmid=db.execute('select development_overlay,exact_whole_slot_model from '+LOOK+' where census_id=? and source_slot=1',(rt['census'],)).fetchone()
assert rmid=='stage643:model:ag:de:prefix:back:re:postroot:action:tion'
assert json.loads(pos)['proof']['active_model_anchor']['scope']=='et11:membership:1566'
rm,=db.execute('select payload from model where id=?',(rmid,)).fetchone()
ra,=db.execute("select payload from membership where id='et11:membership:1566'").fetchone()
ra0=json.loads(ra)
assert ra0['word']=='Reaktion' and ra0['documented_model']==rmid
assert db.execute("select model_id from binding where membership_id='et11:membership:1566'").fetchone()==(rmid,)
rsp=dict(reference=rr['reference'],census=rt['census'],census_SHA=H(rp),source_readings=[rs['source']],source_glosses=[rs['glosses']],new_full_formation_slots=[0],
 proposed_model=rmid,model_SHA=H(rm),existing_model_anchor={'scope':'et11:membership:1566','sense':ra0['sense'],'name':ra0['word'],'gloss':ra0['gloss'],'SHA':H(ra)},
 canonically_admitted=False,other_sense_scope_preserved=H(pos),
 analysis='Public Biblis education documentation explicitly defines Reaktionsfähigkeit as reacting quickly and appropriately to stimuli. Duden separates the ordinary human ability from its chemically specific reading and identifies the related adjective. The direct human donor Reaktion is active under postroot action -tion; this proof does not borrow semantic attestation from slot 1, but preserves the independently locked structure and sibling scope.',
 source_links=['https://rim.ekom21.de/biblis/webservice/oparl/v1.1/body/1/files/UGhVM0hpd2NXNFdFcExjZQ_CbYCImpEIhTEakvurzsFNV1uPkLUbrf1VVYbgyhsB/Oeffentliche_Niederschrift_Ausschuss_zur_Planung_und_Steuerung_der_Kinderbetreuung_27.01.2022.pdf#page=19','https://www.duden.de/rechtschreibung/reaktionsfaehig','https://www.duden.de/rechtschreibung/Reaktionsvermoegen'])
print(json.dumps(dict(cases={'Intensivstation':row,'Reaktionsfähigkeit':rsp},comparison_drafts={'insolvent':bounded},admission_changes=0,frequency_changes=0,shared_db_writes=0),ensure_ascii=False,sort_keys=True,indent=2))
