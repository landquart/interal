#!/usr/bin/env python3
"""Apply a reviewed exact-ID batch without writing any frozen authority tables."""
import argparse, collections, gzip, hashlib, itertools, json, os, sqlite3, tempfile
from pathlib import Path
from restore_stage643_locked_projection import LOCK, canon, require, ro, sha

def rows(path):
    with gzip.open(path,'rt',encoding='utf-8') as f:
        return [json.loads(x) for x in f]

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
                x=base.execute('select lexeme_id,sense_id,family,language,word,status from archival_diagnostic where id=?',(i,)).fetchone()
                require(x is not None and x[-1]=='derivative_working_only','archive scope is not a mutable derivative '+i)
                exact=x[:-1]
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
