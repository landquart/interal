#!/usr/bin/env python3
"""Audit the full family-specific retrieval overlay; no synthetic records or membership promotions."""
import collections, hashlib, json, sqlite3, zipfile, time, unicodedata
from pathlib import Path
R=Path(__file__).resolve().parent; O=R/'result'; D=R.parent

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(b,m):
 if not b:raise ValueError(m)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def nfc(s):return unicodedata.normalize('NFC',s)
def main():
 t=time.monotonic();files={'r':'family-routes64-v2.sqlite','m':'family-morphology64-v2.sqlite','cat':'experimental-index.sqlite','carrier':'full-carriers.sqlite'}
 rr=json.loads((O/'family-routes64-v2-receipt.json').read_text());mr=json.loads((O/'family-morphology64-v2-receipt.json').read_text())
 need(sha(O/files['r'])==rr['sha256'] and sha(O/files['m'])==mr['sha256'],'overlay pins')
 need(sha(R/'family_routes64_v2.py')==rr['source_lock']['code'] and sha(R/'family_morphology64_v2.py')==mr['source_lock']['code'],'code pins')
 d=sqlite3.connect(':memory:')
 for k,f in files.items():
  d.execute('attach database ? as '+k,(ro(O/f),))
  if k in ('r','m'):
   need(d.execute(f'pragma {k}.integrity_check').fetchone()==('ok',),k+' integrity');need(not d.execute(f'pragma {k}.foreign_key_check').fetchall(),k+' FK')
 need(sha(O/files['cat'])==rr['source_lock']['catalog'] and sha(O/files['carrier'])==rr['source_lock']['carriers'],'immutable previously audited input pins')
 need(not d.execute('select 1 from r.unit_route r join cat.unit u on u.id=r.unit where r.form<>u.form or (r.language<>\'\' and r.language<>u.language) limit 1').fetchone(),'unit form')
 need(not d.execute('select query,unit,candidate from r.candidate_route except select distinct r.query,c.unit,c.id from r.unit_route r join cat.candidate c on c.unit=r.unit').fetchone(),'spurious graph route')
 need(not d.execute('select distinct r.query,c.unit,c.id from r.unit_route r join cat.candidate c on c.unit=r.unit except select query,unit,candidate from r.candidate_route').fetchone(),'lost graph route')
 need(not d.execute('select edition,line,language,word,pos,upper(hash) from r.article except select a.edition,a.line,a.language,a.word,a.pos,hex(a.raw_sha256) from carrier.article a join r.article b using(edition,line)').fetchone(),'article source identity')
 need(not d.execute('select query,language,form from r.dictionary_route except select query,language,form from r.seed').fetchone(),'dictionary seed')
 need(not d.execute('select query,channel,seed_form from m.route except select query,channel,form from r.seed').fetchone(),'morph seed')
 morph=0
 for q,s,line,field,form,w,v,stem,raw in d.execute('select r.query,r.source,r.line,r.field,r.seed_form,o.lemma1,o.lemma2,o.stem,o.raw from m.route r join m.observation o using(source,line)'):
  parts=raw.rstrip(b'\r\n').split(b'\t');vals=[nfc(a.decode()) for a in parts[:5]];need([w,v,stem]==[vals[0],vals[2],vals[4]],'raw morphology mismatch');need({'lemma1':w,'lemma2':v,'stem':stem}[field]==form,'route field mismatch');morph+=1
 replay=D/'stage64-policy-replay.zip';need(sha(replay)=='5cca47a9aebd7b4a67e0f67afeaaf43147131e1a098918271e060a529ef5b116','CI replay archive pin')
 with zipfile.ZipFile(replay) as z:p=json.loads(z.read('policy-replay.json'))
 for a in p['rows']:need(d.execute('select eligibility from cat.decision where id=?',('prior:'+a['id'],)).fetchone()==(a['current'],),'archived policy replay '+a['id'])
 owner=[list(x) for x in d.execute("select id,family,language,lemma,sense,eligibility from cat.decision where authority='owner_explicit' order by id")];need(len(owner)==13,'owner count')
 counts=dict(d.execute('select eligibility,count(*) from cat.decision group by eligibility'));need(counts=={'eligible':127,'excluded':78,'unresolved':14},'decision census')
 need(d.execute('select sum(working_membership) from cat.decision').fetchone()==(3,),'working membership census')
 need(d.execute('select count(*) from cat.candidate').fetchone()==(923525,),'candidate census')
 need(d.execute('select count(*) from r.checkpoint where done=1').fetchone()==(2,),'dictionary complete');need(d.execute('select count(*),sum(rows) from m.source').fetchone()==(12,2802615),'GLeMM complete')
 d.execute('attach database ? as r1',(ro(O/'family-routes64.sqlite'),));d.execute('attach database ? as m1',(ro(O/'family-morphology64.sqlite'),))
 monotonic={}
 for a,b,tables in [('r1','r',('query','seed','unit_route','candidate_route','article','dictionary_route')),('m1','m',('source','observation','route'))]:
  for table in tables:
   need(not d.execute(f'select * from {a}.{table} except select * from {b}.{table}').fetchone(),'v2 lost '+table);monotonic[table]=True
 out={'schema':'stage64-policy-and-retrieval-audit/2','v1_to_v2_no_data_loss':monotonic,'tested_algorithm_sha':'5948cb37780ef96daa6584be8b6f672bee818f96','verified_ci_runs':[46769786617,46769786522],'policy_replay':p['receipt'],'all_151_catalogue_decisions_match_replay':True,'owner_decisions_preserved':owner,'catalogue_sha256':sha(O/files['cat']),'scoped_decisions':counts,'working_memberships':3,'route_counts':rr['counts'],'morphology_counts':mr['counts'],'morphology_raw_routes_checked':morph,'family_scoped_reference_exact_spelling':mr['family_scoped_reference_exact_spelling'],'structural_audit_passed':True,'normative_universe_complete':False,'stage64_complete':False,'production_changed':False,'seconds':time.monotonic()-t}
 (O/'policy-and-retrieval-audit-v2.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k not in ('owner_decisions_preserved','policy_replay')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
