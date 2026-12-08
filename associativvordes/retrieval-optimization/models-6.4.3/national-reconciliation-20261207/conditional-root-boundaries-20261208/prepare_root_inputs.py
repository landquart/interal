from pathlib import Path
import gzip,json
B=Path(__file__).parent
full=json.loads((B/'scan2.json').read_text())
rows=[json.loads(s) for s in gzip.open(B.parent/'queue.gz','rt')]
scope={
 'bakwit':('vac','root_recoverable_only_from_prior_etymon',[(34496,'evacuate',1,'Latin ēvacuātus')],'Cebuano-mediated reborrowing of evacuate; the v-c sequence cannot be recovered from bakwit without reverting to the earlier etymon (including b/k substitutions and the remodeled ending). Only the evacuee noun is reviewed.'),
 'evotard':('volu','root_recoverable_only_from_prior_etymon',[(24498,'evolution',9,'Latin ēvolūtiō')],'Evo- clips evolution and drops the l of the relevant root; the reference to evolution in the formation template does not make evo- an undeformed realization of that root.'),
 'thyromental':('ment','separate_homographic_root',[(2792,'mental',0,'Latin mentum (“the chin”)'),(2790,'mental',0,'Latin mēns (“mind”)')],'The exact thyroid-cartilage-to-chin adjective uses mental of Latin mentum (chin), not the separate mental from Latin mēns (mind).'),
 'astronavigate':('nav','navig_is_not_nav',[(81561,'navigate',0,'Latin nāvigātus')],'The directly named head is navigate, from nāvigō. The distinct navig scope may be reviewed only in its own family, not inferred from nav.'),
 'astronavigation':('nav','navig_is_not_nav',[(44671,'navigation',0,'Latin nāvigātiōnem')],'Both recorded astronavigation readings use the named navigation head from nāvigō, not a derivation on a bare modern nav root.'),
 'circumnavigable':('nav','navig_is_not_nav',[(105902,'navigable',0,'from Latin navigabilis')],'The adjective is explicitly formed on navigable, from Latin navigabilis; the exact adjective reading does not have nav as its independent base.'),
 'circumnavigatory':('nav','navig_is_not_nav',[(121744,'circumnavigate',0,'from circum (“about, around”) + nāvigō')],'The underlying verb explicitly retains the whole navig root; the later adjective suffix does not make a branch of the distinct nav family.'),
 'metanavigation':('nav','navig_is_not_nav',[(44671,'navigation',3,'Latin nāvigātiōnem')],'The linked navigation reading concerns a software interface. Even in this exact reading the source head is navigation, not a derivation from nav.')}
out={};a={'children':{},'parents':{}}
for q in rows:
 key=q['census_key']+':'+str(q['source'][2])
 x=full['children'][key]
 if x['word'] not in scope:continue
 family,kind,parents,reason=scope[x['word']]
 assert q['family']=='et11:family:'+family
 aa=[]
 for line,name,slot,quote in parents:
  p=next(y for y in full['parents'][name] if y['line']==line)
  assert quote in p["etymology"] and not (p["senses"][slot].get("alt_of") or p["senses"][slot].get("form_of"))
  records=a['parents'].setdefault(name,[])
  item=next((v for v in records if v['line']==line),None)
  if item is None:
   item={**{k:p[k] for k in ('edition','line','raw_sha256','word','pos')},'senses':[None]*len(p['senses']),'etymology':''}
   records.append(item)
  item['senses'][slot]=p['senses'][slot]
  item['etymology']+='\n'+quote
  aa.append(dict(word=name,line=line,slot=slot,sha256=p['raw_sha256'],quote=quote,glosses=p['senses'][slot]['glosses']))
 clauses=[l for l in x['etymology'].splitlines() if l.startswith(('From ','Borrowed from '))]
 assert len(clauses)==1
 a['children'][key]={k:v for k,v in x.items() if k not in ('templates','etymology')}|{'etymology':clauses[0]}
 if x['word']=='evotard':
  assert any(t['args'].get('alt1')=='evo-' and t['args'].get('2')=='evolution' for t in x['templates'])
  a['children'][key]['explicit_clipping']={'surface':'evo-','lemma':'evolution'}
 out[key]=dict(family=q['family'],reference=q['reference'],source=q['source'],kind=kind,clause=clauses[0],article_anchors=aa,interpretation=reason)
for n,u in [('root-source.json',a),('root-decisions.json',out)]:(B/n).write_text(json.dumps(u,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
