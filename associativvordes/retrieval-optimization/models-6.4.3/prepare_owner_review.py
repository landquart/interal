#!/usr/bin/env python3
"""Review exactly the frozen owner-model queue; preserve owner authority and evidence."""
import argparse,hashlib,json
from pathlib import Path
from lxml import etree
from propagate_confirmed_suffix_models import check,dbread,gzrows,write,BASE_SHA,FREQUENCY_SHA,digest,canon
from review_rules import R
INDEX_SHA='5bc6a786b0e88cc0c239f9a58ca6629c7e423a19d46fe403e89c6d9def4da5c1'
QUEUE_SHA='e1a5af2c1aed3e4dac18dac7a30a534d4838beba8c06b67563d1494675c109b1'
LATIN_SHA='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32'
def latin_entries(path):
    check(path,LATIN_SHA);needed={i for v in R.values() for i in v[3]};out={}
    for _,e in etree.iterparse(str(path),recover=True,load_dtd=False,no_network=True,resolve_entities=False,tag='{*}entryFree'):
        i=e.get('id')
        if i in needed:
            text=' '.join(' '.join(e.itertext()).split())
            out[i]=dict(source='Lewis & Short',source_sha256=LATIN_SHA,entry_id=i,head=e.get('key'),text_sha256=hashlib.sha256(text.encode()).hexdigest(),excerpt=text[:1000])
        e.clear()
        while e.getprevious() is not None:del e.getparent()[0]
    if set(out)!=needed:raise ValueError('missing Latin loci '+str(needed-set(out)))
    return out

def prepare(a):
    for p,h in ((a.index,INDEX_SHA),(a.base,BASE_SHA),(a.queue,QUEUE_SHA)):check(p,h)
    c=dbread(a.index);b=dbread(a.base);lat=latin_entries(a.latin);rows=[];seen=set()
    for q in gzrows(a.queue):
        if q['authority']!='owner_model_pending':continue
        i=q['id'];x=b.execute('select * from owner_confirmed_membership where id=?',(i,)).fetchone()
        if not x:raise ValueError('missing exact owner membership')
        _,did,fam,l,w,lex,s,raw=x; p=json.loads(raw);ar=p['archive_membership_id']; key=int(ar.rsplit(':',1)[1]) if ar else 'dandelion'
        if key in seen or key not in R or (fam,l,w,lex)!=(q['family'],q['language'],q['word'],q['lexeme']):raise ValueError('scope identity')
        if ar is None and (w!='dandelion' or p['source_reading']['line']!=243256 or p['source_reading']['slot']!=0):raise ValueError('dandelion locus')
        seen.add(key)
        d=b.execute('select family_id,status,payload from owner_decision where id=?',(did,)).fetchone()
        if not d or d[:2]!=(fam,'eligible'):raise ValueError('owner eligibility')
        proposals=b.execute('select id,status,model_key,payload from owner_model_proposal where membership_id=?',(i,)).fetchall()
        if len(proposals)!=1:raise ValueError('proposal identity')
        suffix,component,chain,entries,urls=R[key];mid=f'stage643:model:{fam.rsplit(":",1)[-1]}:{l}:{suffix}' if suffix else None
        exact=c.execute('select m.id,b.model_id,json_extract(m.payload,\'$.documented_first_component\') from membership m join binding b on m.id=b.membership_id where m.family=? and m.lexeme_id=? and m.sense_id=? and m.language=?',(fam,lex,s,l)).fetchall()
        if len(exact)>1 or (exact and exact[0][1:]!=(mid,component)):raise ValueError('existing exact scope conflict')
        alternative=[] if mid else [dict(model=f'stage643:model:hered:fr:latin-pivot:{stem}',component=comp,preferred=preferred) for stem,comp,preferred in [('hereditare','-itare:denominal_verb',True),('hereditas','-itas',False)]]
        status='existing_binding_alias' if exact else 'documented' if mid else 'reviewed_source_disagreement'
        profile=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone()
        if not profile or profile[:2]!=(l,w):raise ValueError('IPM identity')
        peers=c.execute('select m.id,m.lexeme_id,json_extract(m.payload,\'$.documented_first_component\') from membership m join binding b on m.id=b.membership_id where b.model_id=? order by m.id',(mid,)).fetchall() if mid else []
        rows.append(dict(scope=i,id=i,lexeme=lex,sense=s,family=fam,language=l,word=w,authority='owner_confirmed_exact_model_review',review_status=status,archive_membership_id=ar,owner_decision_id=did,original_owner_membership=p,original_owner_payload_sha256=hashlib.sha256(raw.encode()).hexdigest(),owner_decision=json.loads(d[2]),original_proposal=dict(id=proposals[0][0],status=proposals[0][1],key=proposals[0][2],payload=json.loads(proposals[0][3])),documented_model=mid,documented_first_component=component,first_component_proven=bool(mid),chain=chain,latin_evidence=[lat[e] for e in entries],additional_sources=urls,prior_model_witnesses=[dict(scope=v[0],lexeme=v[1],component=v[2]) for v in peers],alias_target=exact[0][0] if exact else None,alternative_models=alternative,frequency_F=list(profile[2:]),frequency_transferred=False,membership_changed=False,development_only=True,global_certified=False))
    if seen!=set(R) or len(rows)!=39:raise ValueError('queue coverage')
    write(a.out,sorted(rows,key=lambda r:r['scope']));print('reviewed',len(rows),'aliases',sum(bool(r['alias_target']) for r in rows),'conflicts',sum(not r['first_component_proven'] for r in rows),digest(a.out))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','base','queue','latin','out'):p.add_argument('--'+k,type=Path,required=True)
    prepare(p.parse_args())
