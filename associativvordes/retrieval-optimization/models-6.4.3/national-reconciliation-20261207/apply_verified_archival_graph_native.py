#!/usr/bin/env python3
"""Replay reviewed English graph joins and exact German technical-source anchors."""
import argparse,base64,collections,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from apply_indexed_national_morphology_clusters import CACHES,read_url,same_content
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha

BASE={'less':'f7a826c5e7461a12d3c89f90ed70f939d1c45c071df19ad74d7c1adefa63ac67',
      'cond':'61eb6cac7b96962b1b4063a0b128f9ebea5f72fd4ba92394b4d27f6f896aa322'}
TABLE='stage643_v27_exact_graph_and_technical_native_roles'
EN=('v26-graph-semantic-accepted.jsonl','2dac2ea4a76f0c2b044ff2bb476695ea6e37c9a45efc3ae4f6b200a7fe67eceb')
DE=(
 ('de-v24-spectrum-ferrit-locked-proofs.jsonl','5c592f5d3416488bca36533b2752a3dc6393901b2b8ef9bafc34703eb8c6ed7c'),
 ('de-v25-flexion-inversion-contraction-locked-proofs.jsonl','aa82264a980b58a2c33a5b7093a10a12c37329034d18ded0a5a91f937148c176'))
MAN=('de-v25-technical-source-byte-manifest.json','fd39fc8a8bfeed42c775303449bf6a089dc925959eedf8194089f3446b7ce805')
REVIEW={'Strontiumferrit':(2,[0]),'Kernresonanzspektroskopie':(27,[4]),
        'Infrarotspektrum':(29,[3]),'Linienspektrum':(8,[3]),'Inversionstemperatur':(21,[9]),
        'Binnenflexion':(12,[11]),'Kontraktionsfähigkeit':(22,[13,14]),
        'Beißreflex':(28,[16,17]),'Reflexionsgrad':(23,[19,17])}

def replay(home,lane,out):
    h=home/'national'; p=h/'live-v26'/f'{lane}.sqlite'; inp=h/'v27-proof'
    require(not out.exists() and digest(p)==BASE[lane],'pinned input changed')
    def file(spec):
        path=inp/spec[0];require(digest(path)==spec[1],'proof packet drift');return path
    en=[a for a in load(file(EN)) if a['lane']==lane]
    de=[a for s in DE for a in load(file(s)) if a['lane']==lane]
    md=json.loads(file(MAN).read_bytes()); docs={}
    def de_source(i,exact_word=None):
        d=md[i]; u=d['url']; path=inp/'de-raw'/d['cache_basename']
        require(d['cache_basename']==sha(u.encode())+'.raw' and d['find'] and
                d['state'].startswith('exact') and path.stat().st_size==d['raw_bytes'],'undocumented original source')
        if i not in docs:docs[i]=read_url(inp/'de-raw',u)
        raw,text=docs[i]
        require(raw==d['raw_sha256'] and all(same_content(text,z['match']) for z in d['find']),
                'German exact source checksum or scoped text mismatched: '+u)
        require(not exact_word or any(x['match']==exact_word for x in d['find']),
                'missing exact modern head confirmation')
        return dict(url=u,raw_sha256=raw,printed_page=d['pdf_printed_page'],file_page=d['pdf_file_page'],
                    verified_terms=[z['match'] for z in d['find']])
    raw=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(raw)==CACHES['en'],'pinned English edition changed')
    cache={q['line']:q for q in load(raw)}
    orig={(q['model'],q['reference'],sha(canon(q).encode())) for q in load(home/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if q['kind']=='external'}
    rows={}
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def pool(model,ref,pin,i,v):
            rs=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(model,)).fetchone()
            require(rs and sha(rs[0].encode())==pin and json.loads(rs[0])['recorded_competitors'][i]==v and
                    v[:2]==['external',ref],'exact live comparator mismatch')
        def add(m,ref,reading,q,kind):
            k=m,ref,reading
            require(k not in rows,'ambiguous or duplicate proof row')
            rows[k]=q|dict(classification=kind,membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
        for q in en:
            w,m,rr=q['word'],q['model'],q['source']; ref=w+'\t'+q['pos']; e=q['source_graph']
            require(not db.execute("select 1 from direct_model_review where json_extract(payload,'$.family')=? and json_extract(payload,'$.language')='en' and json_extract(payload,'$.word')=? and json_extract(payload,'$.protected')=1",(q['family'],w)).fetchone(),
                    'protected scope must remain separate')
            pool(m,ref,q['pool_sha256'],q['rank_ordinal'],q['rank_row'])
            x=cache[rr['line']]; b=base64.b64decode(x['raw_base64'],validate=True); d=json.loads(b); s=d['senses'][rr['slot']]
            require(sha(b)==rr['raw_sha256']==x['raw_sha256'] and e['raw_sha256'] in (sha(b),sha(b+b'\n'),sha(b+b'\r\n'))
                    and rr['sha256']==x['source_sha256'] and rr['line']==e['pinned_line'],'frozen original row or graph anchor changed')
            require((d['word'],d['pos'],d['lang_code'],s['glosses'],s.get('id'))==(w,q['pos'],'en',q['glosses'],q['sense_id'])
                    and not s.get('form_of') and not s.get('alt_of'),'inactive or non-exact source reading')
            ts=q['template_parent_witnesses']; t=d['etymology_templates'][e['template_slot']]
            require(t in ts and all(z in d['etymology_templates'] for z in ts),'literal exact derivational template drift')
            parent=e['raw_parent'][1]
            require(e['raw_parent'][0]=='en' and e['parent_shortest_hops']==0 and
                    all(z['word'].casefold()==parent.casefold() for z in q['active_bases']),'cross-edition or ambiguous parent')
            for z in q['active_bases']:
                m0,ss,mp=db.execute('''select b.model_id,m.sense_id,m.payload from binding b join membership m on b.membership_id=m.id
                                      where m.id=?''',(z['scope'],)).fetchone()
                require((m0,ss,sha(mp.encode()),json.loads(mp)['gloss'])==(m,z['sense'],z['sha256'],z['gloss']),
                        'exact active native root witness no longer matches')
            add(m,ref,q['sense_id'] or 'en-slot:'+str(rr['slot'])+':'+rr['raw_sha256'],q,'reviewed_historical_graph_native_base_for_exact_reading')
        for q in de:
            w,m,ref=q['word'],q['model'],q['exact_typed_reference']
            require(ref==w+'\t'+q['pos'] and (m,ref,q['worklist_digest']) in orig,'original technical comparator drift')
            for ll in q['pool_locks']:pool(m,ref,q['pool_sha256'],ll['source_rank_ordinal'],ll['source_rank_record'])
            pr=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
            require(sha(pr.encode())==q['confirmed_current_rank_record_sha256'],'German historical rank role shifted')
            head,bases=REVIEW[w]
            hits=[de_source(head,w)]+[de_source(i) for i in bases]
            partial=q['evidence_strength']=='partial_native_technical_scope_only'
            require(partial==(w in {'Kernresonanzspektroskopie','Strontiumferrit'}),'undeserved exact scope closure')
            add(m,ref,'de-specialist-scope:'+w,q|dict(verified_source_loci=hits,partial_first_formative=partial),
                'partial_technical_scope_does_not_confirm_first_formative' if partial else 'verified_specialist_native_technical_reading')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'; shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),
                counts=dict(collections.Counter(v['language']+':'+v['classification'] for v in rows.values())),
                no_frequency_rank_membership_change=True,development_partition_unchanged=True)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out)
