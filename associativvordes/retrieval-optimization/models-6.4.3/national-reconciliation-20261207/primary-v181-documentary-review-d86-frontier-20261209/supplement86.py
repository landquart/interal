"""Reproduce the two German frequency-blocker scenarios without changing assignments."""
import hashlib,json,pathlib,sqlite3,sys
import validator as v
db,ptr,out=sys.argv[1:]
c=sqlite3.connect(pathlib.Path(db).as_uri()+'?mode=ro&immutable=1',uri=True)
rows=v.load(ptr)
exact=lambda family,source:[x for x in rows if x['family'].endswith(':'+family) and x['source'][1]==source]
ords=exact('ordin',6536627); pon=exact('pon',10807)
assert [x['source'][2] for x in ords]==[0]
assert sorted(x['source'][2] for x in pon)==[0,1]
k='stage643:model:ordin:de:latin-pivot:ordinarius'
r=c.execute("SELECT payload FROM model WHERE id=?",(k,)).fetchone()[0]
j=json.loads(r)
lower,upper=j['working_representative']['F']
known=c.execute('SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?',(j['working_representative']['lexeme'],)).fetchone()
assert known==(lower,upper)
candidate,=[x for x in j['prior_frontier']['outside_open'] if x['word']=='extraordinär']
german_pon=[i for (i,) in c.execute("SELECT id FROM model WHERE family='et11:family:pon' AND language='de' ORDER BY id")]
assert not any('prae' in x for x in german_pon)
res=[
 {'scope':v.indexkey(ords[0]),'model_scenario':k,'model_payload_sha256':v.sha(r.encode()),'incumbent_F':[lower,upper],
  'candidate_outside_upper_F':candidate['upper_F'],'strict_exclusion':candidate['upper_F']<lower,
  'result':'Do not prune; not an assignment and not proof the candidate outranks the incumbent.'},
 {'scopes':[v.indexkey(x) for x in pon],'german_model_ids':german_pon,
  'strict_exclusion':False,'result':'No verified prae model with incumbent; cannot make a same-model comparison.'}]
pathlib.Path(out).write_text(json.dumps(res,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n')
