"""Read-only replay of conditional exact-model and rank gates; no catalog writes."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

INPUT_MODEL = 'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad'
INPUT_FREQUENCY = 'c224b3acac9768568b956ba8a790904539c9d23286305c58766daaf47150bfbe'
MODEL = 'stage643:model:tex:de:prefix:together:con'
anchor_scope = 'et11:membership:12002'
word = 'kontextsensitiv'

def digest_file(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def ro(p):
    return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1', uri=True)

def main(model_db, freq_db, evidence):
    pins = [digest_file(p) for p in (model_db, freq_db)]
    if pins != [INPUT_MODEL, INPUT_FREQUENCY]:
        raise ValueError('input hashes do not match')
    ev = json.loads(Path(evidence).read_text())
    key = ev['scope_key']
    if key[0]!='et11:family:tex' or key[2][1:3]!=[110454,3] or ev['accepted_delta']!=0:
        raise ValueError('wrong frozen evidence scope')
    with ro(model_db) as c:
        family,lang,payload = c.execute('SELECT family, language, payload FROM model WHERE id=?',(MODEL,)).fetchone()
    if [family,lang] != [key[0],'de']:
        raise ValueError('wrong registry language or family')
    cand = json.loads(payload)['candidates']
    anchors = [x for x in cand if x['word']=='Kontext' and x['scopes']==[anchor_scope]]
    if len(anchors)!=1 or any(x['word']==word for x in cand):
        raise ValueError('anchor is not unique or candidate already admitted')
    with ro(freq_db) as c:
        sp = c.execute('SELECT payload FROM spelling WHERE language=? AND word=?',(lang,word)).fetchall()
        lex = c.execute('SELECT id FROM lexeme WHERE language=? AND word=?',(lang,word)).fetchall()
    if sp or lex:
        raise ValueError('reassess candidate interval using new observation')
    current = [{'word':x['word'],'scope':x['scopes'],'F':x['F']} for x in cand]
    best_lower = max(x['F'][0] for x in current)
    upper = 100
    return dict(schema='stage643-v181-d146-conditional-anchor/1',scope_key=key,
        model=MODEL,anchor=anchor_scope,input_sha256=pins,
        anchor_payload_sha256=hashlib.sha256(payload.encode()).hexdigest(),
        current_candidates=current,best_incumbent_lower=best_lower,
        pending_candidate_F=[0,upper],strictly_dominated=upper<best_lower,
        representative_potentially_affected=upper>=best_lower,
        candidate_cached_frequency_observation=False,missing_frequency_not_zero=True,
        binding_applied=False,membership_applied=False,ranking_changed=False,
        accepted_delta=0,open_v181=46)

if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),sort_keys=True,indent=2,ensure_ascii=False))
