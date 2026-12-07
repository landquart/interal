#!/usr/bin/env python3
"""Replay source-scoped English/German evidence, protected uncertainty and technical holds."""
import argparse,base64,json,os,re,shutil,sqlite3,subprocess,tempfile
from html import unescape
from collections import Counter
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH

BASE={'less':'983a6c7e16946ddcfc9772b7891ce47ec817f8f39ddae02a1d1d4bb67b7fcdc2',
      'cond':'0755fb68a786e0ecab597c49bd06226fbc04979b0016e7a5f9b6cc7770855304'}
FILES={'de-exact-technical-roles.jsonl':'d420f718f5466c608db4d8cbf9df5d98d69d290230225e9bd535881740294bd4',
       'de-exact-technical-holds.json':'8dd01d94f739ea6a4d156f4e2dc5f1a657f236b6e27fbb2a2c7c03da28178b15',
       'exact-remaining-families.jsonl':'0af0b2da0e12617cd1ca1199a0d60b3578849280209997e0b05a0190ae34f0fd',
       'exact-scope-guards.jsonl':'b4cf4579002e31163d0eee8e62686a9bfc73e8268f8403994607e99785c84483',
       'protected-primary-observations.jsonl':'d0d6aecc1f62c44a103dbec491512ff6ed758414837fcdf70dcc4b6a4e3710ba'}
T='stage643_v40_exact_family_and_discipline_roles'
D='stage643_v40_de_exact_technical_reading_holds'
P='stage643_v40_protected_source_observations'
def build(root,prev,lane,out):
    h=root/'national'; s=h/'v40-proof'; p=prev
    require(not out.exists() and digest(p)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'],'source edition drift')
    c={q['line']:q for q in load(enc)}
    docs={}; rows={}; english={}; tech={}; past={}
    def doc(n,h):
        require('/' not in n and '\\' not in n,'unscoped original locator')
        if (n,h) not in docs:
            b=(s/'source'/n).read_bytes();require(sha(b)==h,'original source changed '+n);docs[(n,h)]=b
        return docs[n,h]
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def rank(m,t,ph,o,exact,rh=None):
            require(t in RANKS,'rank-table scope mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
            require(sha(p0.encode())==ph and json.loads(p0)['recorded_competitors'][o]==exact and (rh is None or rh==sha(rr.encode())),
                    'current model-specific comparison drift: '+m)
        def witness(sc,si,m,ph,w,f):
            z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(sc,)).fetchone()
            require(z and z[:2]==(si,m) and sha(z[2].encode())==ph and (j:=json.loads(z[2]))['word']==w and j['documented_first_component']==f,
                    'exact active first-formative witness drift '+str(sc))
        def add(m,q,ref,slug,kind,language):
            require(ref==q['word']+'\t'+q['pos'],'typed comparator required')
            k=m,ref,slug
            if k not in rows:
                rows[k]=dict(lane=lane,language=language,word=q['word'],pos=q['pos'],classification=kind,projection_refs=[],
                             membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
            require(rows[k]['classification']==kind,'source relation unexpectedly contradictory')
            rows[k]['projection_refs'].append(q)
        for f in ('exact-remaining-families.jsonl','exact-scope-guards.jsonl'):
            for q in load(s/f):
                if q['lane']!=lane:continue
                m=q['model'];v=q['pool_record']
                require(q['source_scope_only'] and not any(q[k] for k in ('frequency_changed','rank_changed','membership_admitted')),
                        'broader role than documented')
                rank(m,'stage643_model_rank',q['pool_sha256'],q['pool_ordinal'],v)
                j=c[q['source_line']]; b=base64.b64decode(j['raw_base64'],validate=True)
                require(sha(b)==j['raw_sha256']==q['source_row_sha256'] and q['source_edition']==j['source_sha256'],'physical lexical row drift')
                a=json.loads(b);sv=a['senses'][q['source_slot']]
                require((a['word'],a['pos'],a['lang_code'],sv.get('id'),sv['glosses'])==(q['word'],q['pos'],'en',q['source_sense'],q['source_glosses']),
                        'exact English reading not provided')
                et=(a.get('etymology_text') or '').strip()
                lit=et.rsplit('\n',1)[-1] if et.startswith('Etymology tree\n') else et
                tp=[dict(name=z['name'],args=z.get('args',{})) for z in a.get('etymology_templates',[])]
                require(lit==q['literal_formation'] and all(t in tp for t in q['templates']),'literal etymology linkage drift')
                if w:=q['exact_active_witness']:witness(w['scope'],w['sense'],m,w['membership_payload_sha256'],w['word'],w['first_component'])
                kind=q.get('disposition') or 'hold:'+q['guard']
                slug=q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}'
                require((m,v[1],slug) not in rows,'same source counted twice')
                add(m,q,v[1],slug,kind,'en')
        for q in load(s/'de-exact-technical-roles.jsonl'):
            if q['lane']!=lane:continue
            m,t,ref=q['model'],q['rank_table'],q['exact_typed_reference']
            require(q['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation','broader German role change')
            for j in q['pool_locks']:rank(m,t,q['pool_sha256'],j['source_rank_ordinal'],j['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for j in q['active_exact_first_formative_anchors']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],j['word'],j['first'])
            for j in q['sources']:
                b=doc(j['raw_file'],j['raw_sha256'])
                if j.get('definition_line'):
                    from lxml import html
                    x=html.parse(str(s/'source'/j['raw_file']))
                    senses=x.xpath('//*[@id="bedeutungen" or @id="bedeutung"]//*[starts-with(@id,"Bedeutung-")] | //*[@id="bedeutungen" or @id="bedeutung"]//div[contains(@class,"division__text")]')
                    if not senses:senses=x.xpath('//*[@id="bedeutungen" or @id="bedeutung"]')
                    require(any(v.sourceline==j['definition_line'] and v.text_content().strip() for v in senses) and
                        j['url'] in [q.get('href') for q in x.xpath('//link[@rel="canonical"]')],
                       'exact Duden definition missing: '+q['word'])
                elif j.get('matched_text'):
                    bb=doc(j['source_text_filename'],j['extracted_sha256']) if j.get('source_text_filename') else b
                    if b.startswith(b'%PDF'):
                        kk=j['raw_file']
                        if kk not in english:english[kk]=subprocess.check_output(['pdftotext','-layout',str(s/'source'/kk),'-'])
                        require(english[kk]==bb,'printed specialist PDF text extraction drift')
                    line=bb.decode(errors='replace').splitlines()[j['line']-1]
                    require(j['matched_text'] in line or j['matched_text'] in unescape(re.sub(r"<[^>]*>","",line)),
                        'exact institution/lexical context missing')
            j=q['sources'][0]
            add(m,q,ref,'de-specialist:'+j['raw_sha256']+':'+str(j['line']),q['status'],'de')
        deh=json.loads((s/'de-exact-technical-holds.json').read_bytes())
        for w,q in sorted(deh.items()):
            # Exact typed roles only. No ordinal-based association with untyped entries.
            ref=w+'\t'+('adj' if w=='quasistationär' else 'noun')
            joined=[]
            for m,payload in db.execute("select model,payload from stage643_current_recorded_pool where rank_table='stage643_model_rank' and model like '%:de:%' and instr(payload,?)",
                                        (json.dumps(ref,ensure_ascii=False),)):
                v=json.loads(payload)
                for j,y in enumerate(v['recorded_competitors']):
                    if y[:2]==['external',ref]:joined.append(dict(model=m,ordinal=j,row=y,pool_sha256=sha(payload.encode())))
            for j in q.get('sources',[]):
                b=doc(j['raw_file'],j['raw_sha256']); bb=doc(j['source_text_filename'],j['extracted_sha256'])
                require(b.startswith(b'%PDF') and
                  subprocess.check_output(['pdftotext','-layout',str(s/'source'/j['raw_file']),'-'])==bb,'original technical ruling context drift')
            tech[w]=q|dict(lane=lane,typed_reference=ref,documented_current_links=joined,no_admission_frequency_or_rank_change=True)
        for q in (load(s/'protected-primary-observations.jsonl') if 'protected-primary-observations.jsonl' in FILES else []):
            i=q['scope'];prev={}
            for t,k in [('residual','id'),('direct_model_review','scope'),('stage643_national_residual_reconciliation','id')]:
                z=db.execute('select payload from '+t+' where '+k+'=?',(i,)).fetchone()[0]
                require(sha(z.encode())==q['protected_input_pins'][t],'protected exact scope changed')
                prev[t]=json.loads(z)
            require(q['word']==prev['direct_model_review']['word'] and q['sense']==prev['direct_model_review']['sense']
                    and q['preference']==prev['direct_model_review']['preferred_model'] and
                    q['retained_models']==prev['direct_model_review']['retained_model_choices'],
                    'cannot infer protected resolution')
            for j in q['source_loci']:
                if j.get('file'):doc(j['file'],j['sha256'])
                compact=j.get('compact_extracted_pages',[])
                for z in compact:
                    if (s/'source'/z['file']).is_file():doc(z['file'],z['sha256'])
                if compact:
                    # Optional regenerated page PDFs can have different metadata. The
                    # immutable full PDF and anchored page text are the authority.
                    bounds={'cedural-un-899.pdf':(9,10,'cedural character.','question other than that of a pro-'),'cedural-ojp.pdf':(5,5,'cedural criminal laws','substantive and pro-')}
                    first,last,needle,hanging=bounds[j['file']]
                    excerpt=subprocess.check_output(['pdftotext','-layout','-f',str(first),'-l',str(last),
                        str(s/'source'/j['file']),'-']).decode(errors='replace')
                    ls=excerpt.splitlines()
                    hit=[i for i,l in enumerate(ls) if needle in l]
                    require(hit and any(hanging in '\n'.join(ls[max(0,i-14):i]) for i in hit),'exact cross-line false hit not verified')

            past[i]=q
    require(len(tech)==6 and len(past)==2 and rows,'documentary evidence or hold census empty')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+D+'(word text primary key,payload text not null) without rowid')
            db.execute('create table '+P+'(scope text primary key,payload text not null) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.executemany('insert into '+D+' values(?,?)',[(k,canon(tech[k])) for k in sorted(tech)])
            db.executemany('insert into '+P+' values(?,?)',[(k,canon(past[k])) for k in sorted(past)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),lexical_readings=len(rows),
                exact_projections=sum(len(q['projection_refs']) for q in rows.values()),protected_scopes_researched=sorted(past),
                by_language=dict(Counter(q['language'] for q in rows.values())),de_typed_holds=len(tech),
                all_prior_hypotheses_and_decisions_retained=True,new_global_certifications=0,rank_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','prev','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.prev,a.lane,a.out)
