"""Stage 6.4.3 scoring envelope: paired, exact-sense, fail-closed, and offline.

This module never contacts a provider. It seals a single common prompt and
validates a future externally executed transcript. This cannot certify
competitor coverage or assert that externally supplied metadata are true.
"""
import argparse, hashlib, json
from pathlib import Path

METHOD='2026-10-21-directness-evidence-v1'
LANGUAGES={'en','de','fr','es','it','ru'}
QWEN='qwen3-235b-a22b-fp8'
SWOW_STATES={'attested','observed_zero','pair_not_observed','source_unavailable'}
COORDINATES=('Di','Pr','Sh')
INPUT_KEYS={'candidate_form','target_meaning','language','derivative','lexeme_id','sense_id','derivative_meaning','SWOW'}
PROMPT=(
    'Оцени, насколько из знакомого деривата в указанном языке можно восстановить ровно указанное целевое значение. '
    'Di — прямота: 0 невозможно; 25 только после специальных или исторических пояснений; '
    '50 можно предположить, но есть сопоставимые альтернативы; 75 один ясный смысловой переход; 100 значение выделяется однозначно. '
    'Pr — близость семантического поля: 0 разные; 50 частично пересекаются; 100 одно. '
    'Sh — сдвиг области: 0 нет; 50 соседняя или смешанная; 100 далёкая конкурирующая. '
    'Промежуточные целые баллы объясни. Этимология и тематическая близость сами по себе не доказывают высокую прямоту. '
    'Наблюдения SWOW отделяй от вывода; отсутствие пары или данных не равно нулевому Di. '
    'Прямое направление — дериват к целевому значению, обратное не подменяет прямое. '
    'SWOW не даёт численных прибавок. Верни только JSON с ключами Di, Pr, Sh и reason.'
)

def canon(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()
def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def seal(x):
    if set(x)!=INPUT_KEYS or x['language'] not in LANGUAGES or not all(nonempty(x[k]) for k in INPUT_KEYS-{'SWOW','language'}):
        raise ValueError('incomplete or nonexact linguistic identity')
    d=x['SWOW']
    if not isinstance(d,dict) or set(d)!={'derivative_to_target','target_to_derivative'}:
        raise ValueError('both SWOW directions require explicit states')
    for key,v in d.items():
        if not isinstance(v,dict) or set(v)!={'state','source_version','loci','R1','R123'} or v['state'] not in SWOW_STATES:
            raise ValueError('incomplete SWOW direction '+key)
        if not isinstance(v['loci'],list) or not all(nonempty(i) for i in v['loci']):
            raise ValueError('malformed SWOW locators')
        if v['state'] in {'attested','observed_zero'}:
            if not nonempty(v['source_version']) or not v['loci'] or any(type(v[k]) is not int or v[k]<0 for k in ('R1','R123')) or v['R1']>v['R123']:
                raise ValueError('invalid SWOW count')
            if (v['state']=='observed_zero')!=(v['R123']==0):
                raise ValueError('observed-zero SWOW state and count disagree')
        elif v['R1'] is not None or v['R123'] is not None:
            raise ValueError('absent/unavailable SWOW cannot supply counts')
    common={'method':METHOD,'instructions':PROMPT,'case':x}
    content=canon(common)
    return dict(common=common, common_sha256=digest(content), common_prompt=content, calls_performed=0)

def parse_response(raw):
    if not nonempty(raw):
        raise ValueError('missing raw response')
    def strict_dict(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate response key')
            out[k]=v
        return out
    x=json.loads(raw,object_pairs_hook=strict_dict)
    if not isinstance(x,dict) or set(x)!=set(COORDINATES)|{'reason'} or not nonempty(x['reason']):
        raise ValueError('malformed scoring response')
    if not all(type(x[k]) is int and 0<=x[k]<=100 for k in COORDINATES):
        raise ValueError('invalid coordinate, no clamping or rounding')
    return x

def verify(case,pair,*,expected_deepseek):
    sealed=seal(case)
    if not nonempty(expected_deepseek) or 'deepseek' not in expected_deepseek.casefold():
        raise ValueError('exact DeepSeek runtime model identifier required')
    if not isinstance(pair,dict) or set(pair)!={'primary','reviewer'}:
        return {'valid_pair':False,'A':[0,100],'nominal_A':None,'reason':'required role missing'}
    results={}
    try:
        for role,model in (('primary',QWEN),('reviewer',expected_deepseek.casefold())):
            t=pair[role]
            if not isinstance(t,dict) or set(t)!={'model','request_id','common_sha256','request_prompt','generation','raw_response'}:
                raise ValueError('invalid transcript '+role)
            if not nonempty(t['model']) or t['model'].casefold()!=model or not nonempty(t['request_id']) or not isinstance(t['generation'],dict) or not t['generation']:
                raise ValueError('model, request ID or generation parameters not pinned '+role)
            if t['common_sha256']!=sealed['common_sha256'] or t['request_prompt']!=sealed['common_prompt']:
                raise ValueError('reviewer and primary must see identical sealed prompts only')
            results[role]=parse_response(t['raw_response'])
        if pair['primary']['request_id']==pair['reviewer']['request_id']:
            raise ValueError('requests are not independently identified')
    except (ValueError,TypeError) as err:
        return {'valid_pair':False,'A':[0,100],'nominal_A':None,'reason':str(err)}
    a=results['primary']['Di']; b=results['reviewer']['Di']
    return {'valid_pair':True,'nominal_A':a,'A':sorted((a,b)),'model_results':results,
            'common_sha256':sealed['common_sha256'],'global_certified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',type=Path,required=True)
    p.add_argument('--pair',type=Path)
    p.add_argument('--expected-deepseek')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    x=json.loads(a.case.read_text())
    out=verify(x,json.loads(a.pair.read_text()),expected_deepseek=a.expected_deepseek) if a.pair else seal(x)
    with a.out.open('x') as f:f.write(canon(out)+'\n')
