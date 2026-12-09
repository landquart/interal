#!/usr/bin/env python3
"""Verify the exact-case Datei lemma ceiling using the pinned full DLEX lemma member."""
import argparse, hashlib, json, sys, unicodedata
from collections import defaultdict
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('lemma','source-lock','source-root','code','spelling','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from automatic_frequency import canon, digest, load_lock, recalc
lemma_pin='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'
spelling_pin='08d7842ea8417d855fdefee04abc0e39d7cb9b994ca2cc0a0ab16f851196ab3a'
lock_pin='d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
if digest(a.lemma)!=lemma_pin or digest(a.spelling)!=spelling_pin:
    raise ValueError('locked source drift')
answers=[]
other=defaultdict(list)
lookups={'präposition','präpositionen','absolutzahlung','absolutzählung','mirakelfrucht','mirakelfrüchte','kontextsensitiv','extraordinär'}
for ln,raw in enumerate(a.lemma.open('rb'),1):
    word=raw.split(b'\t',1)[0].decode('utf-8')
    key=unicodedata.normalize('NFC',word).casefold()
    if key in lookups:
        cols=raw.decode('utf-8').split('\t')
        other[key].append([ln,word,int(cols[2]),cols[3],hashlib.sha256(raw).hexdigest()])
    if key in {'datei','dateien'}:
        answers.append((ln,raw))
if len(answers)!=1:
    raise ValueError('multiple or absent exact original contributors')
ln,raw=answers[0]
if ln!=7032:raise ValueError('original row changed')
word,_,absolute,ipm,*_=raw.decode().split('\t')
if word!='Datei' or int(absolute)!=1017:raise ValueError('wrong original case or count')
profile=json.loads(a.spelling.read_text())['profiles']['de']['Datei']
sid='de/dlexdb.lemma.cleaned_ipm6.json'
prior=profile['sources'][sid]
if prior['exact_rows'] or len(prior['variant_rows'])!=1 or prior['variant_rows'][0]!=['5778','datei',float(Decimal(ipm).quantize(Decimal('.000001')))]: 
    raise ValueError('published normalization does not reproduce row')
hi=float(Decimal(ipm).quantize(Decimal('.000001'),rounding=ROUND_CEILING))
s={k:v for k,v in load_lock(a.source_lock,lock_pin).items() if v['language']=='de'}
table=a.source_root/sid
if digest(table)!=s[sid]['sha256']:raise ValueError('approved DLEX hash mismatch')
norm_rows=defaultdict(list)
for rank,row in json.loads(table.read_text(),parse_float=Decimal).items():
    for form,value in row.items():
        key=unicodedata.normalize('NFC',form).casefold()
        if key in lookups:norm_rows[key].append((rank,form,str(value)))
parity={}
for k in sorted(lookups):
    ps=other[k]
    qs=norm_rows[k]
    if len(ps)==len(qs)==1 and Decimal(ps[0][3]).quantize(Decimal('.000001'))==Decimal(qs[0][2]):
        parity[k]=dict(approved_row=qs[0],exact_original=ps[0],
            source_only_spelling_upper=float(Decimal(ps[0][3]).quantize(Decimal('.000001'),rounding=ROUND_CEILING)))
if parity.get('präposition',{}).get('approved_row')!=('32148','präposition','0.596781'):
    raise ValueError('failed approved normalization for Präposition')
obs={k:v['IPM'] for k,v in profile['sources'].items()}
obs[sid]=[0,hi]
F,_=recalc(s,obs)
if F!=[0,100]:raise ValueError('unexpected global F')
out=dict(source='https://zenodo.org/records/15264903#dlex/data/lem.tsv',source_id=sid,
    lemma_member_sha256=lemma_pin,lemma_member_crc32='e7b13cf0',original_line=ln,
    original_row_sha256=hashlib.sha256(raw).hexdigest(),form=word,
    original_absolute=int(absolute),original_lemma_IPM=ipm,approved_normalized_row=prior['variant_rows'][0],
    exact_possible_reading_keys=profile['scoped_keys'],DLEX_spelling_IPM_interval=[0,hi],
    F_after_source_bound=F,verified_original_case=True,
    other_original_rows_literal_screen_only={k:other[k] for k in sorted(lookups)},
    other_verified_singleton_spelling_aggregate_parity=parity,
    sense_frequency=None,project_lexeme_id=None,model_reference=None,canonical_changes=False,counted_resolution=False)
a.output.write_text(canon(out)+'\n',encoding='utf-8')
print(hi,F)
