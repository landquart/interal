#!/usr/bin/env python3
"""Prove archive-to-owner protected-scope identity matches without modifying either DB."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

def dbread(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('index','base','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    p=parser.parse_args()
    base_sha=digest(p.base)
    if base_sha!='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1':
        raise ValueError('owner base hash mismatch')
    c,b=dbread(p.index),dbread(p.base)
    matched,others,conditional=[],[],[]
    for old,payload,protected in c.execute('select id,payload,protected from residual order by id'):
        r=json.loads(payload)
        if not protected:
            conditional.append({'archive_scope':old, 'record':r})
            continue
        if r['disposition']!='protected_hold_unchanged':
            raise ValueError('protected disposition drift')
        base_identity=b.execute('select family,language,word,lexeme_id,sense_id,status from archival_diagnostic where id=?',(old,)).fetchone()
        matches=c.execute("select scope,status,canonical_binding,payload from owner_model_resolution where json_extract(payload,'$.archive_membership_id')=?",(old,)).fetchall()
        if len(matches)>1:raise ValueError('archive has multiple owner mappings')
        if not matches:
            others.append({'archive_scope':old, 'record':r,'archive_identity':base_identity,'reason':'no exact reviewed owner-to-archive mapping'})
            continue
        new,status,canon,pay=matches[0]
        x=json.loads(pay)
        owner_row=b.execute('select family_id,language,word,lexeme_id,sense_id,payload from owner_confirmed_membership where id=?',(new,)).fetchone()
        identity=tuple(x[k] for k in ('family','language','word','lexeme','sense'))
        binding=c.execute('''select m.family,m.language,l.word,m.lexeme_id,m.sense_id,j.model_id
            from membership m join lexical_identity l on l.id=m.lexeme_id
            join binding j on j.membership_id=m.id
            where m.id=?''',(canon,)).fetchone()
        if not base_identity or base_identity[:5]!=identity or (r['language'],r['word'])!=identity[1:3] or not owner_row or owner_row[:5]!=identity or json.loads(owner_row[5])!=x['original_owner_membership']:
            raise ValueError(f'not an exact same family-language-lexeme-sense archive alias: {old}')
        if status!='documented' or new!=canon or binding!=(*identity,x['documented_model']) or x['membership_changed'] or x['frequency_transferred'] or x['global_certified'] or not x['first_component_proven']:
            raise ValueError(f'owner binding invalid: {old}')
        all_bindings=c.execute('''select m.id from membership m join binding j on j.membership_id=m.id
           where m.family=? and m.language=? and m.lexeme_id=? and m.sense_id=?''',(identity[0],identity[1],identity[3],identity[4])).fetchall()
        if all_bindings!=[(canon,)]:
            raise ValueError(f'expected one canonical binding only: {old}')
        matched.append({'archive_scope':old,'canonical_owner_scope':new,'canonical_binding':canon,
            'family':identity[0],'language':identity[1],'word':identity[2],'lexeme':identity[3],'sense':identity[4],
            'model':x['documented_model'],'archive_state':base_identity[5],
            'reason':'Exact archive ID plus identical family, language, word, lexeme and sense in the locked prior archive, frozen owner evidence and current unique binding. Preserve archive row; do not rank it as a separate competitor.',
            'archive_record_unchanged':True,'global_certified':False})
    summary={'matched_protected_aliases':len(matched),'other_protected':len(others),'protected_sql_rows':len(matched)+len(others),
        'other_special_residuals':dict(Counter(x['record']['disposition'] for x in conditional))}
    assert summary=={'matched_protected_aliases':15,'other_protected':6,'protected_sql_rows':21,
        'other_special_residuals':{'conditional_historical_alternatives':14,'membership_recheck_required':1}},summary
    report={'schema':'stage643-protected-exact-aliases/1','projection_sha256':digest(p.index),'owner_base_sha256':base_sha,
            'counts':summary,'matched_protected_aliases':matched,'other_protected_records':others,
            'other_special_residuals':conditional,'frozen_records_mutated':False}
    with p.out.open('x') as out:
        json.dump(report,out,sort_keys=True,indent=2,ensure_ascii=False)
        out.write('\n')
if __name__=='__main__':main()
