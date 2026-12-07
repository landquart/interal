#!/usr/bin/env python3
"""Join cached national graph edges to exact live comparison and active native base scopes."""
import argparse,base64,collections,json,re,sqlite3
from pathlib import Path
from apply_indexed_national_morphology_clusters import CACHES
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha

def main(home,old,out):
    expected='e3dea72abeba6a61f47037265034f75b4b66bbe8ae6273d1265e8238a1f359be'
    require(digest(old)==expected,'archival transitive graph pin drift')
    h=home/'national'; source=h/'sealed-source-cache'
    caches={}
    for l in ('en','de'):
        p=source/f'{l}-physical-rows.jsonl.gz'
        require(digest(p)==CACHES[l],'national physical row cache drift')
        caches[l]={v['line']:v for v in load(p)}
    work={(r['language'],r['word'],r['lookup_pos']):r for r in load(h/'active-handoff-v26/prioritized-national-worklist.jsonl.gz')}
    acc=collections.defaultdict(list); rejects=collections.Counter(); se=set()
    for lane in ('less','cond'):
        p=h/'live-v26'/f'{lane}.sqlite'
        with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
            base=collections.defaultdict(list)
            for m,language,w,s,x,mp in db.execute('''select b.model_id,m.language,l.word,m.id,m.sense_id,m.payload from binding b
                    join membership m on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.language in ('de','en')'''):
                q=json.loads(mp)
                base[m,w.casefold()].append(dict(word=w,scope=s,sense=x,gloss=q.get('gloss'),sha256=sha(mp.encode())))
            for r in load(old):
                lang,w,pos,m=(r[k] for k in ('language','word','pos','model'))
                k=lang,w,pos
                if k not in work or lang not in caches:continue
                lhs=[q for q in work[k]['links'] if q['lane']==lane and q['model']==m and q['kind']=='external' and
                     q['reference']==w+'\t'+pos and q['status']=='needs_exact_documentary_work']
                if not lhs:continue
                pp=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
                if not pp:continue
                ps=pp[0]; p1=json.loads(ps); pool=p1['recorded_competitors']
                matches=[(i,x) for i,x in enumerate(pool) if x[:2]==['external',w+'\t'+pos]]
                if len(matches)!=1:
                    rejects[(lang,'rank_identity_not_unique')]+=1
                    continue
                rank_ordinal,edge=matches[0]
                for e in r['raw_edges']:
                    ll=e['pinned_line']; a=caches[lang].get(ll)
                    if a is None:
                        rejects[(lang,'historical_locus_different_national_edition')]+=1;continue
                    b=base64.b64decode(a['raw_base64'],validate=True)
                    if e['raw_sha256'] not in (sha(b),sha(b+b'\n'),sha(b+b'\r\n')):
                        rejects[(lang,'historical_locus_different_national_edition')]+=1;continue
                    d=json.loads(b)
                    if sha(b)!=a['raw_sha256'] or (d['lang_code'],d['word'],d['pos'])!=k:
                        rejects[(lang,'cached_source_lexical_identity_drift')]+=1;continue
                    a_lang,parent=e['raw_parent']
                    if a_lang!=lang or e['parent_shortest_hops']!=0 or e['explicit_edge_type']=='non_native_uncertain':
                        rejects[(lang,'non_native_or_transitive_requires_donor_pass')]+=1;continue
                    bs=base[m,parent.casefold()]
                    if not bs:
                        rejects[(lang,'missing_same_model_active_native_base')]+=1;continue
                    for slot in e['available_ordinary_reading_slots']:
                        j=d['senses'][slot]
                        if j.get('form_of') or j.get('alt_of') or not j.get('glosses'):
                            rejects[(lang,'inflection_variant_or_unspecified_reading')]+=1;continue
                        if lang=='en':
                            et=(d.get('etymology_text') or '').rsplit('\n',1)[-1]
                            align=[t for t in d.get('etymology_templates',[]) if t['name'] in ('compound','affix','af','suffix','suf','prefix','pre','ety','etymon')
                                   and t['expansion'].casefold().find(parent.casefold())>=0]
                            if not align:
                                rejects[(lang,'not_literal_native_formative')]+=1;continue
                        else:
                            et=' | '.join(o.get('text','') for o in j.get('etymology_texts',[]))
                            align=[]
                        key=m,w,pos,slot,j.get('id')
                        kid=lane,key
                        if kid in se:continue
                        se.add(kid)
                        acc[key].append(dict(lane=lane,model=m,pool_sha256=sha(ps.encode()),rank_ordinal=rank_ordinal,rank_row=edge,
                            language=lang,family=p1['family'],word=w,pos=pos,source=dict(line=ll,raw_sha256=a['raw_sha256'],
                            sha256=a['source_sha256'],slot=slot),sense_id=j.get('id'),glosses=j['glosses'],literal_etymology=et,
                            literal_templates=align,active_bases=bs,source_graph=e))
    with out.open('w') as f:
        for _,xs in sorted(acc.items(),key=lambda z:repr(z[0])):
            f.write(canon(dict(projections=xs))+'\n')
    print(canon(dict(readings=len(acc),by_language=dict(collections.Counter(x[0]['language'] for x in acc.values())),
                     held={':'.join(k):v for k,v in sorted(rejects.items())},review_queue_sha256=digest(out))))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('home','old','out'):p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args();main(a.home,a.old,a.out)
