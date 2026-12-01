#!/usr/bin/env python3
"""Complete source-structural path audit, independent of archived labels.
Exact compositional evidence is not an inferred Interal root, sense or membership.
All unsupported edges and candidates remain in the original full graph/worklist.
"""
import collections, hashlib, json, os, sqlite3, time, unicodedata
from full_carriers import R,O,sha,check,save,canon
LANGS={'en','de','fr','es','it','ru'}
def nfc(s):return unicodedata.normalize('NFC',s)
def form_test(kind,child,parents):
    # Full native forms only. A single explicit affix marker is grammar of the source,
    # not a guessed stem or an ending removed from an ordinary lexeme.
    cl,cw=child;cw=nfc(cw);ps=[(i,l,nfc(w)) for i,l,w in parents]
    if kind in ('bor','inh') and len(ps)==1 and ps[0][2]==cw and cw:
        return 'exact_transport'
    if kind not in ('der(s)','der(p)') or len(ps)!=2 or not all(l==cl for _,l,_ in ps):return None
    a,b=ps[0][2],ps[1][2]
    if kind=='der(s)' and b.startswith('-') and b.count('-')==1 and a and not a.startswith('-') and not a.endswith('-') and len(b)>1 and a+b[1:]==cw:return 'explicit_exact_suffix_composition'
    if kind=='der(p)' and a.endswith('-') and a.count('-')==1 and b and not b.startswith('-') and not b.endswith('-') and len(a)>1 and a[:-1]+b==cw:return 'explicit_exact_prefix_composition'
    return None

def controls():
    tests=[('der(s)',('en','writing'),[(1,'en','writ'),(2,'en','-ing')],'explicit_exact_suffix_composition'),('der(s)',('en','writing'),[(1,'en','write'),(2,'en','-ing')],None),('der(p)',('en','unfair'),[(1,'en','un-'),(2,'en','fair')],'explicit_exact_prefix_composition'),('der(p)',('en','unfair'),[(1,'en','un'),(2,'en','fair')],None),('cog',('en','word'),[(1,'en','word')],None),('bor',('en','word'),[(1,'fr','word')],'exact_transport'),('inh',('en','word'),[(1,'de','ward')],None),('der',('en','word'),[(1,'en','word')],None),('der(s)',('en','wordless'),[(1,'en','word'),(2,'de','-less')],None),('der(s)',('en','wordless'),[(1,'en','word'),(2,'en','-less'),(3,'en','-x')],None)]
    for k,c,p,r in tests:check(form_test(k,c,p)==r,'composition control')
    return len(tests)
def main():
    start=time.monotonic();n_test=controls();src=O/'relation/relation-context.sqlite';pin=json.loads((O/'relation-formation-receipt.json').read_text())
    # Relation receipt has a nested report; use the independently recorded worklist lock.
    expected=json.loads((O/'worklist-receipt.json').read_text())['input_sha256']['rel'];check(sha(src)==expected,'relation pin')
    native=O/'native100/native.sqlite';cat=O/'experimental-index.sqlite';check(sha(cat)==json.loads((O/'owner-decisions.json').read_text())['catalog_sha256_after'],'catalog lock')
    s=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);n=sqlite3.connect(native.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c=sqlite3.connect(cat.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    target=O/'transparent-source-paths.sqlite';tmp=target.with_suffix('.partial');check(not target.exists(),'preserve completed checkpoint');resuming=tmp.exists()
    d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL');d.execute('pragma cache_size=-32768')
    d.executescript('''create table if not exists explicit_edge(line integer primary key,kind text,child text,child_language text,child_form text,parent_slots text,state text,raw_sha256 text);
    create table if not exists path(anchor text,native_id text,language text,proof_steps text,first_formation_options text,transport_only_possible integer,primary key(anchor,native_id)) without rowid;
    create table if not exists anchor_audit(anchor text primary key,source_candidates integer,proved_source_paths integer,self_candidates integer,remaining_unresolved integer) without rowid;
    create table if not exists meta(key text primary key,value text);''')
    parents=collections.defaultdict(list)
    for line,slot,p,l,w in s.execute('select p.line,p.slot,p.parent,n.language,n.form from relation_parent p join native_value n on n.id=p.parent order by p.line,p.slot'):
        parents[line].append((p,l,w))
    good={};stats=collections.Counter();bylang=collections.Counter();edge_counts=collections.Counter()
    with d:
        for line,k,cid,l,w,h in s.execute('select r.line,r.kind,r.child,v.language,v.form,r.raw_sha256 from relation r join native_value v on v.id=r.child order by r.line'):
            ps=parents[line];flag=form_test(k,(l,w),ps)
            if flag:
                good[line]=(flag,cid,tuple(p for p,_,_ in ps));edge_counts[flag]+=1
                row=(line,k,cid,l,w,canon(ps),flag,h)
                if resuming:check(d.execute('select * from explicit_edge where line=?',(line,)).fetchone()==row,'resume edge mismatch')
                else:d.execute('insert into explicit_edge values (?,?,?,?,?,?,?,?)',row)
        if resuming:
            check(d.execute("select value from meta where key='source_sha256'").fetchone()==(expected,),'resume pin')
            check(d.execute('select count(*) from explicit_edge').fetchone()[0]==len(good),'resume edge count')
        else:
            d.execute('insert into meta values (?,?)',('source_sha256',expected))
            d.execute('insert into meta values (?,?)',('policy','source exact component preservation only; no canonical promotion'))
    print('EXPLICIT_EDGES',dict(edge_counts),flush=True)
    # Group only edges that belong to each actual source anchor. Every retained route
    # must be in the original candidate traversal; no new lexical root is invented.
    finished={r[0] for r in d.execute('select anchor from anchor_audit')};anchors=len(finished)
    prev=d.execute('select coalesce(sum(proved_source_paths),0),coalesce(sum(self_candidates),0),coalesce(sum(remaining_unresolved),0) from anchor_audit').fetchone()
    stats.update(dict(zip(('exact_source_path','self','no_exact_proof_path'),prev)))
    bylang.update(dict(d.execute('select language,count(*) from path group by language')))
    print('RESUME',anchors,flush=True)
    for a, in n.execute('select anchor from completed order by anchor'):
        if a in finished:continue
        adj=collections.defaultdict(list)
        for line,p in s.execute('select line,parent from anchor_relation where anchor=? order by line,parent',(a,)):
            if line in good:
                flag,ch,ps=good[line];check(p in ps,'explicit parent absent from raw relation');adj[p].append((line,ch,flag))
        paths={a:None};q=collections.deque([a]);first=collections.defaultdict(set);states={(a,None)};sq=collections.deque([(a,None)])
        while q:
            p=q.popleft()
            for ln,ch,flag in adj.get(p,()):
                if ch not in paths:paths[ch]=(p,ln);q.append(ch)
        # Preserve *all* distinct first formation events, including cycles. Transport
        # does not create a derivational model. No first-event count cutoff.
        while sq:
            p,event=sq.popleft()
            for ln,ch,flag in adj.get(p,()):
                ev=event if event is not None or flag=='exact_transport' else (ln,p)
                if (ch,ev) not in states:states.add((ch,ev));sq.append((ch,ev))
        for x,e in states:
            if e is not None:first[x].add(e)
        source_candidates=proved=self_count=0;rows=[]
        for b,l in n.execute('select native_id,language from candidate where anchor=? order by native_id',(a,)):
            source_candidates+=1
            if b==a:self_count+=1;stats['self']+=1;continue
            if b not in paths:stats['no_exact_proof_path']+=1;continue
            v=b;steps=[]
            while v!=a:
                prev,ln=paths[v];steps.append([prev,ln,v]);v=prev
            steps.reverse();opts=sorted(first[b]);rows.append((a,b,l,canon(steps),canon(opts),int((b,None) in states)));proved+=1;bylang[l]+=1;stats['exact_source_path']+=1
        d.executemany('insert into path values (?,?,?,?,?,?)',rows);d.execute('insert into anchor_audit values (?,?,?,?,?)',(a,source_candidates,proved,self_count,source_candidates-proved-self_count))
        anchors+=1
        if anchors%1024==0:d.commit()
        if anchors%50000==0:print('ANCHORS',anchors,dict(stats),flush=True)
    d.commit()
    check(anchors==219619 and sum(stats.values())==910214,'complete graph candidate census')
    # Source-boundary and witness controls, check every emitted path against original raw edges.
    for a,b,steps in d.execute('select anchor,native_id,proof_steps from path order by anchor,native_id'):
        current=a
        for p,ln,ch in json.loads(steps):
            check(current==p and good[ln][1]==ch and p in good[ln][2],'witness continuity');current=ch
        check(current==b,'witness endpoint')
    check(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
    aligned=[]
    for unit,element in c.execute('select unit,element_id from alignment order by unit,element_id'):
        k=unit[2:];aligned.append([unit,element,d.execute('select proved_source_paths from anchor_audit where anchor=?',(k,)).fetchone()[0]])
    registry=sqlite3.connect((O/'registered-origin-routing.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    reg_counts=[]
    for rid, in registry.execute('select distinct root_id from candidate_route order by root_id'):
        a_set={a[2:] for a, in registry.execute('select source_unit from anchor_route where root_id=?',(rid,))};count=sum(d.execute('select proved_source_paths from anchor_audit where anchor=?',(a,)).fetchone()[0] for a in a_set);reg_counts.append([rid,count])
    registry.close();d.close();n.close();s.close();c.close();os.replace(tmp,target)
    receipt={'schema':'stage64-transparent-source-paths/1','source_sha256':expected,'anchors':anchors,'candidate_census':dict(stats),'path_language':dict(sorted(bylang.items())),'explicit_relation_types':dict(edge_counts),'aligned_proposals':aligned,'registered_root_proposals':reg_counts,'controls':n_test,'witnesses_checked':stats['exact_source_path'],'new_canonical_memberships':0,'new_canonical_models':0,'source_path_is_not_normative_proof':True,'non_exact_is_not_deformation':True,'production_changed':False,'seconds':time.monotonic()-start,'bytes':target.stat().st_size,'sha256':sha(target)}
    save(O/'transparent-source-paths-receipt.json',receipt);print(canon(receipt),flush=True)
if __name__=='__main__':main()
