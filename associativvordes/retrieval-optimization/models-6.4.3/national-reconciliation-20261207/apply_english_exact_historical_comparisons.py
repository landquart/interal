#!/usr/bin/env python3
"""Replay physically anchored GNUGCIDE and other exact English etymological evidence."""
import argparse,base64,collections,html,json,os,re,shutil,sqlite3,tarfile,tempfile
from pathlib import Path
from apply_indexed_national_morphology_clusters import CACHES,en_sense,read_url,same_content
from apply_national_historical_scope_repair import KEY,RANKS
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import Parse,sha
from verify_pinned_national_cache import verify_cache

BASE={'less':'3deac05cdab3b6672c7342670836e3e87fafd7202d88e092cc24d1d08710e7c1',
      'cond':'9e26eccace436dd2b80616a535f837e90ecbe2a79316d35fa9e9112382602f3d'}
CIDE='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
PROOF=('reviewed-english-v28-primary-historical-external-competitor-proof.jsonl','fa9f818b6e07e3afbd9ab4bdd8d032e3559f1871dd3247c332d86c10fcdd0e84')
FOLLOW=('reviewed-english-v29-primary-historical-external-followup.jsonl','0a070704faaf67ed4a9669c47dc77f0b918040cfe44de5874430f1076bffb71e')
CONFLICT=('en-v29-gcide-historical-root-relative-disagreements.jsonl','43cf633fea6811514f6a534ebbf6ebd5e058da8bfc87ece3fee094460a28b336')
HOLDS='stage643_v30_english_attested_first_event_conflicts'
NEG=('en-v28-historical-external-wrong-model-roles.jsonl','6004d71989a37155ef7b8eb4265ec6195ce7b45b9ce9de4c350ccebb6c2bd13e')
MAN=('en-primary-extra-source-pin-manifest.json','b9c245361318451432884875b01ab15840cf298022b0b9d1632084e6600a48b4')
TABLE='stage643_v30_english_primary_exact_historical_word_roles'
RANK='stage643_v30_english_historical_model_rank_scope_exclusions'
def gctxt(b):return ' '.join(html.unescape(re.sub(rb'<[^>]*>',b' ',b).decode('iso8859-1')).split())
def source_gcide(path,refs):
    require(digest(path)==CIDE,'GNU original archive SHA drift')
    want=collections.defaultdict(dict)
    for r in refs:
        key=r['offset']; m=r['member']
        require(r['source_sha256']==CIDE and re.fullmatch(r'gcide-0\.54/CIDE\.[A-Z]',m),'wrong physical original edition')
        require(key not in want[m] or want[m][key]==r,'conflicting dictionary record claim')
        want[m][key]=r
    seen={}
    with tarfile.open(path,'r:xz') as ar:
        for f in ar:
            if f.name not in want:continue
            data=ar.extractfile(f).read(); ms=list(re.finditer(rb'<ent>(.*?)</ent>',data,re.S|re.I))
            for i,h in enumerate(ms):
                off=h.start();r=want[f.name].get(off)
                if r is None:continue
                raw=data[off:ms[i+1].start() if i+1<len(ms) else len(data)]
                p=re.search(rb'<pos>(.*?)</pos>',raw,re.S|re.I); e=re.search(rb'<ety>(.*?)</ety>',raw,re.S|re.I)
                require(sha(raw)==r['raw_sha256'] and gctxt(h[1])==r['printed_head'] and p and gctxt(p[1])==r['printed_pos']
                        and (gctxt(e[1]) if e else '')==r['ety'],'GCIDE byte interval or exact etymology drift')
                seen[f.name,off]=r
    require(len(seen)==sum(map(len,want.values())),'missing source block')
    return seen

def replay(home,lane,out,gc):
    h=home/'national'; p=h/'live-v29'/f'{lane}.sqlite'; s=h/'v30-proof'
    require(not out.exists() and digest(p)==BASE[lane],'output or baseline drift')
    def inp(pin):
        x=s/pin[0];require(digest(x)==pin[1],'proof packet SHA drift'); return x
    en=list(load(inp(PROOF)))+list(load(inp(FOLLOW))); conflict=list(load(inp(CONFLICT))); bad=list(load(inp(NEG))); man={v['url']:v for v in json.loads(inp(MAN).read_bytes())}
    gcdata=source_gcide(gc,[v for r in en for v in r['source_GCIDE_origin_rows']]+[v for r in bad for v in r['raw_gcide_proof']]+[v for r in conflict for v in r['exact_GCIDE_entries']])
    def align(d,q):
        s0=en_sense(d,q)
        return s0 is not None and not s0.get('form_of') and not s0.get('alt_of') and (d.get('etymology_text') or '').splitlines()[-1]==q['national_edge']
    verify_cache(h/'sealed-source-cache/en-physical-rows.jsonl.gz',CACHES['en'],en,'en',align)
    raws=s/'en-raw'; refcache={}
    def ext(u):
        a=man[u]
        if 'error' in a:return None
        if u not in refcache:
            x=read_url(raws,u)
            require(x is not None and x[0]==a['sha256'],'original named external source changed: '+u)
            refcache[u]=x
        return dict(url=u,source_sha256=refcache[u][0])
    rows={};changes={};held={}
    cached={v['line']:v for v in load(h/'sealed-source-cache/en-physical-rows.jsonl.gz')}
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def pp(m,t='stage643_model_rank'):
            return db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
        for q in en:
            w,m=q['word'],q['target_model'];b=q['matching_model_membership_witnesses'][lane]
            v=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
            require(v and (v[0],v[1],sha(v[2].encode()),json.loads(v[2])['documented_first_component'])==
                    (b['sense'],m,b['sha256'],b['first_component']), 'exact archived first-component anchor changed')
            ps=pp(m); cc=json.loads(ps)['recorded_competitors']
            prov=[r for u in q['primary_sources'] if (r:=ext(u))]
            require(prov or q['source_GCIDE_origin_rows'],'neither primary reference nor archival edition located')
            for l in q['exact_competitor_links']:
                if l['projection']!=lane:continue
                ref=l['reference']; key=m,ref,q['dictionary_sense']
                require(ref==w+'\t'+q['pos'] and l['model']==m and sha(ps.encode())==l['pool_sha256']
                       and cc[l['rank_ordinal']]==l['row'] and l['row'][:2]==['external',ref] and key not in rows,'external scoped rank match drift')
                rows[key]=q|dict(classification='verified_exact_historical_donor_for_single_documentary_reading',
                                 verified_primary_sources=prov,frequency_changed=False,membership_admitted=False,
                                 rank_mutated=False,other_readings_remain_open=True)
        for q in conflict:
            w,m=q['word'],q['model'];ref=w+'\t'+q['pos']
            require(not q['rank_mutation_recommended'] and q['source_scope_only'],'uncertainty packet attempted ranking clearance')
            for g in q['frozen_sense_inventory']:
                rr=cached[g['line']]; b=base64.b64decode(rr['raw_base64'],validate=True);z=json.loads(b);v=z['senses'][g['slot']]
                require(sha(b)==g['raw_sha256']==rr['raw_sha256'] and
                        (z['word'],z['lang_code'],z['pos'],v.get('id'),v['glosses'])==(w,'en',q['pos'],g['sense'],g['glosses']),
                        'homographic exact reading source mismatch')
            rs=[l for l in q['exact_rank_records'] if l['lane']==lane]
            require(len(rs)==1,'held scope mixed projections')
            l=rs[0];ps=pp(m);cc=json.loads(ps)['recorded_competitors']
            require(sha(ps.encode())==l['pool_sha256'] and cc[l['rank_ordinal']]==l['row'] and l['row'][:2]==['external',ref],
                    'held exact rank scope drift')
            held[m,ref]=q|dict(language='en',classification=q['status'],other_readings_remain_open=True,external_alternatives_preserved=True)
        for q in bad:
            w,m=q['word'],q['comparison_model']
            require(w in ('locomotion','heliostat') and q['pos']=='noun','unreviewed negative head')
            ds={}
            for r in q['independent_raw_sources']:
                a=raws/r['file']; require(digest(a)==r['sha256'],'original independent source changed')
                o=Parse();o.feed(a.read_text(errors='replace'));ds[r['file']]=' '.join(' '.join(o.body).split())
            if w=='locomotion':
                require('ablative of locus' in ds['locomotion-ahd.html'] and 'MOTION' in ds['locomotion-ahd.html']
                        and 'LOCO-MOTION' in ds['locomotion-king.html'].upper(),'English motion root not independently anchored')
                require(m=='stage643:model:loc:en:latin-pivot:loco' and q['raw_gcide_proof'][0]['ety'].startswith('[L. locus place'),
                        'verb discrimination unavailable')
            else:
                require('tiré du grec statos' in ds['heliostat-acad.html'] and 'from Greek' in ds['stat-ahd.html'] and 'heliostat' in ds['stat-ahd.html']
                        and m=='stage643:model:st:en:latin-pivot:status' and q['raw_gcide_proof'][0]['ety'].startswith('[ Helio- + Gr.'),
                        'Greek second head disputed or not pinned')
                # The contrary extractor etymology is preserved: it denotes
                # adjectival standing, not the Latin status noun of this model.
                z=q['raw_english_record'][0];require(len(z['sense'])==1 and 'Latin status (“stationary”)' in z['ety'],'source conflict hidden')
            for v in q['exact_rank_records']:
                if v['projection']!=lane:continue
                t=v['rank_table']; a=pp(m,t); old=v['exact_rank_row']
                z=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]; r,st=map(json.loads,(z,a))
                require(t in RANKS and sha(a.encode())==v['pool_sha256'] and sha(z.encode())==v['rank_payload_sha256']
                        and old[:2]==['external',w+'\tnoun'] and st['recorded_competitors'][v['rank_ordinal']]==old
                        and r['open_external_competitors'].count(old[1:3])==1 and (t,m) not in changes,
                        'inexact old rank scope'
                )
                st['recorded_competitors'].remove(old);r['open_external_competitors'].remove(old[1:3])
                floor=st['representative_F_lower']; over=[x for x in st['recorded_competitors'] if floor is None or x[3]>=floor]
                op=[x for x in st['unbounded_or_overlapping_recorded_competitors'] if x!=old]
                require(over==op and not st['global_certified'] and r[KEY]==st['strict_recorded_representative']
                        and (bool(over) or (r[KEY] is not None)),'unexpected representative effect')
                st['unbounded_or_overlapping_recorded_competitors']=over
                changes[t,m]=(r,st,q|dict(removed_exact_rank_link=old,representative_unchanged=True,source_gcide_archive_sha256=CIDE,
                                         untyped_candidates_unmodified=True,documentary_counterevidence_preserved=True))
    require(len(rows)==53 and len(changes)==4 and len(held)==10,'unanticipated proof count')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+HOLDS+'(model text,reference text,payload text not null,primary key (model,reference)) without rowid')
            db.executemany('insert into '+HOLDS+' values(?,?,?)',[(*k,canon(held[k])) for k in sorted(held)])
            db.execute('create table '+RANK+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            for (t,m),(r,st,proof) in sorted(changes.items()):
                db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(st),t,m))
                db.execute('insert into '+RANK+' values(?,?,?)',(t,m,canon(proof)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),retained_exact_conflict_scopes=len(held),rank_rows_repaired=len(changes),
                original_gcide_source_blocks=len(gcdata),new_leaders=0,source_IPM_or_membership_changes=0,
                validation_partition_changed=False,global_certifications=0)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out','gcide'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.gcide)
