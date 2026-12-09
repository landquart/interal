#!/usr/bin/env python3
"""Verify approved spelling caps, exact state scope and the competing model key."""
from argparse import ArgumentParser
import hashlib,json,sys
from pathlib import Path
p=ArgumentParser()
for n in ('code','source-lock','source-root','registry','output','context-bounds'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from automatic_frequency import canon, digest,load_lock,recalc,observation,scan,dbread
from replay_raw_ipm_sources import broad,norm
src={k:v for k,v in load_lock(a.source_lock,'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79').items() if v['language']=='en'}
if digest(a.registry)!='a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad':
    raise ValueError('input registry changed')
if digest(a.context_bounds)!='40ef0cb50163cd97abb3bf82f6ee6f465f6aebef96ec71daaccf8876cd712206':
    raise ValueError('input candidate cap proof changed')
with dbread(a.registry) as c:
    m='stage643:model:st:en:latin-pivot:status'
    ms='et11:membership:11137'
    model,=c.execute('select payload from model where id=?',(m,)).fetchone()
    member,=c.execute('select payload from membership where id=?',(ms,)).fetchone()
    d=json.loads(model);s=json.loads(member)
    if s['gloss']!='A condition; a set of circumstances applying at any given time.' or s['documented_model']!=m or s['authority']!='exact_confirmed_archive_scope':
        raise ValueError('exact selected meaning or model changed')
    if sum(ms in row['scopes'] for row in d['candidates'] if row['lexeme']==s['lexeme'])!=1 or d['global_representative_certified']:
        raise ValueError('model proof changed')
rows={}
for sid,v in sorted(src.items()):
    x,kind=scan(v,a.source_root/sid,{'state'},broad,None,None,False)
    if kind!='verified_scan':raise ValueError(sid)
    rows[sid]=observation(v,'state',sorted(x.get('state',[])),True,norm)
art=json.loads(a.context_bounds.read_text())['targets']['stade']
cand,=[x for x in art['exact_possible_reading_keys'] if x[2][1:3]==[126071,0]]
out=dict(state_scoped_input_sources=rows,state_scope=ms,state_scope_gloss=s['gloss'],state_lexeme=s['lexeme'],state_sense=s['sense'],
  membership_sha256=hashlib.sha256(member.encode()).hexdigest(),model=m,model_sha256=hashlib.sha256(model.encode()).hexdigest(),
  captured_model_competitors=[{k:x[k] for k in ('lexeme','word','F','scopes')} for x in d['candidates']],
  candidate_cap_documentary_hypothesis_only=art['F_conditional_lexeme_only'][1],candidate_exact_key=cand,
  active_approved_model=False,canonical_changes=False,counted_resolution=False)
a.output.write_text(canon(out)+'\n',encoding='utf-8')
