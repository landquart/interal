#!/usr/bin/env python3
"""Apply a reviewed exact-ID batch without writing any frozen authority tables."""
import argparse, collections, gzip, hashlib, itertools, json, os, sqlite3, tempfile
from pathlib import Path
from restore_stage643_locked_projection import LOCK, canon, require, ro, sha

def rows(path):
    with gzip.open(path,'rt',encoding='utf-8') as f:
        return [json.loads(x) for x in f]

BRIDGE_REGISTRY=Path(__file__).with_name('closeout-replay-20261206')/'later-admitted-archive-bridges.json.gz'
BRIDGE_SHA='2f1cd6f28cbced7783cf0074878916d9d735ae47a19d2096f835e9d89a4dd1e3'
def payload_sha(x):
    return hashlib.sha256(canon(x).encode()).hexdigest()

def bridge_registry():
    require(sha(BRIDGE_REGISTRY)==BRIDGE_SHA,'admitted archive bridge registry lock')
    with gzip.open(BRIDGE_REGISTRY,'rt',encoding='utf-8') as f:
        d=json.load(f)
    require(d['schema']=='stage643-admitted-archive-bridge/1'
            and d['owner_snapshot_sha256']==LOCK['owner_base']
            and d['source_handoff_sha256']=='1d4dd4be6ec974066f2e53e61fb59d6c99e4a2caa5e4b61b87294958f25039a2'
            and len({r['scope'] for r in d['records']})==len(d['records'])==30,'invalid archive bridge registry')
    return {r['scope']:r for r in d['records']}

def later_bridge_identity(scope, proof, entry, current, old, bridge, owner_blocked):
    native_locus=proof.get('exact_frozen_article_locus')
    strict_native=(isinstance(native_locus,list) and len(native_locus)==5 and native_locus in current['source_loci']
        and native_locus[0]==current['language']
        and native_locus[1]==proof.get('source_edition_sha256')
        and native_locus[2]==proof.get('original_line')
        and native_locus[3] in (proof.get('raw_sha256'),proof.get('trimmed_raw_sha256'))
        and str(native_locus[4]) in proof.get('sense_slots',{}))
    old_case=(old['status']=='excluded_from_working_register' and old['family_id'] is None and old['locator']['file']=='removed_ipm_updated.tsv'
              or old['status']=='working_included' and old['family_id']==current['family']
                 and old['locator']['file']=='registry_ipm_updated.tsv' and strict_native)
    require(not owner_blocked and entry['authority']=='fixed_642_intake'
            and scope==bridge['scope']==current['id']==old['id']
            and current['production'] is False
            and old_case and old['effective_state']=='role_unresolved'
            and old['status']==bridge['archive_status'] and old['family_id']==bridge['archive_family']
            and current['source_loci']==bridge['current_source_loci']
            and old['gloss']==bridge['archive_gloss']==proof.get('archive_gloss')
            and old['locator']==bridge['archive_locus']==proof.get('archive_locus',proof.get('exact_authorized_scope_locus'))
            and payload_sha(old)==bridge['archive_identity_sha256']
            and payload_sha(current)==bridge['current_intake_identity_sha256']
            and payload_sha(dict(current,gloss=old['gloss']))==bridge['current_intake_row_sha256']
            and proof.get('intake_decision_id',proof.get('phase642_decision_id'))==bridge['current_decision_id']==current['decision_id']
            and proof.get('intake_evidence_ids',proof.get('phase642_evidence_ids'))==bridge['current_evidence_ids']==current['evidence_ids']
            and (old['lexeme_id'],old['sense_id'],old['language'],old['word'])==(current['lexeme_id'],current['sense_id'],current['language'],current['word']),
            'invalid later experimental admission bridge '+scope)
    return (current['lexeme_id'],current['sense_id'],current['family'],current['language'],current['word'])

def run(index, receipt, owner, queue, batch, out):
    state=json.loads(receipt.read_text())
    require(state['sha256']==sha(index) and sha(owner)==LOCK['owner_base'],'input SQLite lock')
    require(out!=index and not out.exists(),'refusing to overwrite an existing checkpoint')
    source=ro(index); base=ro(owner)
    special={i for i, in source.execute('select id from residual')}
    for i,p in source.execute("select scope,payload from owner_model_resolution where status='reviewed_source_disagreement'"):
        special.add(i);special.add(json.loads(p)['archive_membership_id'])
    q={x['id']:x for x in rows(queue)}
    existing={i for i, in source.execute('select membership_id from binding')}
    profiles={i:(language,word,lo,hi,json.loads(p)['typed_frequency'])
              for i,language,word,lo,hi,p in source.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme')}
    new={}; packet_by_scope={}; duplicates=[]
    bridge=None
    for digest, path in batch:
        path=Path(path);require(digest==sha(path),'untrusted batch '+str(path))
        for r in rows(path):
            i=r['scope']; entry=q.get(i)
            require(entry and i not in special and i not in existing and not entry['protected'] and entry['authority'] in ('previous_admitted_archive_scope','fixed_642_intake'),'not an open ordinary scope '+i)
            require(r['id']==i and all(r[k]==entry[k] for k in ('lexeme','family','language','word')),'scope identity drift '+i)
            require(r['first_component_proven'] and r['development_only'] and not any(r[k] for k in ('protected','membership_changed','frequency_transferred')) and r['documented_model'] and r['documented_first_component'],'invalid proof '+i)
            if i.startswith('s642:'):
                x=source.execute('select payload from intake_identity where id=?',(i,)).fetchone()
                require(x is not None,'missing frozen intake scope '+i)
                x=json.loads(x[0])
                exact=(x['lexeme_id'],x['sense_id'],x['family'],x['language'],x['word'])
            else:
                x=base.execute('select lexeme_id,sense_id,family,language,word,status,payload from archival_diagnostic where id=?',(i,)).fetchone()
                require(x is not None,'missing archive scope '+i)
                if x[-2]=='derivative_working_only':
                    exact=x[:-2]
                else:
                    d=source.execute('select payload from intake_identity where id=?',(i,)).fetchone()
                    if bridge is None:bridge=bridge_registry()
                    require(d is not None and i in bridge and r.get('exact_identity_payload_sha256')==bridge[i]['current_intake_identity_sha256'],
                            'archive scope is not a verified derivative or later admitted exact bridge '+i)
                    blocked=any(base.execute(sql,args).fetchone() for sql,args in (
                        ("select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status='excluded' and e.language=? and e.word=?",(r['language'],r['word'])),
                        ('select 1 from batch_owner_review where scope_id=?',(i,)),
                        ('select 1 from catalog_owner_decision_history where id=?',(i,))))
                    exact=later_bridge_identity(i,r.get('proof',{}),entry,json.loads(d[0]),json.loads(x[-1]),bridge[i],blocked)
            require(exact==tuple(r[k] for k in ('lexeme','sense','family','language','word')),'lexical or sense identity drift '+i)
            require(profiles[r['lexeme']][:2]==(r['language'],r['word']),'frequency identity drift '+i)
            if i in new:
                require(all(r[k]==new[i][k] for k in ('documented_model','documented_first_component','sense')),'conflicting verified packets '+i)
                duplicates.append([i,digest]);continue
            new[i]=r;packet_by_scope[i]=digest
    require(new,'no newly verified bindings')
    todo={i for i,r in new.items() if r['authority']=='exact_same_family_serial_graph'}
    verified=(set(new)-todo)|existing
    while todo:
        applied=[]
        for i in sorted(todo):
            r=new[i]; p=r['parent_membership_id']
            if p not in verified:continue
            if p in new:
                x=tuple(new[p][k] for k in ('lexeme','sense','family','language','documented_model','documented_first_component'))
            else:
                x=source.execute("select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,json_extract(m.payload,'$.documented_first_component') from membership m join binding b on m.id=b.membership_id where m.id=?",(p,)).fetchone()
            expected=tuple(r[k] for k in ('parent_lexeme_id','parent_sense_id','family','language','documented_model','documented_first_component'))
            require(x==expected and p not in special,'invalid source parent '+i)
            applied.append(i)
        require(applied,'no reachable historical parent')
        todo.difference_update(applied);verified.update(applied)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder=Path(tmp)/'result';folder.mkdir()
        target=folder/'index.sqlite'
        dst=sqlite3.connect(target);source.backup(dst);dst.execute('pragma foreign_keys=on')
        old_model_count=source.execute('select count(*) from model').fetchone()[0]
        for i,r in sorted(new.items()):
            mid=r['documented_model']; f=r['family']; l=r['language']; lex=r['lexeme']; word=r['word']
            dst.execute('insert or ignore into model values(?,?,?,?)',(mid,f,l,canon(dict(id=mid,family=f,language=l,prior_frontier=None,global_representative_certified=False))))
            require(dst.execute('select family,language from model where id=?',(mid,)).fetchone()==(f,l),'model identity drift '+mid)
            dst.execute('insert or ignore into lexical_identity values(?,?,?)',(lex,l,word))
            require(dst.execute('select language,word from lexical_identity where id=?',(lex,)).fetchone()==(l,word),'lexeme collision '+i)
            dst.execute('insert into membership values(?,?,?,?,?,?)',(i,lex,r['sense'],f,l,canon(r)))
            dst.execute('insert into binding values(?,?,?,?,?)',(i,mid,*profiles[lex][2:]))
            dst.execute("insert into ipm_scope values('binding',?,?)",(i,lex))
            dst.execute('insert into restored_binding_provenance values(?,?,?,?)',(i,'verified_increment',packet_by_scope[i],'full_delta_row'))
            dst.execute('insert into evidence_event(payload) values(?)',(canon(dict(type='verified_stage643_increment',packet_sha256=packet_by_scope[i],record=r)),))
        dst.commit()
        require(dst.execute('pragma integrity_check').fetchall()==[('ok',)] and not dst.execute('pragma foreign_key_check').fetchall(),'result integrity')
        for table in ('residual','owner_model_resolution','intake_identity','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source'):
            cols=len(dst.execute('pragma table_info('+table+')').fetchall())
            sql='select * from '+table+' order by '+','.join(map(str,range(1,cols+1)))
            require(all(x==y for x,y in itertools.zip_longest(source.execute(sql),dst.execute(sql),fillvalue=object())),'frozen table changed '+table)
        models=dst.execute('select count(*) from model').fetchone()[0]
        bindings=dst.execute('select count(*) from binding').fetchone()[0]
        require(bindings==len(existing)+len(new),'binding count drift')
        dst.close()
        result={'kind':'locked_scope_to_model_projection','input_sha256':state['sha256'],'sha256':sha(target),'models':models,
                'new_models':models-old_model_count,'new_bindings':len(new),'bindings':bindings,
                'applied_packets':sorted(set(packet_by_scope.values())), 'duplicate_agreeing_packet_rows':duplicates,
                'new_scope_ids':sorted(new),'language_counts':dict(collections.Counter(r['language'] for r in new.values())),
                'global_certified':0,'rank_cache_current':False,'original_byte_reproduction':False}
        (folder/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        os.rename(folder,out)
    print(canon(result))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('index','receipt','owner','queue','out'):a.add_argument('--'+key,type=Path,required=True)
    a.add_argument('--batch',nargs=2,action='append',required=True,metavar=('SHA256','PATH'))
    run(**vars(a.parse_args()))
