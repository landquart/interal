#!/usr/bin/env python3
"""Recover positive exact article locators and distinguish reciprocal noun gender relations.
No inference of sense IPM, no use of held-out material, no changes to source roster or memberships.
The old complete head inventories are used for negative/uniqueness checks; older retrieval
artifacts are used exclusively for positive locators and additional competitors.
"""
import argparse,base64,collections as C,gzip,hashlib,json,sqlite3,zipfile
from pathlib import Path
from full_scan import sha,check,canon,gzwrite,meet,recalc
from resolve_head_ipm import require,POS,PINS as D_PINS
from archive_pos import records_all,archive_rows,scope_pos as old_scope,key
import expanded
PINS={'less':'c5c248460ac57e3800c083f721891b44325757fab201208836f99666de50c8e7','cond':'280689aaece1758ecff248c6aa3e4801487665aeef1aa0d9f7072311ccedec76'}
# Correct pin validated by the previously published receipt.
PINS['cond']='280689aaece1758ecff248c6aa3e4801487665aeef1aa0d9f7072511ccedec76'
TARGET1='1531f8c4eb38666249242577f1ade082cdcc559e9eda27c96c50980bede21fdc'
def normalize(x):return str(x).strip() if x is not None else ''
def lexical(s):return not s.get('alt_of') and not s.get('form_of') and not set(s.get('tags',[]))&{'form-of','alt-of'} and bool(s.get('glosses') or s.get('raw_glosses'))
def digest(b):return hashlib.sha256(b).hexdigest()
def load_raw(folders,wanted):
    by=C.defaultdict(dict); reverse=C.defaultdict(dict); locks=[]
    for folder in folders:
        seen=set()
        for p in sorted(folder.glob('*.zip')):
            with zipfile.ZipFile(p) as z:
                rec=json.loads(z.read('receipt.json'));ed=rec['edition'];pin=rec['source_sha256'];old='target_pin' in rec
                require(ed not in seen and D_PINS[ed]==pin and rec['status']=='complete_edition_scan','edition lock');seen.add(ed)
                require((rec.get('target_pin')==TARGET1 and rec.get('original_pin_match')) if old else (rec.get('target_sha256') in __import__('archive_pos').TARGETS and rec.get('prior_pin_match')),'target lock')
                h=hashlib.sha256();n=last=0
                with z.open('records.jsonl.gz') as gz,gzip.GzipFile(fileobj=gz) as fp:
                    for b in fp:
                        h.update(b);n+=1;x=json.loads(b);l,w=x['language'],x['word'];require(x['edition']==ed and x.get('source_sha256',pin)==pin and last<x['line']<=rec['counts']['lines'],'line lock');last=x['line']
                        raw=base64.b64decode(x['raw_base64'],validate=True);require(digest(raw)==x['raw_sha256'],'record lock');d=json.loads(raw);require((d['lang_code'],d['word'])==(l,w),'head identity')
                        q=dict(edition=ed,source_sha256=pin,raw_sha256=x['raw_sha256'],line=x['line'],word=w,pos=d['pos'],senses=[dict(slot=j,glosses=sorted(set(s.get('glosses',[])+s.get('raw_glosses',[]))),alt=not lexical(s)) for j,s in enumerate(d.get('senses',[]))],etymology_number=d.get('etymology_number'),etymology_present=bool(d.get('etymology_text') or d.get('etymology_texts')),alias=bool(set(d.get('tags',[]))&{'form-of','alt-of'}),forms=d.get('forms',[]))
                        k=(l,key(w));ident=(ed,x['line'],x['raw_sha256'])
                        if k in wanted:by[k][ident]=q
                        for f in q['forms']:
                            form=f.get('form');
                            if not isinstance(form,str) or key(form)==key(w):continue
                            k0=(l,key(form))
                            if k0 in wanted:reverse[k0][ident]=q
                require(n==rec['counts']['records'] and h.hexdigest()==rec['record_output_sha256'],'record census');locks.append(dict(artifact=p.name,artifact_sha256=sha(p),edition=ed,source_sha256=pin,record_output_sha256=h.hexdigest(),target=rec.get('target_sha256',rec.get('target_pin'))))
        require(seen==set(D_PINS) or seen==set(D_PINS)-{'ru'},'edition roster')
    return {k:list(v.values()) for k,v in by.items()},{k:list(v.values()) for k,v in reverse.items()},locks

def valid_head(r,w):return r['word']==w and r['pos'] in POS and not r['alias'] and bool(r['senses']) and all(not s['alt'] and s['glosses'] for s in r['senses'])
def slim(r):return {k:v for k,v in r.items() if k!='forms'}
def locator(p,r):
    """Only a selected and explicitly recorded article, never a compared article."""
    if not valid_head(r,p.get('word')):return None
    pr=p.get('proof') or {};src=p.get('source') or {};src=src if isinstance(src,dict) else {};h=r['raw_sha256'];pin=r['source_sha256'];ln=r['line'];pos=r['pos'];slots={s['slot']:s for s in r['senses']}
    loc=pr.get('exact_authorized_scope_locus')
    if p.get('authority')=='reviewed_exact_recipient_reuse_v1' and isinstance(loc,dict) and p.get('scope')=='et11:membership:'+str(loc.get('source_record_id')) and p.get('lexeme')=='et11:lexeme:'+str(loc.get('source_record_id')) and p.get('sense')=='et11:sense:'+str(loc.get('source_record_id')) and (pr.get('raw_sha256'),pr.get('source_edition_sha256'),pr.get('original_line'),pr.get('source_pos'))==(h,pin,ln,pos):
        # The accepted exact recipient proof names this lexical article. Its POS is
        # explicit even when the editor recorded a range of senses in prose.
        if pr.get('slot') is not None and pr['slot'] not in slots:return None
        if not (pr.get('reason') or pr.get('stated_etymology') or pr.get('source_gloss')):return None
        return dict(kind='accepted_exact_recipient_article',article=slim(r),scope_locus=loc,slot=pr.get('slot'))
    if p.get('authority')!='exact_confirmed_archive_scope':return None
    for e in src.get('target_evidence',[]) if isinstance(src.get('target_evidence'),list) else []:
        if not isinstance(e,dict):continue
        a=e.get('article') or e
        if (a.get('raw_sha256'),a.get('source_sha256'),a.get('line'),a.get('pos'),a.get('word'))!=(h,pin,ln,pos,r['word']):continue
        chosen=e.get('sense_slots') or e.get('slots') or a.get('sense_slots') or []
        if not chosen or any(type(j)!=int or j not in slots for j in chosen):continue
        return dict(kind='accepted_target_evidence_article',article=slim(r),slots=chosen)
    if src.get('raw_sha256')==h and src.get('line')==ln and pin in (src.get('native_edition_sha256'),src.get('source_sha256'),src.get('source_edition_sha256')):
        j=src.get('slot')
        if type(j)==int and j in slots and (normalize(p.get('gloss')) in slots[j]['glosses'] or normalize(src.get('native_gloss')) in slots[j]['glosses']):return dict(kind='accepted_native_sense_slot',article=slim(r),slots=[j])
    return None

def extended_scope(p,rs,archive,positive):
    base=old_scope(p,rs,archive);extra=[q for r in positive if (q:=locator(p,r))];ps={x['article']['pos'] for x in extra}
    if base:ps.add(base['pos'])
    if p.get('pos') in POS:ps.add(p['pos'])
    if len(ps)!=1:return None
    if not extra:return base
    h=sorted({x['article']['raw_sha256'] for x in extra}|set((base or {}).get('matched_records',[])))
    return {**(base or {}),'pos':next(iter(ps)),'gloss':p.get('gloss'),'matched_records':h,'new_exact_article_locators':extra}

def reciprocal(w,head,other):
    """Only explicit reciprocal singular noun counterparts; never adjective gender inflections."""
    if head['pos']!='noun' or other['pos']!='noun' or not valid_head(other,other['word']) or key(other['word'])==key(w):return False
    f=[set(x.get('tags',[])) for x in other['forms'] if isinstance(x.get('form'),str) and key(x['form'])==key(w)]
    g=[set(x.get('tags',[])) for x in head['forms'] if x.get('form')==other['word']]
    return bool(f and g) and (all(t=={'masculine'} for t in f) and all(t=={'feminine'} for t in g) or all(t=={'feminine'} for t in f) and all(t=={'masculine'} for t in g))

def head_gate(l,w,rs,reverse,positive,qs):
    by=C.defaultdict(list)
    for r in rs:by[r['edition']].append(r)
    if set(by)!={l,'en'} or any(len(x)!=1 for x in by.values()):return None,'nonunique_complete_head'
    if any(not valid_head(r,w) or r['etymology_number'] not in (None,1) for r in rs) or len({r['pos'] for r in rs})!=1 or not any(r['etymology_present'] for r in rs):return None,'competing_form_or_head'
    pos=rs[0]['pos'];headhashes={r['raw_sha256'] for r in rs}
    if any(q is None or q['pos']!=pos or not set(q['matched_records'])&headhashes for _,q in qs):return None,'scope_not_linked'
    # Any additional positive competing lexical article blocks the whole bucket.
    if any(not valid_head(r,w) or r['pos']!=pos or r['etymology_number'] not in (None,1) for r in positive):return None,'additional_head_or_form'
    if any(n>1 for n in C.Counter(r['edition'] for r in positive).values()):return None,'additional_same_edition_head'
    hby={r['edition']:r for r in positive if r['raw_sha256'] in headhashes};cleared=[]
    for r in reverse:
        a=hby.get(r['edition'])
        if not a or not reciprocal(w,a,r):return None,'competing_reverse_form'
        cleared.append(dict(head=slim(a),counterpart=slim(r),head_forms=a['forms'],counterpart_forms=r['forms']))
    return cleared,None

def run(args):
    base=args.index;lane=args.lane;check(base,PINS[lane]);c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);cfg={i:json.loads(p)['lock'] for i,p in c.execute('select id,payload from ipm_source')};lex={i:(l,w,json.loads(p)) for i,l,w,p in c.execute('select id,language,word,payload from ipm_lexeme order by id')};groups=C.defaultdict(list);ms=C.defaultdict(list);stats=C.Counter();proofs=[]
    for i,(l,w,v) in lex.items():groups[l,key(w)].append(i)
    for i,s,p in c.execute('select lexeme_id,id,payload from membership order by 1,2'):ms[i].append((s,json.loads(p)))
    rec,locks,rv=records_all([args.complete,args.extra],True);positive,rev,plocks=load_raw([args.positive,args.complete,args.extra],set(groups));ar=archive_rows(args.archive);shared={i for i, in c.execute('select lexeme_id from stage643_shared_head_identity')}
    pos_cache={}
    for i,(l,w,v) in lex.items():
        k=l,key(w);pos_cache[i]=[(s,extended_scope(p,rec.get(k,[]),ar,positive.get(k,[]))) for s,p in ms[i]]
    # Existing POS engine may consume the new exact locator evidence, using the
    # same full-inventory and source reconciliation gates as before.
    expanded.PINS[lane]=PINS[lane]
    old_records=expanded.records_all;old_pos=expanded.scope_pos
    expanded.records_all=lambda folders:(rec,locks+plocks)
    expanded.scope_pos=lambda p,rs,ar0: extended_scope(p,rs,ar0,positive.get((p.get('language'),key(p.get('word',''))),[]))
    tmp=args.out.parent/(args.out.name+'-POS')
    expanded.run(base,args.complete,args.extra,args.archive,args.raw,args.corpes,args.lifcach,tmp,lane)
    expanded.records_all=old_records;expanded.scope_pos=old_pos
    from full_scan import gzread
    posrows={(x['lexeme'],x['source']):x for x in gzread(tmp/'proofs.jsonl.gz') if any(q.get('new_exact_article_locators') for _,q in x['scope_proofs'])}
    # Do not change any shared-head identity group without a group-wide proof.
    for i,(l,w,v) in lex.items():
        k=l,key(w);qs=pos_cache[i]
        if not qs or i in shared or v.get('conflicts') or v.get('sense_IPM_certified'):continue
        if len(groups[k])!=1:stats['multiple_ids_held']+=1;continue
        cleared,why=head_gate(l,w,rec.get(k,[]),rev.get(k,[]),positive.get(k,[]),qs)
        if why:stats[why]+=1;continue
        # Any reverse hit omitted by raw form extraction is a hard blocker.
        if rv.get(k,set())-{(x['edition'],x['line'],x['word'],x['raw_sha256']) for x in rev.get(k,[])}:stats['unexplained_reverse_hit']+=1;continue
        if not cleared and not any(q.get('new_exact_article_locators') for _,q in qs):continue
        for s,lo,hi,pt,p in c.execute('select a.source_id,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.lexeme_id=? order by a.source_id',(i,)):
            if pt is not None or (i,s) in posrows:continue
            o=json.loads(p);rows=o['exact_rows']+o['variant_rows'];require(o['source_sha256']==cfg[s]['sha256'],'source lock')
            if len(rows)!=1 or key(rows[0][1])!=key(w):continue
            z=[rows[0][2]]*2
            try:z=meet([lo,hi],z)
            except ValueError:stats['prior_conflict']+=1;continue
            if z==[lo,hi]:continue
            proofs.append(dict(lexeme=i,word=w,language=l,source=s,source_sha256=cfg[s]['sha256'],prior_IPM=[lo,hi],IPM=z,lexical_point=True,scope_proofs=qs,unique_POS_dictionary_head=rec[k],raw_exact_row=rows[0],reciprocal_noun_counterpart_proofs=cleared,scope='locked_unique_lexical_head_aggregate_not_sense_or_token_context',sense_IPM_certified=False,original_token_level_POS_certified=False,evidence_id=f'stage643-locator-replay:{i}:{s}'));stats['head_points']+=1
    proofs.extend(posrows.values());proofs.sort(key=lambda x:(x['lexeme'],x['source']));require(len({(p['lexeme'],p['source']) for p in proofs})==len(proofs),'duplicate proof');args.out.mkdir(exist_ok=False,parents=True);gzwrite(args.out/'proofs.jsonl.gz',proofs)
    r=dict(input_sha256=sha(base),projection=lane,proofs=len(proofs),points=sum(x['lexical_point'] for x in proofs),proof_sha256=sha(args.out/'proofs.jsonl.gz'),stats=dict(stats),POS_proposals=len(posrows),dictionary_locks=locks+plocks);(args.out/'receipt.json').write_text(canon(r)+'\n');print(canon(r));c.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('index','complete','extra','positive','archive','raw','corpes','lifcach','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--lane',choices=PINS,required=True);run(p.parse_args())
