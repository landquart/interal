#!/usr/bin/env python3
"""Replay reviewed historical head links and one stale wrong archive comparison."""
import argparse,collections,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_next_shared_en_de_cohorts import en_source
from apply_indexed_national_morphology_clusters import CACHES
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import Parse,sha
from verify_pinned_national_cache import verify_cache

BASE={'less':'4e38e79ab8a08e6d121a9d740651b6cc7c3a77ba124df2dc73d9c9f737e68a2f',
      'cond':'e27247fae3fe1307810327981f4e8a9b5816dd7fde05ca6209d5c2198aa924d7'}
TABLE='stage643_v28_exact_native_cross_family_roles'
PRUNE='stage643_v28_exact_wrong_archive_model_guards'
EN=('reviewed-english-v26-first-locus-cohorts-competitor-proof.jsonl','ceabb721666bab0cda46e6e011b1ef5a085bbcae1e623b699154df48f8bf5b22')
EX=('en-v26-historical-collision-receipt.jsonl','7a645d90ffe20d3434a25a1e9de5e2983a96be67d56626381b6d949b9378d41a')
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
MODEL='stage643:model:fac:en:latin-pivot:aedifico'
SCOPE='et11:membership:1129'
AH='0b479ebdd0288f10ee1c58914d4f291fed4f15eabba2fc295e1b857c8f07dd76'
RANKS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'

def replay(home,lane,out):
    h=home/'national'; p=h/'live-v27'/f'{lane}.sqlite'; inp=h/'v28-proof'
    require(not out.exists() and digest(p)==BASE[lane] and digest(home/'et11.zip')==ARCH,'pinned checkpoint drift')
    def packet(spec):
        path=inp/spec[0];require(digest(path)==spec[1],'proof packet drift');return list(load(path))
    en=[a for a in packet(EN) if lane in a['base_attested_same_sense']]
    clips=packet(EX)
    source=inp/'ahd-hacienda.html';require(digest(source)==AH,'pinned AHD source changed')
    o=Parse();o.feed(source.read_text(errors='replace')); body=' '.join(' '.join(o.body).split())
    require(all(x in body for x in ('hacienda','facienda','facere','estate')),'exact archive source lacks donor and meaning')
    verify_cache(h/'sealed-source-cache/en-physical-rows.jsonl.gz',CACHES['en'],en,'en',lambda d,r:en_source(d,r,lane))
    rows={}; touched=[]
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def pool(model,t='stage643_model_rank'):
            return db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,t)).fetchone()[0]
        for q in en:
            w,m=q['word'],q['target_model'];b=q['base_attested_same_sense'][lane]
            v=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
            require(v and v[:2]==(b['sense'],m) and sha(v[2].encode())==b['base_hash']
                    and json.loads(v[2])['gloss']==b['base_gloss'],'exact ancestral scope drift')
            for l in q['exact_competitor_links']:
                if l['projection']!=lane:continue
                ps=pool(m); ref=l['reference']; key=m,ref,q['dictionary_sense']
                require(ref==w+'\t'+q['pos'] and l['model']==m and sha(ps.encode())==l['pool_sha256']
                        and json.loads(ps)['recorded_competitors'][l['rank_ordinal']]==l['row']
                        and l['row'][:2]==['external',ref] and key not in rows,'ambiguous or stale exact external comparison')
                rows[key]=q|dict(classification='exact_national_ancestral_reading_role_nonexclusive_across_families',
                                 membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
        for q in clips:
            t=q['rank_table']; a=q['exact_rank_context']
            require(t in RANKS and q['lane']=='cond' and q['model']==MODEL and q['scope']==SCOPE
                    and q['rank_scope_only'] and q['prior_review'][0]['html_sha256']==AH,'invalid archived comparator proof scope')
            ps=pool(MODEL,t); st=json.loads(ps); rr=q['exact_rank_row']
            if lane=='less':
                require(not any(z[:2]==a['observed_row'][:2] for z in st['recorded_competitors']),
                        'primary projection unexpectedly contains duplicate wrong edge')
                continue
            with zipfile.ZipFile(home/'et11.zip') as ar:
                for kind,data in q['archival_identity'].items():
                    src=ar.read('database/'+kind+'s.jsonl');line=src.splitlines(keepends=True)[data['line']-1]
                    require(sha(src)==data['file_sha256'] and data['raw_sha256'] in (sha(line),sha(line.rstrip(b'\r\n')))
                            and json.loads(line)==data['record'],'archived exact identity or reading mismatch')
            rp=db.execute('select payload from '+t+' where model=?',(MODEL,)).fetchone()[0]; r=json.loads(rp)
            require(sha(ps.encode())==a['pool_sha256'] and sha(rp.encode())==q['previous_rank_payload_sha256']
                    and st['recorded_competitors'][a['ordinal']]==a['observed_row'] and r['open_prior_competitors'].count(rr)==1,
                    'stale original rank scope differs')
            st['recorded_competitors']=[z for z in st['recorded_competitors'] if z!=a['observed_row']]
            r['open_prior_competitors']=[z for z in r['open_prior_competitors'] if z!=rr]
            remain=[z for z in st['recorded_competitors'] if z[3]>=st['representative_F_lower']]
            require(st['representative_F_lower']==q['incumbent_F_lower'] and len(st['recorded_competitors'])==q['rank_after_count']
                    and remain==st['unbounded_or_overlapping_recorded_competitors'] and len(remain)==q['rank_after_overlapping']
                    and not st['global_certified'] and not st['strict_recorded_representative'] and not r[KEY],
                    'remaining competitors, status or coverage changed')
            touched.append((t,r,st,q))
    require(len(rows)==13 and len(touched)==(2 if lane=='cond' else 0),'incomplete scoped changes')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+PRUNE+'(rank_table text,model text,scope text,payload text not null,primary key(rank_table,model,scope)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            for t,r,st,q in touched:
                db.execute('update '+t+' set payload=? where model=?',(canon(r),MODEL))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(st),t,MODEL))
                db.execute('insert into '+PRUNE+' values(?,?,?,?)',(t,MODEL,SCOPE,canon(q)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),
                removed_exact_comparison_roles=bool(touched),rank_tables_updated=len(touched),new_leaders=0,
                no_source_IPM_or_membership_change=True,development_partition_unchanged=True)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out)
