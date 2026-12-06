"""Atomically apply exactly reconciled original-BNC sole-literal lexical points."""
from argparse import ArgumentParser
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
import gzip,json,sqlite3,tempfile,os
from automatic_frequency import canon,digest,dbread,intersect,recalc
SRC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
AP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
RAW='5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e'
MOD={'credibility':(3139,6433,984,[]),'finality':(4213,23072,136,[['SUBST','NN2','finalities',1]])}
NATIVE={'credibility':(24508,'3258aab637a2e34c8aa5406f7abecc7a0fcfc03faaf676f8506f9bd5f66c3806'),'finality':(128463,'ca03ae113b26498d59741553878f518c69ac62301b51734a1bf2a5f6576cf048')}
def run(a):
 assert digest(a.delta)==a.delta_sha and not a.out.exists()
 with gzip.open(a.delta,'rt') as f:x=json.load(f)
 assert x['schema']=='stage643-bnc-exact-sole-literal-lexical-points/1' and len(x['proofs'])==2 and {q['word'] for q in x['proofs']}==set(MOD)
 assert x['pins']['approved']==AP and x['pins']['raw']==RAW
 assert x['pins']['bnc-complete-tagged-lexical-diagnostics']=='af6669de73d78b65af8ef6dbbc243ff406893a8d2ca3a6fb510aac182c3a402e'
 assert x['pins']['bnc-original-spacy-contributor-replay']=='0371927ec9cff88c64d8e6703b672377e8d44dd6788962bd163df85d24b3d25c'
 original=dbread(a.index); a.out.parent.mkdir(parents=True,exist_ok=True)
 src={j:json.loads(z)['lock'] for j,z in original.execute("select id,payload from ipm_source where language='en'")}; assert src[SRC]['sha256']==AP
 changes=[]
 with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.bnc-exact-sole-literal-') as td:
  s=Path(td)/'index.sqlite';c=sqlite3.connect(s);original.backup(c);c.execute('pragma foreign_keys=on')
  with c:
   for q in x['proofs']:
    w=q['word']; ix,line,n,exc=MOD[w]; i=f'et11:lexeme:{ix}'; ms=f'et11:membership:{ix}'; se=f'et11:sense:{ix}'
    assert q['lexeme']==i and q['fixed_binding'][:2]==[ms,se] and q['language']=='en' and q['scope']=='verified_lexeme_not_sense' and not q['sense_IPM_certified']
    assert (q['source'],q['source_sha256'],q['source_raw_sha256'],q['denominator'])==(SRC,AP,RAW,95796123)
    assert q['published_xml_sha256']=='5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'
    h=q['native']; assert (h['line'],h['raw_sha256'])==NATIVE[w] and h['word']==w and h['pos']=='noun' and h['etymology_number'] is None
    assert q['raw_contributors']==[[line,w,n]] and q['excluded_outside_approved_projection']==exc
    pos=q['selected_full_literal_counts']; assert sum(z[3] for z in pos)==n and all(z[:2]==['SUBST','NN1'] and z[2].casefold()==w for z in pos)
    d=(D(n)*1000000/D(95796123)).quantize(D('.000001'),rounding=ROUND_HALF_UP); ipm=float(d);assert q['source_IPM']==[ipm,ipm]
    assert c.execute("select id from ipm_lexeme where language='en' and lower(word)=lower(?)",(w,)).fetchall()==[(i,)]
    v,=c.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=?',(i,)).fetchall(); assert list(v[:4])==q['fixed_binding']
    vm=json.loads(v[4]);assert vm['authority']=='exact_confirmed_archive_scope' and vm['gloss']==q['archive_gloss']
    assert not c.execute('select 1 from residual where id=? union select 1 from owner_model_resolution where scope=?',(ms,ms)).fetchone()
    assert c.execute('select observed_ipm from ipm_spelling where source_id=? and language=? and word=?',(SRC,'en',w)).fetchone()==(ipm,)
    body=json.loads(c.execute('select payload from ipm_lexeme where id=?',(i,)).fetchone()[0]); assert not body['conflicts'] and body['IPM'][SRC]==q['source_bound_previous'] and body['F']==q['current_F']
    old_typed=body['typed_frequency'];old_f=body['F']; z=intersect(body['IPM'][SRC],[ipm,ipm]);assert z==[ipm,ipm] and z[0]>body['IPM'][SRC][0]
    meta,pt=c.execute('select evidence,lexical_point_ipm from ipm_lexeme_source where source_id=? and lexeme_id=?',(SRC,i)).fetchone(); meta=json.loads(meta); assert pt is None and not meta['sense_IPM_certified']
    assert not any(t.get('evidence_id')=='bnc-sole-literal-source-pos:'+i for t in body['source_evidence'])
    ev=q|dict(evidence_id='bnc-sole-literal-source-pos:'+i,proof_packet_sha256=a.delta_sha)
    body['source_evidence'].append(ev);meta['proofs'].append(ev);body['IPM'][SRC]=z
    body['source_F'],body['categories']=recalc(src,body['IPM']);body['F']=body['source_F']
    for _,lim in body['legacy_F_constraints']:body['F']=intersect(body['F'],lim)
    assert body['F']==q['after_F'] and old_f[0]<body['F'][0]<=body['F'][1]<=old_f[1]+1e-10
    body['typed_frequency']=True
    c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state='verified_point',evidence=? where lexeme_id=? and source_id=?",(*z,ipm,canon(meta),i,SRC))
    c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*body['F'],canon(body),i))
    c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id=?',(*body['F'],ms))
    changes.append(dict(word=w,lexeme=i,source_IPM=z,before_F=old_f,after_F=body['F'],new_typed_profile=not old_typed))
  assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
  for table in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source'):
   q='select * from '+table+' order by 1,2';assert c.execute(q).fetchall()==original.execute(q).fetchall()
  q='select membership_id,model_id from binding order by 1,2'; assert c.execute(q).fetchall()==original.execute(q).fetchall()
  c.close();original.close();os.replace(s,a.out)
 result=dict(schema='stage643-bnc-exact-sole-literal-applied/1',input_index_sha256=digest(a.index),delta_sha256=a.delta_sha,output_sha256=digest(a.out),membership_changes=0,model_binding_changes=0,protected_changes=0,counts=dict(new_lexical_source_points=len(changes),new_typed_profiles=sum(q['new_typed_profile'] for q in changes)),lexeme_changes=changes)
 a.out.with_suffix('.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps(result['counts'],sort_keys=True))
if __name__=='__main__':
 p=ArgumentParser()
 for k in ('index','delta','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--delta-sha',required=True)
 run(p.parse_args())
