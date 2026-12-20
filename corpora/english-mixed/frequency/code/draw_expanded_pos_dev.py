#!/usr/bin/env python3
import argparse,collections,heapq,json,re,time
from pathlib import Path
import stage1_build as base
import english_context_patches as rules
from audit_stage5_final import Evidence, key
from draw_pilot import key as dig

LEXICAL={'NOUN','ADJ','VERB'};CAP={'NOUN','ADJ','PROPN'}
WORD=re.compile(r'^[A-Za-z]{3,30}$')
def run(corpus,ann,patch,lexicon,pilot,prior,plan,out):
 cfg=json.loads(plan.read_bytes()); seed=cfg['seed']; n=cfg['quota_per_genre_each']; s2=json.loads((corpus/'clean-manifest.json').read_bytes()); eligible={}
 for genre in base.TARGET:
    known=sorted((r for r in s2['blocks'] if genre in r['genres']),key=lambda r:dig(seed+'-block:'+genre,str(r['block'])))
    if len(known)<8:raise ValueError('missing genre inputs')
    eligible[genre]=set(x['block'] for x in (known if genre=='fiction' else known[:8]))
 source=[b for b in s2['blocks'] if any(b['block'] in q for q in eligible.values())]
 generic={q['document_sha256'] for f in pilot.glob('pilot-*.json') for q in json.loads(f.read_bytes())}
 other={q['opaque_ref'][0] for q in json.loads(prior.read_bytes()).values()}; ev=Evidence(lexicon)
 ranked=collections.defaultdict(list);counts=collections.Counter();name=list(cfg['strata']);look=collections.Counter()
 for b in source:
    ix=b['block'];map_p=collections.defaultdict(list)
    for r in base.zlines(patch/f'patches-{ix:04d}.jsonl.zst'):map_p[r['doc_id'],r['sentence_id']].append(r)
    for d,a in zip(base.zlines(corpus/b['filename']),base.zlines(ann/f'annotations-{ix:04d}.jsonl.zst'),strict=True):
      i=d['id'];g=d['genre'];old=d['original_text_sha256'];body=d['text']; assert i==a['id'] and d['sha256']==a['sha256']
      if ix not in eligible[g] or dig('en-mixed-2026-holdout',i)%5 not in (3,4) or old in generic or i in other or len(body)<90:continue
      look[g]+=1;pool={};pr={k:dig(seed+':doc:'+k,i) for k in name};wanted={k for k in name if len(ranked[g,k])<80 or -pr[k]>ranked[g,k][0][0]}
      if not wanted:continue
      for s0,raw in enumerate(a['sentences'],1):
       if len(raw)<4 or len(raw)>68:continue
       l,z=raw[0][6],raw[-1][7]
       if not 30<=z-l<=395:continue
       sent=rules.apply_exact_patches(raw,map_p.get((i,s0),[]),doc_id=i,sentence_id=s0)
       for no,t in enumerate(sent):
        surface,lemma,upos,_,m,_,j,end=t
        if not WORD.fullmatch(surface) or 'Foreign=Yes' in m or end-j!=len(surface) or body[j:end]!=surface:continue
        if (no and sent[no-1][7]>j) or (no+1<len(sent) and sent[no+1][6]<end):continue
        q=key(surface)
        opts={pos for pos in LEXICAL if ev.heads.get((q,pos)) or ev.forms.get((q,pos))}
        cat=None
        if 2<=no and surface[0].isupper() and surface[1:].islower() and sent[no-1][0].isalpha() and upos in CAP:cat='medial_caps'
        elif surface.islower() and len(opts)>1 and upos in opts:cat='homograph'
        elif surface.islower() and opts=={upos} and len(q)>4:cat='controls'
        if cat not in wanted:continue
        h=dig(seed+':target:'+cat,i+':'+str(j));prev=pool.get(cat)
        if prev is None or h<prev[0]:pool[cat]=(h,l,z,no,s0,sent,sorted(opts))
      for cat,(_,l,z,no,s0,sent,opts) in pool.items():
        counts[g,cat]+=1;row=[body[l:z],sent,no,s0,l,opts];hp=ranked[g,cat];entry=(-pr[cat],i,row)
        if len(hp)<80:heapq.heappush(hp,entry)
        elif entry[0]>hp[0][0]:heapq.heapreplace(hp,entry)
 used=set();pack=[[],[],[],[]];pack_order=[];hidden={};freq=collections.Counter();j=0
 for g in sorted(base.TARGET):
   n=(cfg['fiction_quota_per_stratum'] if g=='fiction' else cfg['quota_per_genre_each'])
   for cat in name:
    n0=0
    for _,ident,(text,sent,no,s0,start,opts) in sorted(ranked[g,cat],reverse=True):
       if ident in used:continue
       used.add(ident);j+=1;n0+=1;freq[g,cat]+=1;cid='posx-%03d'%j; w=sent[no];a,b=w[6]-start,w[7]-start;assert text[a:b]==w[0]
       shown={'case':cid,'text':text,'relative_target':[a,b],'surface':w[0],'genre':g}
       pack_order.append((dig(seed+':pack',cid),shown));hidden[cid]={'doc_id':ident,'sentence_index':s0,'relative_target':[a,b],'span_origin':start,'genre':g,'stratum':cat,'target_index':no,'base_sentence':sent,'possible_lexical_pos':opts}
       if n0>=n:break
    if n0!=n:raise ValueError('not enough distinct positions for '+str((g,cat,n0)))
 assert len(used)==len(hidden)==cfg['independent_documents']
 for n0,(_,f) in enumerate(sorted(pack_order)):pack[n0%len(pack)].append(f)
 out.mkdir(exist_ok=True,parents=True); packets=[]
 for n0,rs in enumerate(pack,1):
    u=out/f'expanded-pos-{n0}.json';base.put_json(u,sorted(rs,key=lambda r:r['case']));packets.append([u.name,base.strong(u),len(rs)])
 q=out/'positions-private.json';base.put_json(q,hidden)
 z={'plan_sha256':base.strong(plan),'corpus_sha256':base.strong(corpus/'clean-manifest.json'),'selects_no_stage7_or_prior_targeted_development_folds':True,'generic_pilot_and_prior_supplement_document_exclusion':True,
    'independent_source_documents':len(used),'reviews_blind_of_predictions':True,'criteria_fixed_before_model_inference':True,'selected_blocks':len(source),'scanned_eligible_documents_by_genre':dict(look),'bound_private_locator_sha256':base.strong(q),
    'packets':packets,'selected_by_genre_and_stratum':[[*keys,v] for keys,v in sorted(freq.items())]}
 base.put_json(out/'selection-lock.json',z);print(base.dump(z),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('corpus','ann','patch','lexicon','pilot','prior','plan','out'):p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();run(x.corpus,x.ann,x.patch,x.lexicon,x.pilot,x.prior,x.plan,x.out)
