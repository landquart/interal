#!/usr/bin/env python3
"""Verify the independently screened native proof packs; immutable input/output."""
import argparse, collections, gzip, hashlib, json, os, re, shutil, sqlite3, tempfile
from pathlib import Path
from integrate_national_competitor_evidence import load, proof_rows, prove_source, STATUS
from reconcile_national_formation import canon, digest, require
from apply_exact_prior_exclusion import derive as prior_rank_exclusion, apply_in_transaction
from suspend_stale_owner_excluded_binding import changes as owner_binding_changes, apply as apply_owner_binding
from verify_pinned_national_cache import verify_cache
from prune_exact_wrong_archive_model_links import build_removals, apply_archive_rejections
from integrate_national_competitor_evidence import aligned_source

WRONG='wrong_model_for_exact_dictionary_reading'
def source_row(doc,r,lang):
    require(doc['lang_code']==lang and
            doc['word']==r['word'] and doc['pos']==r['pos'],'source identity mismatch')
    if 'dictionary_sense_slot' in r:
        s=doc['senses'][r['dictionary_sense_slot']]
        require(s.get('id')==r.get('dictionary_sense'),'source id and slot differ')
    else:
        ss=[s for s in doc['senses'] if s.get('id')==r['dictionary_sense']]
        require(r['dictionary_sense'] and len(ss)==1,'sense ID not unique')
        s=ss[0]
    require(s.get('glosses')==r['dictionary_glosses'] and not any(s.get(k) for k in ('form_of','alt_of')),'sense drift')
    et=doc.get('etymology_text') or doc.get('etymology_texts')
    et='\n'.join(et) if isinstance(et,list) else et
    if r['status']==STATUS:
        require(et==r['national_edge'] and
                re.search(r'(?<!\w)'+re.escape(r['base']['word'])+r'(?!\w)',et),'direction evidence drift '+lang+' '+r['word']+' '+repr(et))
        if lang=='de':
            require(re.search(r'kompositum|komposition|zusammengesetzt|bildung|ableitung|fremdpräfix',et,re.I),'not explicit native formation')
    elif r['status']==WRONG:
        require(r['pos']=='noun' and (lang=='de' or r.get('source_locators')) and et,'unverified wrong-model evidence')
        if lang=='de':
            require(et==r['national_edge'],'wrong-model German source text drift')
    else:
        raise ValueError('unsupported nat. review claim')
    return True

def source_check(dictionary,records,lang):
    h=digest(dictionary)
    grouped=collections.defaultdict(list)
    for r in records:
        require(r['language']==lang and r['source']['sha256']==h and r['source']['size']==dictionary.stat().st_size,'input source checksum')
        grouped[r['source']['line']].append(r)
    remaining=set(grouped)
    if not remaining: return h
    with gzip.open(dictionary,'rb') as f:
        for i,b in enumerate(f,1):
            if i not in remaining: continue
            doc=json.loads(b); dh=hashlib.sha256(b.rstrip(b'\r\n')).hexdigest()
            for r in grouped[i]:
                require(r['source']['raw_sha256']==dh,'source digest mismatch')
                source_row(doc,r,lang)
            remaining.remove(i)
            if not remaining: break
    require(not remaining,'source offsets past EOF')
    return h

def proof(c,queue,packet,lane,exclusions):
    orig=collections.defaultdict(list)
    for q in queue:
        orig[q['model'],q['reference']].append(q)
    out={}
    for r in packet:
        l,w,f=r['language'],r['word'],r['family']
        if (f,l,w.casefold()) in exclusions: continue
        if r['status']==STATUS:
            b=r['base']
            m=c.execute("""select m.language,m.family,m.sense_id,i.word,b.model_id,m.payload from membership m
                           join lexical_identity i on m.lexeme_id=i.id join binding b on m.id=b.membership_id where m.id=?""",(b['id'],)).fetchone()
            require(m and tuple(m[:5])==(l,f,b['sense'],b['word'],r['target_model']) and
                    b['model']==r['target_model'],'missing exact active base '+b['id'])
            p=json.loads(m[-1])
            require(hashlib.sha256(m[-1].encode()).hexdigest()==b['membership_payload_sha256'][lane] and
                    p.get('documented_first_component')==b['first_component'] and p.get('gloss')==b['gloss'],
                    'inexact predecessor proof '+b['id'])
        elif l=='de':
            require(r['status']==WRONG,'unsupported model mismatch')
            b=r['verified_indexed_base']
            m=c.execute('select m.sense_id,m.family,m.language,b.model_id,m.payload from membership m join binding b on b.membership_id=m.id where m.id=?',(b['id'],)).fetchone()
            require(m and tuple(m[:4])==(b['sense'],f,l,b['model']) and
                    hashlib.sha256(m[-1].encode()).hexdigest()==b['membership_payload_sha256'][lane] and
                    json.loads(m[-1]).get('documented_first_component')==b['first_component'],'missing model mismatch exact DE witness')
        else:
            require(r['status']==WRONG and len(r.get('published_model_formation',[]))==2,'missing prior model context')
            for t in r['published_model_formation']:
                m=c.execute('select m.sense_id,m.family,m.language,b.model_id,m.payload from membership m join binding b on b.membership_id=m.id where m.id=?',(t['id'],)).fetchone()
                require(m and m[:4]==(t['sense'],f,l,'stage643:model:fund:ru:latin-pivot:fundo') and
                        hashlib.sha256(m[-1].encode()).hexdigest()==t['payload_sha256'] and
                        json.loads(m[-1]).get('documented_first_component')=='-ā-','pinned fundāre witness drift')
        for li in r['exact_competitor_links']:
            if li['projection']!=lane: continue
            if r['status']==STATUS: require(li['model']==r['target_model'],'native edge model mismatch')
            elif l=='ru': require(li['model']=='stage643:model:fund:ru:latin-pivot:fundo','fundāre sense scope mismatch')
            ref=li['reference']; kind=li.get('kind','external')
            if kind=='external':
                require(ref==w+'\t'+r['pos'],'POS or spelling conflict '+str(ref))
                matches=lambda v:any(o.get('word')==w for o in v['possible_origins'])
                edge=ref
            else:
                origin=li['origin']
                require(ref is None and r['status']==WRONG and l=='de' and kind=='prior:newer_open'
                        and origin['word']==w and origin['origin_model']==li['model'] and type(origin['ordinal']) is int,
                        'inexact prior-ordinal witness')
                matches=lambda v:origin in v['possible_origins']
                edge='prior:'+canon({'kind':kind,'origin':origin})
            q=[v for v in orig[li['model'],ref] if v['kind']==kind and v['family']==f and
                v['language']==l and matches(v)]
            require(len(q)==1,'ambiguous or missing exact queue edge '+str(ref))
            loc=r['source']; sid=r.get('dictionary_sense') or f"{loc['sha256']}:{loc['line']}:{r['dictionary_sense_slot']}"
            k=li['model'],edge,sid
            require(k not in out,'duplicate exact evidence link')
            out[k]=r|{'verified_queue_link':q[0], 'admitted':False, 'frequency_changed':False,
                      'other_senses_excluded_or_decided':False}
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True,help='directory with national and pos')
    p.add_argument('--de-dump',type=Path,required=True)
    p.add_argument('--ru-dump',type=Path,required=True)
    p.add_argument('--exclusions',type=Path,nargs='+',required=True)
    p.add_argument('--packet-dir',type=Path,required=True)
    p.add_argument('--few-pages',type=Path,required=True)
    p.add_argument('--expanded',action='store_true')
    p.add_argument('--en-dump',type=Path)
    p.add_argument('--extra-en',type=Path,nargs='*',default=[])
    p.add_argument('--tag',default=None)
    p.add_argument('--extra-native',type=Path,nargs='*',default=[])
    p.add_argument('--cache-directory',type=Path)
    p.add_argument('--cache-sha',nargs=3,metavar=('EN_SHA','DE_SHA','RU_SHA'))
    p.add_argument('--apply-prior-exclusion',action='store_true')
    p.add_argument('--owner-binding-audit',type=Path)
    p.add_argument('--owner-audit-sha')
    p.add_argument('--archive-proof',type=Path)
    p.add_argument('--archive-proof-sha')
    p.add_argument('--et11-archive',type=Path)
    p.add_argument('--archive-source-html',type=Path)
    p.add_argument('--keep',type=Path,help='optional output directory for complete SQLite copies')
    p.add_argument('--replay',action='store_true',help='check hashes of existing primary outputs; sequential disposable copies')
    a=p.parse_args()
    roots=[a.packet_dir/'reviewed-de-ru.jsonl',a.packet_dir/'reviewed-ru-wrong.jsonl']
    if a.expanded:
        roots.extend(a.packet_dir/name for name in ('reviewed-de-direct.jsonl','reviewed-de-wrong.jsonl'))
    roots.extend(a.extra_native)
    packets=[r for p in roots for r in load(p)]
    cache_lock=dict(zip(('en','de','ru'),a.cache_sha or []))
    cached={}
    def verify(l, f, rows, validator):
        if a.cache_directory:
            require(l in cache_lock,'pinned cache hash required')
            cached[l]=verify_cache(a.cache_directory/f'{l}-physical-rows.jsonl.gz',cache_lock[l],rows,l,validator)
            return cached[l]['source_sha256']
        return prove_source(f,rows) if l=='en' else source_check(f,rows,l)
    h={l:verify(l,d,[r for r in packets if r['language']==l],lambda doc,r,l=l:source_row(doc,r,l))
       for l,d in [('de',a.de_dump),('ru',a.ru_dump)]}
    en_other=[]
    if a.expanded:
        require(a.en_dump is not None,'--en-dump required for expanded')
        en_path=a.packet_dir/'reviewed-en-other.jsonl'
        used=[en_path,*a.extra_en]
        en_other=[r for p in used for r in load(p)]
        h['en']=verify('en',a.en_dump,en_other,aligned_source)
        roots.extend(used)
    exclusions={(q['family'],q['language'],q['word'].casefold()) for f in a.exclusions for q in load(f)}
    history_path=a.packet_dir/'few-fin-val-source-review.json'
    history=json.loads(history_path.read_text())
    for _,proof_record in sorted(history['source_receipts'].items()):
        path=a.few_pages/proof_record['url'].rsplit('/',1)[1]
        require(digest(path)==proof_record['sha256'],'FEW scan checksum')
    history_model={'4210':('en','refine','FINIS'),'4217':('en','refinement','FINIS'),
                   '4225':('de','Raffinerie','FINIS'),'12356':('en','valuation','VALERE')}
    owner_guard=None
    if a.owner_binding_audit:
        gsha=digest(a.owner_binding_audit)
        require(gsha==a.owner_audit_sha,'pinned exact owner scope audit required')
        owner_guard=json.loads(a.owner_binding_audit.read_text())
        require(owner_guard.get('current_owner_store_no_positive_supersession_verified') is True
                and owner_guard['scope']=='et11:membership:1127'
                and owner_guard['owner_source_sha256']=='f879ee6b5b8aaf402a18cf26460bf46e3677a2dfd84b5bab78017a460cb273bf'
                and owner_guard['decision']['decision']=='excluded'
                and owner_guard['decision']['authority']=='owner_explicit','exact owner scope not verified')
    for lane in ['less','cond']:
        removals=build_removals(a.et11_archive,a.archive_proof,a.archive_proof_sha,
                               a.archive_source_html,lane) if a.archive_proof else {}
        predecessor=a.root/'national'/'first-cycle'/lane/'index.sqlite'
        q=a.root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
        with sqlite3.connect(predecessor.resolve().as_uri()+'?mode=ro',uri=True) as db:
            raw=list(load(q))
            rank_diff=prior_rank_exclusion(db) if a.apply_prior_exclusion else {}
            owner_diff=owner_binding_changes(db,owner_guard,lane) if owner_guard else None
            rows=proof(db,raw,packets,lane,exclusions)
            english=proof_rows(db,en_other,raw,lane,exclusions)
            require(not (rows.keys() & english.keys()),'secondary proof collisions')
            rows.update(english)
            history_rows={}
            for finding in history['findings']:
                for scope in finding['scopes']:
                    lang,word,head=history_model[scope.split(':')[-1]]
                    item=db.execute('select payload from stage643_national_residual_reconciliation where id=?',(scope,)).fetchone()
                    j=json.loads(item[0]) if item else {}
                    require(j.get('language')==lang and j.get('word')==word and j.get('locked') is True
                            and j.get('status')=='historical_alternatives_not_resolved' and finding['head']==head,
                            'FEW archive scope not exact')
                    history_rows[scope]={'language':lang,'word':word,
                        'dictionary_receipt_sha256':digest(history_path),'finding':finding,
                        'previous_preference':j['preferred'],'historical_models_preserved':j['models'],
                        'admission_or_binding_change':False,'decisive_for_all_alternatives':False}
            require(len(history_rows)==4,'missing exact reviewed historical scope')
        receipt_path=a.packet_dir/f'{a.tag or ("expanded" if a.expanded else "supplement")}-{lane}.json'
        counts=collections.Counter((v['language'],v['status']) for v in rows.values())
        with tempfile.TemporaryDirectory(dir=a.root) as d:
            dst=Path(d)/'index.sqlite'
            shutil.copyfile(predecessor,dst)
            with sqlite3.connect(dst) as c:
                c.execute('begin immediate')
                c.executemany('insert into stage643_national_competitor_evidence values(?,?,?,?)',
                            [(*k,canon(rows[k])) for k in sorted(rows)])
                c.execute('create table stage643_national_history_evidence(id text primary key,payload text not null) without rowid')
                c.executemany('insert into stage643_national_history_evidence values(?,?)',
                              [(k,canon(v)) for k,v in sorted(history_rows.items())])
                if rank_diff: apply_in_transaction(c,rank_diff)
                c.commit()
                if owner_diff: apply_owner_binding(c,owner_diff,gsha)
                archive_changes=apply_archive_rejections(c,removals) if removals else []
                require(c.execute('pragma quick_check').fetchall()==[('ok',)],'invalid output')
            result={'source_sha256':h,'input_sha256':digest(predecessor),'output_sha256':digest(dst),
                    'packet_sha256':{p.name:digest(p) for p in [*roots,history_path]},'queue_sha256':digest(q),
                    'historical_reviewed_scopes':len(history_rows),
                    'links':{l:{s:v for (ll,s),v in sorted(counts.items()) if l==ll} for l in ['en','de','ru'] if any(ll==l for ll,_ in counts)},
                    'memberships_changed':0,'ranks_changed':len(rank_diff),'frequencies_changed':0}
            if cached: result['pinned_documentary_cache']=cached
            if archive_changes:
                result['exact_archive_pruning']=archive_changes
                result['et11_zip_sha256']=digest(a.et11_archive)
                result['archive_proof_sha256']=digest(a.archive_proof)
            if owner_diff:
                result['suspended_exact_owner_scope']='et11:membership:1127'
                result['owner_binding_audit_sha256']=gsha
                result['active_bindings_delta']=-1
                result['rank_update_for_owner_scope']=2
            if rank_diff:
                result['exact_prior_exclusion_scope']='et11:membership:822'
                result['new_recorded_representatives']={t:sum(not v['previous_status'].startswith('unique_') and v['pool']['strict_recorded_representative'] is not None
                    for (tab,_),v in rank_diff.items() if tab==t) for t in ('stage643_model_rank','stage643_working_rank')}
            if a.replay:
                require(json.loads(receipt_path.read_text())==result,'supplement replay drift '+lane)
            else:
                receipt_path.write_text(canon(result)+'\n')
            if a.keep:
                a.keep.mkdir(parents=True,exist_ok=True)
                output=a.keep/f'{lane}.sqlite'
                require(not output.exists(),'output exists')
                os.replace(dst,output)

if __name__=='__main__': main()
