#!/usr/bin/env python3
"""Replay separately sourced EN/DE specialist and exact relational word formations."""
import argparse,base64,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from collections import Counter
from html import unescape
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH
from apply_v35_national_source_roles import GC

BASE={'less':'03c6e6a3197baac780a9ef5f7f37962bc91de2d80e9a25f606a75540958b1be2',
      'cond':'53d8c5babff9d602d3d3563450853f1bc981a61e0250ab1abe7e10a74f7e6e1c'}
FILES={'de-exact-specialist-roles.jsonl':'00e1b581b7ba6f692b94765b8c7071630c621271edf20a07913043677becd9d8',
       'en-exact-multiword-roles.jsonl':'456078bacf81a9f37d496e3947438965cd5bafa3d80da7a9245eadd3999bfeb9',
       'en-explicit-relational-suffix.jsonl':'93bb374a493058b0a883f7e1d72f45151367ac88183cc5ae2d47c0db35b6ffec',
       'en-exact-parent-physical-rows.jsonl.gz':'b8e127632edd9e10a3bef2edbfc6b17e6a95e7aeb68f8fedabf1a8cb3f148049',
       'protected-en-valuation-primary-ledger.json':'d8a769092060995c33a8fe600f3752a0613be3cf1526feb64a2b4ed45742bb8e'}
T='stage643_v37_exact_primary_and_relational_national_readings'
P='stage643_v37_protected_directed_historical_evidence'
def compress(x):return ' '.join(x.split())
def plain(x):return compress(unescape(re.sub(r'<[^>]+>',' ',x)))
def build(root,lane,out):
    h=root/'national'; s=h/'v37-proof'; p=h/'live-v36'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'] and digest(s/'gcide-0.54.tar.xz')==GC,'original edition drift')
    c={q['line']:q for q in load(enc)};parents={q['line']:q for q in load(s/'en-exact-parent-physical-rows.jsonl.gz')}
    with zipfile.ZipFile(root/'et11.zip') as ar:
        arch={q['id']:q for l in ar.open('database/lexemes.jsonl') if (q:=json.loads(l))['language']=='en'}
    def read(q):
        z=c[q['source_line']]; b=base64.b64decode(z['raw_base64'],validate=True)
        require(sha(b)==z['raw_sha256']==q['source_row_sha256'],'physical exact English row changed')
        a=json.loads(b);v=a['senses'][q['source_slot']]
        require((a['word'],a['pos'],a['lang_code'],v.get('id'),v['glosses'])==(q['word'],q['pos'],'en',
                q.get('source_sense',q.get('dictionary_sense')),q.get('source_glosses',q.get('dictionary_glosses')))
                and not v.get('form_of') and not v.get('alt_of'),'English typed reading drift')
        return a,v
    doc={}; gcide={}; rows={}; counts=Counter()
    def document(n,fp):
        require('/' not in n and '\\' not in n,'unscoped original locator')
        fn=s/'source'/n
        k=n,fp
        if k not in doc:
            b=fn.read_bytes();require(sha(b)==fp,'original source changed '+n)
            doc[k]=b
        return doc[k]
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db,tarfile.open(s/'gcide-0.54.tar.xz','r:xz') as tar:
        def rank(m,t,ph,o,exact,rh=None):
            require(t in RANKS,'rank-table scope mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
            require(sha(p0.encode())==ph and json.loads(p0)['recorded_competitors'][o]==exact and (rh is None or rh==sha(rr.encode())),
                    'current model-specific comparison drift: '+m)
        def witness(sc,si,m,ph,w,f):
            z=db.execute('select m.sense_id,b.model_id,m.payload,m.lexeme_id from binding b join membership m on m.id=b.membership_id where m.id=?',(sc,)).fetchone()
            require(z and z[:2]==(si,m) and sha(z[2].encode())==ph and (j:=json.loads(z[2]))['word']==w and j['documented_first_component']==f,
                    'exact active first-formative witness drift '+str(sc))
            return z[3],j
        def add(m,q,ref,sense,classification,method,projection):
            require(ref==q['word']+'\t'+q['pos'],'typed comparator required')
            k=(m,ref,sense);lang=q.get('language','en')
            if k not in rows:
                rows[k]=dict(lane=lane,language=lang,word=q['word'],pos=q['pos'],model=m,reference=ref,
                    classification=classification,independent_proof_type=method,projection_refs=[],
                    membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
                counts[lang]+=1
            r=rows[k]
            require(r['classification']==classification and r['independent_proof_type']==method,'ambiguous accepted proof')
            r['projection_refs'].append(projection)
        for q in load(s/'en-explicit-relational-suffix.jsonl'):
            if q['lane']!=lane:continue
            m,t=q['model'],q['rank_table']; ref=q['pool_record'][1]
            require(q['source_scope_only'] and not any(q[k] for k in ('membership_admitted','frequency_changed','rank_changed')),'scope expansion')
            rank(m,t,q['pool_sha256'],q['pool_ordinal'],q['pool_record'])
            a,z=read(q); tm=[dict(name=j['name'],args=j.get('args',{})) for j in a.get('etymology_templates',[])]
            require(q['independent_templates'] and all(j in tm for j in q['independent_templates'])
                    and q['literal_formation'] in a.get('etymology_text',''),'explicit literal suffix pattern changed')
            v=q['witness']; aid,v0=witness(v['scope'],v['sense'],m,v['membership_payload_sha256'],v['word'],v['first_component'])
            exact=arch[aid]; require(aid==q['base_lexeme_id'] and sha(canon(exact).encode())==q['base_archived_lexeme_json_sha256']
                    and {'ADJ':'adj','N':'noun','V':'verb','ADV':'adv'}.get(exact['pos'],exact['pos'])==q['base_pos'],'old lexical POS identifier mismatch')
            b=q['exact_parent_reading']; y=parents[b['line']];raw=base64.b64decode(y['b64'],validate=True)
            require(sha(raw)==y['sha256']==b['sha256'],'exact parent physical dictionary line changed')
            par=json.loads(raw);sl=par['senses'][b['slot']]
            require((par['word'],par['pos'],sl.get('id'),sl['glosses'])==(q['base_word'],q['base_pos'],b['source_sense'],b['glosses'])
                    and not sl.get('alt_of') and not sl.get('form_of'),'exact antecedent reading drift')
            add(m,q,ref,z['id'],'exact_relational_suffix_reading','direct_native_pattern_exact_parent_dictionary_and_archive',q)
        extract={}
        for q in load(s/'en-exact-multiword-roles.jsonl'):
            scope=[j for j in q['current_pool_refs'] if j['lane']==lane]
            if not scope:continue
            ref=q['reference'];m=q['target_model']
            require(q['no_admission_frequency_rank_or_whole_phrase_exclusion'] and ' ' in q['word'],'not an exact phrase role')
            for j in scope:
                require(j['model']==m and j['reference']==ref and j['kind']=='external','cross-scope phrase evidence')
                rank(m,'stage643_model_rank',j['pool_sha256'],*j['record'])
                for sc,si,w,g,f,ph in j['bases']:witness(sc,si,m,ph,w,f)
            a,z=read(q)
            require(q['recipient_etymology'] in a.get('etymology_text',''),'native specialist reading source diverges')
            for j in q['independent_sources']:
                if 'member' in j:
                    k=j['member']
                    if k not in gcide:gcide[k]=tar.extractfile(k).read()
                    x=gcide[k];o=j['offset'];e=x.find(b'<ent>',o+1);b=x[o:e if e!=-1 else len(x)]
                    require(sha(b)==j['raw_sha256'] and x[o:o+5]==b'<ent>','independent printed corpus bytes drift')
                    text=plain(b.decode('iso8859-1'))
                else:
                    k=j['source_local_filename']; b=document(k,j['source_sha256']); key=k,j['source_sha256']
                    if key not in extract:
                        extract[key]=compress(subprocess.check_output(['pdftotext','-layout',str(s/'source'/k),'-']).decode()) if b.startswith(b'%PDF') else plain(b.decode(errors='replace'))
                    text=extract[key]
                require(all(x.casefold() in text.casefold() for x in j['verified_snippets']),'independent source exact meaning snippet changed')
            add(m,q,ref,z['id'],q['status'],'pinned_primary_specialist_phrase_and_exact_source_reading',q|dict(current_pool_refs=scope))
        for q in load(s/'de-exact-specialist-roles.jsonl'):
            if q['lane']!=lane:continue
            m,t,ref=q['model'],q['rank_table'],q['exact_typed_reference']
            require(q['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation','broader German role change')
            for j in q['pool_locks']:rank(m,t,q['pool_sha256'],j['source_rank_ordinal'],j['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for j in q['active_exact_first_formative_anchors']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],j['word'],j['first'])
            j,b=q['sources'];original=document(j['raw_file'],j['raw_sha256']); rawdoc=document(j['source_text_filename'],j['extracted_sha256'])
            if original.startswith(b'%PDF'):
                key=j['raw_file'],j['raw_sha256']
                if key not in extract:extract[key]=subprocess.check_output(['pdftotext','-layout',str(s/'source'/j['raw_file']),'-'])
                require(extract[key]==rawdoc,'published PDF source extraction drift')
            require(j['matched_text'] in rawdoc.decode(errors='replace').splitlines()[j['line']-1],'published specialist source exact line drift')
            body=document(b['raw_file'],b['raw_sha256']).decode().splitlines()
            require('Bedeutung' in body[b['definition_line']-1] or 'division__text' in body[b['definition_line']-1],
                    'Duden base definition locus not an exact dictionary meaning')
            add(m,q,ref,'de-specialist:'+j['raw_sha256']+':'+str(j['line']),q['status'],'pinned_original_specialist_locus_plus_active_base',q)
        ledger=json.loads((s/'protected-en-valuation-primary-ledger.json').read_bytes()); ident=ledger['scope']
        for tb,k in [('residual','id'),('direct_model_review','scope'),('stage643_national_residual_reconciliation','id')]:
            z=db.execute('select payload from '+tb+' where '+k+'=?',(ident,)).fetchone()[0]
            require(sha(z.encode())==ledger['previous_payloads'][tb],'protected historical input changed')
        for q in ledger['source_loci']:
            b=document(q['name'],q['sha256']).decode().splitlines()
            for h0 in q['footprints']:
                i,j=h0['lines']; require(sha('\n'.join(b[i-1:j]).encode())==h0['sha256'],'protected source lines drift')
    expected={'less':{'en':21,'de':9},'cond':{'en':21,'de':1}}[lane]
    require(dict(counts)==expected,'unexpected exact documentary role census: '+str(counts))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+P+'(scope text primary key,payload text not null) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.execute('insert into '+P+' values(?,?)',(ident,canon(ledger)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),technical_rows_by_language=dict(counts),
                exact_projections=sum(len(q['projection_refs']) for q in rows.values()),protected_scope_researched=ident,
                retained_both_valuation_scenarios=True,new_global_certifications=0,rank_winner_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.lane,a.out)
