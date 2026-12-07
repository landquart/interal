#!/usr/bin/env python3
"""Replay reviewed exact native scopes and one proven deformed comparator exclusion."""
import argparse,base64,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from scan_scoped_native_compound_cohorts import direct
from apply_indexed_national_morphology_clusters import CACHES
from apply_national_historical_scope_repair import ARCH,KEY,RANKS
from integrate_national_competitor_evidence import load
from attach_v12_documentary_evidence import sha
from reconcile_national_formation import canon,digest,require

BASE={'less':'7eea2016f7bad4f7cc4e341015bb06108eda9d9ef3311be4c2b9cce2e25123f4',
      'cond':'4a59adeb504ea6e42221e84145dfd5d136ff9f4cd45cb965aa0e6f7700649b92'}
TABLE='stage643_v34_verified_national_scoped_compound_readings'
RANK='stage643_v34_exact_deformation_rank_guard'
EN=('en-reviewed-exact-native-compound-links.jsonl.gz','3324b8cd765af16d0bdb94f4f44f910998365cb088161f8f3e387778ec2d5355')
DE=('de-untyped-typed-dictionary-witnesses-checked.jsonl','70bd2c9f8b2cc6725e80c902da20a3c10afa28ee86e80ee54cd65ba12bbedee7')
NEG=('en-v33-suitmation-exact-deformation-and-origin-proof.json','7edb3b5a90cf191d5e3c81e45070928829751a6cf9db52c91c79dda169506ecd')
M='stage643:model:anim:en:-ation:process'
LONGO={'author':'Angela Longo','published':2019,'title':'Cross-influence Between Robot Anime and Tokusatsu in SSSS.Gridman',
       'primary_url':'https://papers.iafor.org/wp-content/uploads/papers/acah2019/ACAH2019_50700.pdf?t=8#page=4',
       'pdf_file_page':4,'verified_short_excerpt':'short for suit animation',
       'verification':'publisher PDF page located and checked; byte download denied; the nondestructive frozen dictionary source remains the replay input'}

def replay(home,lane,out):
    h=home/'national'; s=h/'v34-proof'; p=h/'live-v33'/f'{lane}.sqlite'; arc=home/'et11.zip'
    require(not out.exists() and digest(p)==BASE[lane] and digest(arc)==ARCH,'baseline or local archive drift')
    def inp(pin):
        f=s/pin[0];require(digest(f)==pin[1],'proof packet SHA drift');return f
    en=[a for a in load(inp(EN)) if a['lane']==lane]
    de=[a for a in load(inp(DE)) if a['lane']==lane]
    neg=json.loads(inp(NEG).read_bytes())
    raw=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(raw)==CACHES['en'],'English physical edition drift')
    cache={q['line']:q for q in load(raw)}
    def read(raw,line,pin):
        rr=raw[line];b=base64.b64decode(rr['raw_base64'],validate=True)
        require(sha(b)==rr['raw_sha256']==pin,'physical raw reading provenance changed')
        return json.loads(b)
    rows={}; modifications={}
    def add(model,ref,sense,q,kind):
        key=model,ref,sense
        require(key not in rows,'ambiguous or duplicate evidence')
        rows[key]=q|dict(classification=kind,membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def prec(model,t='stage643_model_rank'):
            p0=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table=?",(model,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(model,)).fetchone()[0]
            return p0,rr,json.loads(p0),json.loads(rr)
        def witness(scope):
            return db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(scope,)).fetchone()
        for q in en:
            w,m,ref=q['word'],q['model'],q['reference']
            require(ref==w+'\t'+q['pos'],'native scope is not exact typed POS')
            p0,rr,st,r=prec(m)
            require(sha(p0.encode())==q['current_pool_sha256'] and
                    st['recorded_competitors'][q['current_pool_ordinal']]==q['current_pool_record']
                    and q['current_pool_record'][:2]==['external',ref],'native audited target row drift')
            z=read(cache,q['source_line'],q['source_row_sha256']);v=z['senses'][q['source_slot']]
            require((z['word'],z['lang_code'],z['pos'],v.get('id'),v['glosses'])==(w,'en',q['pos'],q['source_sense'],q['source_glosses'])
                    and not v.get('alt_of') and not v.get('form_of'),'exact reading was broadened or converted to independent inflection')
            b=q['confirmed_same_scope_parent']; proof=witness(b['scope'])
            require(proof and proof[:2]==(b['sense'],m) and sha(proof[2].encode())==b['membership_payload_sha256']
                    and json.loads(proof[2])['documented_first_component']==b['first_component'],'semantic direct same-model base is not current')
            require(any(t==q['literal_template'] and l==q['literal_formation'] and b['word'] in (a,c)
                        for a,c,t,l in direct(z)), 'literal component parsing or witness mismatch')
            add(m,ref,q['source_sense'] or 'en-source-slot:'+str(q['source_slot'])+':'+q['source_row_sha256'],q,
                'same_exact_meaning_native_prefix_or_compound_documentary_role')
        for q in de:
            w,m=q['word'],q['model']; l=q['pool_lock']; i,old=l['lock']; ref=old[1]
            p0,rr,st,r=prec(m)
            require(old[0]=='external' and ref==w and l['model']==m and l['lane']==lane and sha(p0.encode())==l['pool_sha']
                    and sha(rr.encode())==q['model_rank_sha256'] and st['recorded_competitors'][i]==old and
                    all(q[k] for k in ('forbid_membership_mutation','forbid_frequency_mutation','forbid_rank_mutation')),
                    'untyped lexical origin or protected scope drift')
            for g in q['current_exact_same_model_anchors']:
                x=witness(g['scope'])
                require(x and x[:2]==(g['sense'],m) and sha(x[2].encode())==g['membership_payload_sha256'],
                        'existing exact native or archived root anchor not joined')
            for a in q['source_loci']:
                require(digest(s/'de-raw'/a['raw_cache_filename'])==a['raw_sha256'],'German exact dictionary physical bytes changed')
            for a in q['frozen_source_loci']:
                z=s/'de-raw'/f"de-{a['line']}.raw"
                if not z.is_file():
                    z=s/'de-raw'/f"frozen-de-{a['line']}.raw"
                require(digest(z)==a['raw_sha256'] and (v:=json.loads(z.read_bytes()))['word']==a['exact_word']
                        and v['pos']==a['pos'],'pinned original German lexical reading drift')
            if w=='naiv':
                anchor,=[g for g in q['frozen_named_archive_scope_rejoins'] if g['lane']==lane]
                require(anchor['archive_zip_sha256']==ARCH and not anchor['current_same_model_active']
                        and not anchor['original_pool_reference_is_lexeme_id'],'excluded historical identity or rank scope changed')
                with zipfile.ZipFile(arc) as ar:
                    for z in ('membership','lexeme','sense'):
                        a=anchor[z];b=ar.read('database/'+a['table']+'.jsonl'); line=b.splitlines(keepends=True)[a['line']-1]
                        require(sha(b)==a['file_sha256'] and a['raw_sha256'] in (sha(line),sha(line.rstrip(b'\r\n')))
                                and json.loads(line)==a['record'],'protected exact historical sense altered')
                require(anchor['membership']['record']['status']=='excluded_from_working_register'
                        and anchor['membership']['record']['id']=='et11:membership:7940' and
                        not db.execute("select 1 from membership where id='et11:membership:7940'").fetchone(),
                        'prior exclusion improperly reopened')
            add(m,ref,'de-untyped-lookup:'+w,q|dict(language='de',pos=q['proposed_source_dictionary_pos'] or 'untyped_source',
                                                   original_rank_reference_kept_untyped=True),
                'typed_source_witness_untyped_original_identity_not_bound:'+q['status'])
        w=neg['word']
        require(neg['model']==M and w=='suitmation' and neg['ranking_scope_only'] and neg['no_certification']
                and neg['do_not_change_membership_or_IPM'],'exact removal authority drift')
        sf=neg['source']; z=read(cache,sf['line'],sf['raw_sha256'])
        require((z['word'],z['lang_code'],z['pos'])==('suitmation','en','noun') and len(z['senses'])==1 and
                z['senses'][0]['glosses']==sf['readings'][0]['glosses'] and z['senses'][0]['id']==sf['readings'][0]['id'] and
                not z['senses'][0].get('form_of') and not z['senses'][0].get('alt_of') and
                any(t['args']==neg['structured_blend'] for t in z['etymology_templates']) and
                any(t['args']==neg['structured_donor'] for t in z['etymology_templates']) and 'anim' not in w,
                'deformation not actually documented for entire exact source noun')
        for q in neg['exact_rank_records']:
            if q['lane']!=lane:continue
            t=q['rank_table']
            require(t in RANKS and t not in modifications,'unexpected duplicate rank projection')
            ps,rr,st,r=prec(M,t)
            proof=db.execute('select payload from stage643_prior_frontier_bound where rank_table=? and model=? and ordinal=?',
                             (t,M,q['original_prior_index'])).fetchone()[0]
            d=json.loads(proof)
            require(sha(ps.encode())==q['pool_sha256'] and sha(rr.encode())==q['rank_sha256'] and sha(proof.encode())==q['prior_bound_receipt_sha256'],
                    'old exact historical anonymous source not established')
            a,=d['origin_candidates']
            require(a['ordinal']==q['original_model_frontier_index'] and a['origin_model']==M and a['word']==a['original']['word']==w,
                    'formerly anonymous comparator has more than one lexical origin')
            old=[]; original=tuple(st['recorded_competitors'])
            for item in q['remove_only_exact_nonconservative_competitors']:
                row=item['row']; require(original[item['ordinal']]==row and st['recorded_competitors'].count(row)==1,'exact validated current record missing')
                if row[0]=='external':
                    key=row[1:3]; require(key[0] in ('suitmation','suitmation\tnoun') and r['open_external_competitors'].count(key)==1,
                                          'wrong typed/untyped role removal')
                    r['open_external_competitors'].remove(key)
                else:
                    require(row[:2]==['prior:outside_open',None] and d['reconciled']==['outside_open',None,row[3]]
                            and r['open_prior_competitors'].count(d['reconciled'])==1,'unsupported older outside role removal')
                    r['open_prior_competitors'].remove(d['reconciled'])
                st['recorded_competitors'].remove(row);old.append(row)
            require(len(old)==3 and q['retain_other_anonymous_prior'] in r['open_prior_competitors'],'other unnamed rank role accidentally lost')
            f=st['representative_F_lower']; overlaps=[v for v in st['recorded_competitors'] if f is None or v[3]>=f]
            require(len(overlaps)==q['still_unbounded_or_overlapping'] and not st['global_certified'] and not r['global_certified']
                    and r[KEY] is None and st['strict_recorded_representative'] is None,'unplanned winner or source coverage change')
            st['unbounded_or_overlapping_recorded_competitors']=overlaps
            modifications[t]=(r,st,q|dict(word=w,language='en',target_model=M,documentary_independent_original_source=LONGO,
                                           physical_exact_frozen_source=sf,previous_prior_bound=d,exact_removed_comparison_rows=old,
                                           all_other_modes_unchanged=True))
    require(len(modifications)==2 and len(rows)==(214 if lane=='less' else 145),'unexpected exact lane-specific proof census')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+RANK+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            for t,(r,st,e) in sorted(modifications.items()):
                db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(st),t,M))
                db.execute('insert into '+RANK+' values(?,?,?)',(t,M,canon(e)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),en=len(en),de=len(de),
                exact_removed_comparison_roles=3,rank_tables_updated=len(modifications),new_leaders=0,source_IPM_or_membership_changes=0,
                validation_partition_changed=False,global_certifications=0)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out)
