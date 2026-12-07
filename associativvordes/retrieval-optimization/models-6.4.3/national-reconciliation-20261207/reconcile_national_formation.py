#!/usr/bin/env python3
"""Reconcile indexed EN/DE/RU morphology without promoting held hypotheses."""
import argparse, collections, hashlib, json, os, shutil, sqlite3, tempfile
from pathlib import Path

LANG = ('en', 'de', 'ru')
BASE = {
    'less':'ace96e83dfd75e64e067e37a2aa75aaa8d7223a8b67520e64bcc36a1f97869a4',
    'cond':'d49ca7d64584c4efc9bc74c11d5d0bd7f4d3ac06024a8631bf17b8f4b20c0d88',
}
# The existing direct reviews expressly establish these equivalences; a singleton
# preferred model alone is not proof. Verify the complete exact source record.
MERGED = {10137,12987,13095,13105,13160,5682,828}
EXACT = {12425}
PHRASES = {
    10137:'same adjectival -in formation',12987:'same occupational stem',
    13095:'same',13105:'same',13160:'same',5682:'same adjectival suffix',
    828:'same lexical noun pivot',12425:'Exact adjective historical model',
}
PHRASES.update(dict.fromkeys((13095,13105,13160),'chemical naming suffix as the first'))
FIRST = 'earliest_model_documentation_needed'
ROLE = 'national_morphology_status'

def canon(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def require(condition, msg):
    if not condition: raise ValueError(msg)

def digest(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def one(c,t,k):
    rs=c.execute('select * from '+t+' where scope=?',(k,)).fetchall()
    require(len(rs)<=1,'nonunique source row '+t+' '+k)
    return rs[0] if rs else None

def analyze(c):
    decisions, counts, aliases = {}, collections.Counter(), collections.defaultdict(list)
    for m in c.execute("""select m.id,m.lexeme_id,m.sense_id,m.family,m.language,
            m.payload,b.model_id,b.F_lower,b.F_upper,b.typed_frequency,
            n.family,n.language
        from membership m left join binding b on m.id=b.membership_id
        left join model n on n.id=b.model_id where m.language in ('en','de','ru')"""):
        canon_scope,lex,sense,family,lang,payload,model,lo,hi,typed,mfam,mlang=m
        counts[lang,'active_memberships']+=1
        require(model is not None, 'active membership without binding '+canon_scope)
        require((family,lang)==(mfam,mlang), 'model assigned across scope '+canon_scope)
        counts[lang,'active_with_binding']+=1
        aliases[canon_scope].append(m)
        a=json.loads(payload).get('archive_membership_id')
        if a and a!=canon_scope: aliases[a].append(m)
    for lang,n in c.execute("""select m.language,count(distinct b.model_id) from membership m
                join binding b on m.id=b.membership_id group by m.language"""):
        if lang in LANG: counts[lang,'models_with_active_bindings']=n
    for scope,p,protected in c.execute('select id,payload,protected from residual order by id'):
        old=json.loads(p); lang=old['language']
        if lang not in LANG: continue
        direct=one(c,'direct_model_review',scope); pref=one(c,'direct_preferred_model',scope)
        replay=one(c,'stage643_replay_review',scope); work=one(c,'stage643_working_formation',scope)
        suspended=one(c,'suspended_experimental_binding',scope)
        raw=json.loads(direct[-1]) if direct else {}
        require(not raw or (raw['word']==old['word'] and raw['scope']==scope and raw['language']==lang),
                'direct review identity mismatch '+scope)
        require(len(aliases[scope])<=1,'ambiguous archive alias '+scope)
        row=aliases[scope][0] if aliases[scope] else None
        owner=one(c,'owner_model_resolution',row[0] if row else scope)
        locked=bool(protected or raw.get('protected') or owner)
        item=dict(scope=scope,word=old['word'],language=lang,locked=locked,
                  archived_residual=old['disposition'],evidence={},changed_membership=False,
                  changed_frequency=False)
        if direct:
            item['evidence']['direct_model_review']={'status':direct[1],'record':raw}
        if pref: item['evidence']['direct_preferred_model']=json.loads(pref[-1])
        if replay: item['evidence']['stage643_replay_review']=json.loads(replay[-1])
        if work: item['evidence']['stage643_working_formation']=json.loads(work[-1])
        if suspended: item['evidence']['suspended_experimental_binding']=json.loads(suspended[-1])
        if owner: item['evidence']['owner_model_resolution']=json.loads(owner[-1])
        review=direct[1] if direct else ''
        n=scope.removeprefix('et11:membership:')
        n=int(n) if n.isdecimal() else None
        if row:
            mid,lex,sense,family,mlang,_,model,lo,hi,typed,*_=row
            require(owner and owner[1]=='documented' and owner[2]==mid, 'archive alias lacks documented exact owner authority '+scope)
            proof=json.loads(owner[-1])
            require((proof.get('archive_membership_id'),proof.get('lexeme'),proof.get('sense'),proof.get('family'),proof.get('language'),proof.get('documented_model'))==(scope,lex,sense,family,mlang,model),
                    'owner scope or model differs '+scope)
            require(proof.get('first_component_proven') is True,'owner review not exact '+scope)
            item.update(status='integrated_exact_owner_alias',canonical_membership=mid,lexeme=lex,sense=sense,model=model,F=[lo,hi],typed_frequency=bool(typed))
        elif review=='protected_prior_decision_retained':
            item.update(status='prior_exclusion_preserved')
        elif review=='documented_no_active_model_identity_mismatch':
            item.update(status='archive_identity_mismatch_no_active_model')
        elif n in MERGED|EXACT:
            require(locked and review=='protected_model_documented' and len(raw['model_choices'])==1
                    and raw['preferred_model']==raw['model_choices'][0] and not raw.get('retained_model_choices')
                    and PHRASES[n] in raw['reason'] and raw['source_evidence'],'no evidence equivalence '+scope)
            item.update(status='documented_same_formation_on_hold' if n in MERGED else 'documented_exact_formation_on_hold',
                        model=raw['preferred_model'])
        elif raw.get('retained_model_choices') or review=='documented_historical_alternatives':
            item.update(status='historical_alternatives_not_resolved',
                        models=raw.get('retained_model_choices',raw.get('model_choices',[])),
                        preferred=raw.get('preferred_model'))
        elif review=='protected_model_documented' and locked:
            # The protected synthetic questionnaire strings have only a
            # conditional documented path; it is not evidence of admission.
            item.update(status='protected_conditional_formation_only',
                        preferred=raw.get('preferred_model'))
        else:
            raise ValueError('unclassified residual '+scope)
        decisions[scope]=item; counts[lang,item['status']]+=1
    groups={}
    for gid,p in c.execute("select id,payload from archive_group where json_extract(payload,'$.language') in ('en','de','ru') order by id"):
        old=json.loads(p)
        if old.get('first_actual_blocker')!=FIRST: continue
        statuses={}
        for scope in old.get('scopes_awaiting_current_formative_proof',[]):
            rec=decisions[scope]
            require(rec['language']==old['language'],'archive language mismatch '+scope)
            if rec['status']=='integrated_exact_owner_alias':
                x=rec['evidence']['owner_model_resolution']
                require(x['family']==old['family'],'archive family mismatch '+scope)
            if rec['status']!='integrated_exact_owner_alias':
                ev=rec['evidence'].get('direct_model_review',{}).get('record',{})
                if ev.get('family'): require(ev['family']==old['family'],'archived review family mismatch '+scope)
            statuses[scope]=rec['status']
        require(bool(statuses),'archive without scope '+gid)
        vals=set(statuses.values())
        if vals=={'integrated_exact_owner_alias'}:
            disposition='all_original_morphology_scopes_already_bound'
        elif 'historical_alternatives_not_resolved' in vals:
            disposition='documented_historical_alternatives_remain_for_held_scope'
        else:
            require('integrated_exact_owner_alias' not in vals,'mixed archive needs review '+gid)
            disposition='no_active_morphology_work_for_held_or_mismatched_scope'
        groups[gid]=dict(archive=gid,family=old['family'],language=old['language'],original_blocker=FIRST,statuses=statuses,disposition=disposition,
                         proves_competitor_completeness=False,proves_frequency_completion=False)
    require(len(decisions)==36 and len(groups)==23,'baseline scope cardinality changed')
    return dict(residual=decisions,archives=groups,summary={lang:{k:v for (l,k),v in sorted(counts.items()) if l==lang} for lang in LANG},
                no_normative_change=True,no_membership_change=True,no_frequency_change=True)

def write_db(base,out,result):
    require(not out.exists(),'refusing to overwrite '+str(out))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'
        shutil.copyfile(base,dst)
        with sqlite3.connect(dst) as c:
            c.execute('pragma foreign_keys=on')
            c.execute('begin immediate')
            for table, rows in (('stage643_national_residual_reconciliation',result['residual']),
                                ('stage643_national_archive_reconciliation',result['archives'])):
                c.execute(f'create table {table}(id text primary key,payload text not null) without rowid')
                c.executemany(f'insert into {table} values(?,?)',[(k,canon(v)) for k,v in sorted(rows.items())])
            c.commit()
            require(c.execute('pragma integrity_check').fetchall()==[('ok',)],'output integrity check')
            require(not c.execute('pragma foreign_key_check').fetchall(),'output foreign key check')
        os.replace(dst,out)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('lane',choices=BASE);p.add_argument('base',type=Path)
    p.add_argument('receipt',type=Path);p.add_argument('--apply',type=Path)
    a=p.parse_args()
    require(digest(a.base)==BASE[a.lane],'input SHA mismatch')
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro',uri=True) as c:
        result=analyze(c)
    result.update(input_sha256=BASE[a.lane],lane=a.lane)
    if a.apply:
        write_db(a.base,a.apply,result)
        result['output_sha256']=digest(a.apply)
    a.receipt.write_text(canon(result)+'\n')

if __name__=='__main__': main()
