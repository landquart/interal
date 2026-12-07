#!/usr/bin/env python3
"""Replay exact independently selected polysemous parent branches and preserve holds."""
import argparse,base64,gzip,json,os,re,shutil,sqlite3,tarfile,tempfile
from collections import Counter
from html import unescape
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,ARCH
from apply_v35_national_source_roles import GC

BASE={'less':'8c5b8f3f81756d3678778580baa7821e271e50095212b0a0a99bf0cd6f842529',
      'cond':'ca2637fdc9be31cce47202da4c5d9df30d2bae141cf808064814d2e11fd8c567'}
FILES={
'a-exact-parent-holds.jsonl.gz':'59d4fd548e75c39f6cc56f6efbeec77b444334c0fdc313848e8beabfee428260',
'a-exact-parent-roles.jsonl.gz':'c6dfd9eadfacbbe2e97063969f89e8e2bb9ad58554958c588b86ede3dd10c1a3',
'a-printed-primary-witnesses.jsonl.gz':'72207c7fb8f9142d96ad9d2c1861997944b68831232ba315582dc66348bbf0b1',
'b-exact-parent-branch-source-roles.jsonl.gz':'4a01a48aa6456e1a70870de96d2a40e302cf7ffa667a41f8bf552ebb634f4f26',
'b-parent-reading-holds.jsonl.gz':'cfa789cb4044f90cefa2588b93d5f5d938ab9e036970be9c25c06640d14f6c1d',
'c-en-v44-perspectival-to-uncompassionate-reviewed.jsonl.gz':'6612faa6be9a916618da8c0300ee2da5a6485b06e83f204d325d280c85077763',
'exact-parent-original-physical-rows.jsonl.gz':'df1a4eca40a83a93d276c0b11487f02a07aeab94d5bb0668a64735760e82e7be'}
T='stage643_v44_exact_disambiguated_historical_parent_scopes'
def lit(a):
    s=(a.get('etymology_text') or '').strip()
    return s.rsplit('\n',1)[-1] if s.startswith('Etymology tree\n') else s
def plain(x):return ' '.join(unescape(re.sub(r'<[^>]+>',' ',x)).split())

def build(root,prev,lane,out):
    h=root/'national'; s=h/'v44-proof'
    require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'] and digest(s/'gcide-0.54.tar.xz')==GC,'original edition drift')
    c={q['line']:q for q in load(enc)}
    par={q['line']:q for q in load(s/'exact-parent-original-physical-rows.jsonl.gz')}
    qi={sha(canon(q).encode()):q for q in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if q['language']=='en'}
    def read(q):
        z=c[q['source_line']];b=base64.b64decode(z['raw_base64'],validate=True)
        a=json.loads(b);t=a['senses'][q['source_slot']]
        r=q.get('source') or dict(hash=q['source_row_sha256'],id=q['source_sense'],original_sha256=q['source_edition'],exact_formation=q['literal_formation'])
        require(sha(b)==z['raw_sha256']==r['hash'] and z['source_sha256']==r['original_sha256']
                and (a['word'],a['pos'],a['lang_code'],t.get('id'),t['glosses'])==(q['word'],q['pos'],'en',r['id'],q['source_glosses'])
                and r['exact_formation'] in a.get('etymology_text',''),'exact English frozen target drift '+q['word'])
        return a,t
    def parent(j,w=None,p=None):
        x=par[j['line']];b=base64.b64decode(x['raw_base64'],validate=True)
        require(sha(b)==x['raw_sha256']==j['raw_sha256'],'exact parent physical bytes drift')
        a=json.loads(b);v=a['senses'][j['slot']]
        require((w is None or a['word']==w) and (p is None or a['pos']==p) and v.get('id')==j['sense'] and v['glosses']==j['glosses'],'the parental sense was not independently known')
        return a
    docs={}; rows={}; gcide={}; shared=set(); base_pins={}
    def doc(n,fp):
        require('/' not in n and '\\' not in n,'unscoped original locator')
        k=n,fp
        if k not in docs:
            b=(s/'source'/n).read_bytes();require(sha(b)==fp,'original source changed '+n);docs[k]=b
        return docs[k]
    with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db,tarfile.open(s/'gcide-0.54.tar.xz','r:xz') as tar:
        def member(k,pin):
            if k not in gcide:
                gcide[k]=tar.extractfile(k).read();base_pins[k]=sha(gcide[k])
            require(base_pins[k]==pin,'printed original member changed')
            return gcide[k]
        def pool(m,ph=None):
            p0=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
            require(ph is None or sha(p0.encode())==ph,'original scoped comparator pool changed')
            return json.loads(p0)['recorded_competitors'],sha(p0.encode())
        def exact_locator(q,m,ref):
            if z:=q.get('previous_exact_record_receipt'):
                rows,p=pool(m,z['pool_sha256']);i=z['rank_ordinal'];r=rows[i]
                require(r==['external',ref,z['old_F_upper'],z['current_F_upper']],'current C exact row drift')
                return i,r,p
            if 'pool_ordinal' in q:
                rows,p=pool(m,q['pool_sha256']);i=q['pool_ordinal'];r=rows[i]
                require(r[:2]==['external',ref],'current A exact row drift')
                return i,r,p
            if 'queue_record_sha256' in q:
                z=qi[q['queue_record_sha256']]
                require((z['model'],z['reference'],z['kind'])==(m,ref,'external') and
                        z['possible_origins'][q['original_link']['origin_index']]['word']==q['word'],'current B origin row drift')
            rows,p=pool(m);r,=[(i,x) for i,x in enumerate(rows) if x[:2]==['external',ref]]
            return (*r,p)
        def witness(m,o):
            tab=o['table']
            if tab=='binding+membership':
                z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(o['scope'],)).fetchone()
                require(z and z[:2]==(o['sense'],m) and sha(z[2].encode())==o['payload_sha256'] and
                        json.loads(z[2])['documented_first_component']==o['first_formative'],'active parent meaning was substituted')
            else:
                require(re.fullmatch(r'stage643_v[2-4][0-9]_[a-z0-9_]+',tab) is not None,'unrecognized prior proof table')
                ls=db.execute('select payload from '+tab+' where model=? and reading=?',(m,o['reading'])).fetchall()
                require(any(sha(z[0].encode())==o['payload_sha256'] for z in ls),'exact only-positive parent proof missing')
        def add(m,q,ref,slug,kind):
            require(ref==q['word']+'\t'+q['pos'],'typed comparator required')
            k=m,ref,slug
            require(k not in rows,'ambiguous or duplicate optional source-only role')
            rows[k]=dict(lane=lane,language='en',word=q['word'],pos=q['pos'],classification=kind,projection_refs=[q],
                         rank_changed=False,membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
        for q in load(s/'a-printed-primary-witnesses.jsonl.gz'):
            b=member(q['member'],q['member_sha256'])
            for z in q['records']:
                x=z['raw_latin1'].encode('latin1')
                require(sha(x)==z['record_sha256'] and x in b and (a:=b.index(x))>=0
                        and (b[:a].count(b'\n')+1,b[:a+len(x)].count(b'\n')+1)==(z['first_line'],z['last_line']),'independent printed base scope drift')
                shared.add(z['record_sha256'])
        for f,group,hold in [('a-exact-parent-roles.jsonl.gz','a',False),('a-exact-parent-holds.jsonl.gz','a',True),
                             ('b-exact-parent-branch-source-roles.jsonl.gz','b',False),('b-parent-reading-holds.jsonl.gz','b',True),
                             ('c-en-v44-perspectival-to-uncompassionate-reviewed.jsonl.gz','c',None)]:
            for q in load(s/f):
                if q['lane']!=lane:continue
                m=q['model'];ref=q['word']+'\t'+q['pos']
                require(not any(q.get(k,False) for k in ('frequency_changed','rank_changed','membership_admitted')),'selected parent implies changed binding')
                i,row,p=exact_locator(q,m,ref)
                a,t=read(q)
                w=q.get('explicit_parent') or q.get('resolved_parent')
                qpos=q.get('parent_pos')
                opts=q.get('exact_documented_parent_pos_sense_options',q.get('exact_active_parent_options',[]))
                for j in opts:
                    parent(j['parent_reading'],w,qpos)
                    for x in j['proofs']:witness(m,x)
                prs=q.get('matched_parent_reading_branches',q.get('selected_parent_reading_options',[]))
                if o:=q.get('exact_selected_parent_reading'):prs=[*prs,o]
                for x in prs:parent(x,w,qpos)
                for x in q.get('independently_printed_bridges',[]):
                    member(x['member'],x['member_sha256'])
                    require(all(z['record_sha256'] in shared for z in x['records']),'exact independent base not found')
                for x in q.get('independent_base_proof',[]):
                    b=member(x['member'],x['member_sha256'])[x['offset']:x['end']]
                    require(sha(b)==x['source_record_sha256'] and
                            x['verified_source_locator'].casefold() in plain(b.decode('latin1')).casefold(),'exact original printed source not replayable')
                for x in q.get('webster_gcide_primary_loci',[]):
                    b=member(x['member'],x['member_sha256']);o=x['offset0'];require(sha(b[o:o+x['length']])==x['raw_sha256'],'original printed role bytes changed')
                for x in q.get('published_primary_loci',[]):doc(x['raw_file'],x['sha256'])
                cl=q.get('classification',q.get('status',q.get('review_kind')))
                h0=hold if group!='c' else cl.startswith('hold_')
                add(m,q|dict(now_exact_rank_ordinal=i,now_exact_rank_record=row,now_exact_pool_sha256=p),ref,
                    t.get('id') or f'line:{q["source_line"]}:slot:{q["source_slot"]}',('hold:' if h0 else 'documented_exact:')+cl)
    require(rows,'no source-only witnesses')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(prev,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),exact_queue_roles=len(rows),
                exact_holds=sum(q['classification'].startswith('hold:') for q in rows.values()),
                new_global_certifications=0,rank_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','prev','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.prev,a.lane,a.out)
