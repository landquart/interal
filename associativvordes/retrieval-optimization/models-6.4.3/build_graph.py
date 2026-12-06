#!/usr/bin/env python3
"""Build and apply exact first-formation inheritance, never infer from spelling.
Uses the frozen 6.4.2 decisions and six verified article captures. Native suffix
edges require exact archived gloss/POS, unique parent reading, explicit formation,
and no competing historical origin. Existing assignments are never overwritten.
"""
import argparse,collections,gzip,hashlib,json,re,sqlite3,sys,zipfile
from pathlib import Path
from propagate_confirmed_suffix_models import check,canon,digest,dbread,gzrows,write,exact_suffix,LOCKS,BASE_SHA
CACHE_SHA='903025ad6c4126663c007487b19ebbb0ee242d9d063d3c33c1a634f9f9982a5b'
ARCHIVE_SHA='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
INDEX_SHA='0abc979d33abc5fda755842060995c286d425b977ff6c9f7a14973999b11ea42'
QUEUE_SHA='b1e456eaf2bc79728e8e0f5aa5534078215fd3ec4c1cf9a8a205e24dc2e7c258'
HOLD=re.compile(r'\b(possibly|probably|perhaps|forse|potrebbe|posiblemente|quizás|peut-être|probablement|возможно|предположительно|vermutlich|möglicherweise|equivalent to|surface analysis|morphologically|analysable|or from|ou de|o del|oppure)\b',re.I)
EXTERNAL={'bor','bor+','der','der+','inh','inh+','lbor','lbor+','uder','ubor','slbor'}
PATTERNS={'es':r'De (\w+) y el sufijo (-[\w]+)\.?','fr':r'Dérivé de (\w+), avec le suffixe (-[\w]+)\.?','it':r'derivato da (\w+) con il suffisso (-[\w]+)\.?'}
# Actual first-formative review is scoped; previous protected historical disputes
# (including 15 unresolved national records) stay protected.
def native_suffix(a,derive):
    l=a['language'];text=' '.join(a['text']);opts=set()
    if not text or HOLD.search(text):return None
    if any(t['name'] in EXTERNAL and t['args'].get('2') not in {None,l} for t in a['templates']):return None
    if any(t['name']=='ety' and t['args'].get('2') in {':bor',':inh',':lbor',':ubor',':der'} and ':' in t['args'].get('3','') and not t['args']['3'].startswith(l+':') for t in a['templates']):return None
    for t in a['templates']:
        aa=t['args'];
        if t['name']=='ety' and aa.get('2')==':af' and aa.get('1')==l and aa.get('3') and aa.get('4') and not any(aa.get(str(n)) for n in range(5,10)):
            # Accept only literal local words/affixes, not nested historical markup.
            p=aa['3'].split('<')[0];sf=aa['4'].split('<')[0]
            if ':' not in p and not p.startswith('-') and not p.endswith('-') and sf.startswith('-') and not sf.endswith('-') and p!=a['word'] and not any(k.startswith('lang') and v!=l for k,v in aa.items()):opts.add((p,sf))
        for p in (aa.get('2'),aa.get('3')):
            if p and p!=a['word']:
                for kind,sf in derive(t,l,p):
                    if kind=='suffix':opts.add((p,sf))
    if l in PATTERNS:
        m=re.fullmatch(PATTERNS[l],text,re.I)
        if m and any(x[0]==m[1] for x in a['links']):opts.add(m.groups())
    # Reject grammatical suffix labels, homonymous numbered suffixes, and
    # compound/prefix templates with competing first analyses.
    if len(opts)!=1:return None
    p,sf=next(iter(opts))
    if not p.isalpha() or not sf[1:].isalpha():return None
    if any(t['name'] in {'prefix','pre','compound','com+','blend','back-formation','surf','surface analysis'} for t in a['templates']):return None
    return p,sf

def solve(a):
    check(a.base,BASE_SHA);check(a.index,INDEX_SHA);check(a.queue,QUEUE_SHA);check(a.cache,CACHE_SHA);check(a.archive,ARCHIVE_SHA)
    for n,h in LOCKS.items():check(a.source/n,h)
    sys.path.insert(0,str(a.work));from bind_direct_archive_formations import normal,derive
    c=dbread(a.index);b=dbread(a.base);q={r['id']:r for r in gzrows(a.queue)};stats=collections.Counter();edges=collections.defaultdict(list)
    protected={i for i, in c.execute('select id from residual')};eligible={i:r for i,r in q.items() if not r.get('protected',False) and r['authority']!='owner_model_pending' and i not in protected}
    bound={i:dict(id=i,lexeme=lex,sense=s,family=f,language=l,word=w,documented_model=mid,documented_first_component=json.loads(p)['documented_first_component']) for i,lex,s,f,l,w,mid,p in c.execute('select m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id')}
    identities={i:json.loads(p) for i,p in c.execute('select id,payload from intake_identity')};archive={}
    with zipfile.ZipFile(a.archive) as z:
        for r in map(json.loads,z.open('projections/development/source_rows.jsonl')):
            i=r['membership_id'];assert i not in archive;archive[i]=r
    arts=collections.defaultdict(list)
    for x in gzrows(a.cache):arts[x['language'],x['word']].append(x)
    identity={**eligible,**bound};matched={};byword=collections.defaultdict(list)
    for i,r in identity.items():
        row=archive.get(i)
        if not row:continue
        raw=row['raw'];f,l,w=(r[k] for k in ('family','language','word'))
        if (raw['word'],raw['language'])!=(w,l):stats['archival_identity_mismatch_held']+=1;continue
        if raw['family']!=f.split(':')[-1]:continue # no automatic use of reassigned family labels
        g=normal(raw['sense'])
        v=[(d,s) for d in arts[l,w] if d['pos']==raw['pos'] for s in d['slots'] if not s['form_of'] and g and g in {normal(t) for t in s['glosses']}]
        if v:
            matched[i]=v;byword[f,l,w].append(i)
    stats['exact_archive_readings']=len(set(matched)&set(eligible))
    for i,r in sorted(eligible.items()):
        if i not in matched:continue
        if b.execute('select kind from query_metadata where id=?',(r['family'].replace(':family:',':element:'),)).fetchone()!=('root',):continue
        # All nonempty histories attached to the exact reading must independently
        # establish the same local suffix edge, otherwise preserve uncertainty.
        routes=[];fail=False
        for doc,slot in matched[i]:
            if not doc['text']:continue
            v=native_suffix(doc,derive)
            if v is None:fail=True;break
            routes.append((v,doc,slot))
        if fail or len({v for v,_,_ in routes})!=1:continue
        (p,sf)=routes[0][0];parents=byword[r['family'],r['language'],p]
        if len(parents)!=1 or parents[0]==i:continue
        par=parents[0]
        # Source-independent ambiguity guard: two different etymology branches
        # of the parent cannot be joined merely because one archived sense matches.
        parent_arts=[d for d in arts[r['language'],p] if d['pos']==archive[par]['raw']['pos'] and d['text']]
        byedition=collections.defaultdict(set)
        for d in parent_arts:byedition[d['edition']].add(tuple(d['text']))
        if any(len(x)>1 for x in byedition.values()):continue
        edges[i].append(dict(parent=par,kind='exact_archived_native_serial_suffix',suffix=sf,source=[dict(article=doc,slot=slot['slot']) for _,doc,slot in routes],parent_sources=[dict(article=doc,slot=slot['slot']) for doc,slot in matched[par]],archive_row=archive[i]['id'],parent_archive_row=archive[par]['id']))
    # Reuse exact already admitted Spanish source packet. Unlike the prior
    # single-pass implementation, this participates in a fixed-point graph.
    decisions={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-decisions.jsonl.gz')}
    for x in gzrows(a.source/'stage642-intake-followup-memberships.jsonl.gz'):
        i=x['id'];v=eligible.get(i)
        if not v or x['language']!='es':continue
        if i not in identities:raise ValueError('no intake identity')
        keys=('id','family','language','word','lexeme_id','sense_id','pos','decision_id','source_loci','evidence_ids','production')
        if any(x.get(k)!=identities[i].get(k) for k in keys):raise ValueError('intake drift')
    ev={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-evidence.jsonl.gz')}
    for x in gzrows(a.source/'stage642-intake-followup-memberships.jsonl.gz'):
        i=x['id'];v=eligible.get(i)
        if not v or x['language']!='es' or len(x['evidence_ids'])!=1:continue
        d=decisions[x['decision_id']]
        if d['status']!='admitted_experimental' or d['membership_id']!=i or d['evidence_ids']!=x['evidence_ids']:raise ValueError('admission drift')
        e=ev[x['evidence_ids'][0]];r=e['record'];p=r.get('prior_confirmed_specific_correspondence')
        if not p or p['id'] not in identity or p['id'] in protected:continue
        sf=exact_suffix(r,p['word'],v['word']);pr=identity[p['id']]
        if not sf or (pr['family'],pr['language'],pr['word'],pr['lexeme'])!=(v['family'],'es',p['word'],p['lexeme_id']):continue
        if r['source_locus'] not in x['source_loci'] or x['gloss'] not in r['glosses'] or x['pos']!=r['candidate_route']['pos']:raise ValueError('scope drift')
        if b.execute('select kind from query_metadata where id=?',(v['family'].replace(':family:',':element:'),)).fetchone()!=('root',):continue
        edges[i].append(dict(parent=p['id'],kind='exact_admitted_native_serial_suffix',suffix=sf,source=e,parent_sense=p['sense_id'],source_packet_sha256=LOCKS['stage642-intake-followup-evidence.jsonl.gz']))
    stats['graph_targets']=len(edges);new={};rounds=[]
    while True:
        batch={}
        for i,es in sorted(edges.items()):
            if i in bound:continue
            if len({(e['parent'],e['suffix']) for e in es})!=1:continue
            p=es[0]['parent'];pr=bound.get(p)
            if not pr:continue
            r=eligible[i];mid=pr['documented_model'];comp=pr['documented_first_component']
            if not comp or (pr['family'],pr['language'])!=(r['family'],r['language']):raise ValueError('parent model drift')
            if c.execute('select family,language from model where id=?',(mid,)).fetchone()!=(r['family'],r['language']):raise ValueError('model missing')
            ar=b.execute('select lexeme_id,sense_id,family,language,word from archival_diagnostic where id=?',(i,)).fetchone();ix=identities.get(i)
            if ix:s=ix['sense_id'];lex=ix['lexeme_id'];assert (ix['family'],ix['language'],ix['word'])==(r['family'],r['language'],r['word'])
            elif ar:lex,s,f,l,w=ar;assert (f,l,w)==(r['family'],r['language'],r['word'])
            else:raise ValueError('unbound identity')
            if lex!=r['lexeme']:raise ValueError('lexeme drift')
            if any(e.get('parent_sense',pr['sense'])!=pr['sense'] for e in es):continue
            # A resolved parent is itself an attested derived form; never assign
            # an unknown parent or invent a new model from an ending.
            rec=dict(r,scope=i,lexeme=lex,sense=s,documented_model=mid,documented_first_component=comp,authority='exact_same_family_serial_graph',first_component_proven=True,development_only=True,frequency_transferred=False,membership_changed=False,parent_membership_id=p,parent_lexeme_id=pr['lexeme'],parent_sense_id=pr['sense'],later_suffix=es[0]['suffix'],proof_edges=es,frequency_F=None)
            batch[i]=rec
        if not batch:break
        bound.update(batch);new.update(batch);rounds.append(len(batch))
    a.out.mkdir(parents=True,exist_ok=False);write(a.out/'graph-delta.jsonl.gz',[new[i] for i in sorted(new)]);write(a.out/'graph-open.jsonl.gz',[dict(id=i,edges=edges[i]) for i in sorted(set(edges)-set(new))]);
    receipt=dict(source_index_sha256=INDEX_SHA,queue_sha256=QUEUE_SHA,archive_sha256=ARCHIVE_SHA,article_cache_sha256=CACHE_SHA,source_locks=LOCKS,stats=dict(stats),rounds=rounds,new_bindings=len(new),languages=dict(collections.Counter(r['language'] for r in new.values())),delta_sha256=digest(a.out/'graph-delta.jsonl.gz'),unresolved_edges=len(set(edges)-set(new)),membership_changes=0,frequency_transfers=0,protected_changes=0)
    (a.out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','queue','cache','archive','base','source','work','out'):p.add_argument('--'+k,type=Path,required=True)
    solve(p.parse_args())
