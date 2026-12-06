from pathlib import Path
from decimal import Decimal, ROUND_DOWN
from urllib.parse import urlsplit, parse_qs
from automatic_frequency import canon,digest,dbread,recalc,intersect
import gzip,json,sys
O=Path(__file__).parent
dbpath=Path(sys.argv[1]);out=Path(sys.argv[2]);c=dbread(dbpath)
a=dbread(Path('interal643-work/Interal_6.4_owner_batch_applied/effective-index.sqlite'))
sources={k:json.loads(p)['lock'] for k,p in c.execute("select id,payload from ipm_source where language='it'")}
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
pin='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1'
assert sources[S]['sha256']==pin
ci=json.load(open(O/'bellatrix-demo-corp_info.json'))
assert ci['sizes']['tokencount']=='1909826323' and next(x['id_range'] for x in ci['attributes'] if x['name']=='lemma')==4724603
raw=json.load(open(O/'replay195-selected-original-raw.json'));assert raw['raw_archive_sha256']=='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd' and raw['raw_member_sha256']=='a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138'
assert raw['tokens']==1909826324 and raw['rows']==4724603
contexts=json.load(open(O/'replay195-review-complete-context-queries.json'))
opt=json.load(open(O/'replay195-optional-case-controls.json'))
opt.update(json.load(open(O/'replay195-extra-case-controls.json')))
controls={r['word']:r for f in ('replay195-matched-aggregate-controls.json',) for r in json.load(open(O/f))}
native=json.load(open(O/'replay195-selected-frozen-recipient-loci.json'))
controls.update({w:dict(word=w,original_raw_total=sum(z[-1] for z in raw['literal_rows'][w]),completed_public_control=p['casefold']) for w,p in opt.items()})
lexical_pos={'NOUN':'noun','ADJ':'adj','VER':'verb'}
pagespecial={'natività':'nativita','fatto':'fatto1'}
den=1559249022
def metadata(cql,expected):
 d={k:v for k,v in cql.items() if k!='kwics'}
 p=urlsplit(d['url']);q=parse_qs(p.query)
 assert p.netloc=='bellatrix.sslmit.unibo.it' and p.path=='/bonito/public/run.cgi/view' and q.get('corpname')==['itwac_full'] and q.get('asyn')==['0'] and q.get('q')==['q'+expected]
 assert d['finished']==1 and len(d['response_sha256'])==64
 return d
sha=digest(dbpath);rows=[];holds={}
plan=Path('interal643-work/n55-prep/plan-itwac-195.json.gz'); planpin=digest(plan)
plans={t['lexeme']:t for t in json.load(gzip.open(plan,'rt'))['tasks']}
prior={x['lexeme'] for f in ('replay175-contextual-floors-1.jsonl.gz','replay182-contextual-floors-checked-1.jsonl.gz','replay187-math-contextual-floors-1.jsonl.gz','replay189-math-contextual-floors-checked-1.jsonl.gz','replay191-math-contextual-floors-checked-1.jsonl.gz') for x in map(json.loads,gzip.open(O/f,'rt'))}
for e in contexts:
 if e['lemma']=='natività':
  holds['natività']='only one exact birth occurrence; other candidate is a liturgical celebration calendar reference';continue
 w,n,tag=e['lemma'],e['id'],e['tag']
 if w not in controls:
  holds[w]='not sufficiently exact or less than 0.000001 IPM';continue
 i='et11:lexeme:'+n; scoped='et11:membership:'+n
 assert i not in prior
 if i not in plans:
  holds[w]='no longer proposed in planner 195';continue
 required=plans[i]['strict_crossing_targets']; threshold=required['admitted_pool']['minimum_context_count_for_strict_lower_F']
 ctx=e['context'];q=ctx['q'];count=ctx.get('count',0)
 if count is None or count<max(2,threshold):
  holds[w]=f'context below exact target {threshold} or query incomplete';continue
 forms=None
 if w=='esclamare':
  fn=O/'replay195-esclamare-morph-crosscheck.json'
  forms=json.load(fn.open())
  assert len(forms['forms'])==35 and len(forms['loci'])==45 and {z[1] for z in forms['loci']}==set(forms['forms'])
  assert all(z[2]==w and z[3].startswith('VER:') for z in forms['loci'])
  assert f'[word="{chr(124).join(forms["forms"])}" & lemma="esclamare" & tag="VER:fin"]' in q and q.startswith('[word="[!?]"] ')
  forms.update({'receipt_sha256':digest(fn),'scope':'finite inflections only in explicit direct-speech exclamation or question'})
 else:assert f'word="{w}" & lemma="{w}" & tag="{tag}' in q
 assert 0<count<controls[w]['original_raw_total'] and ctx['kwics'] and all('/'+w+'/'+tag in t[1] for t in ctx['kwics'])
 ctx=metadata(ctx,q); orig=raw['literal_rows'][w]
 lower=[x for x in orig if x[1]==w]
 assert len(lower)==1 and all(x[0]>0 and x[1].casefold()==w for x in orig) and sum(x[2] for x in orig)==controls[w]['original_raw_total']
 if len(orig)!=1 and w not in opt:
  holds[w]='raw case split without exact lowercase original control';continue
 mode=metadata(opt[w]['literal'],f'[lemma="{w}"]') if w in opt else None
 if mode:assert mode['count']==lower[0][2]
 assert count<lower[0][2]
 qc=metadata(controls[w]['completed_public_control'],f'[lemma="(?i){w}"]')
 if qc['count']!=sum(x[2] for x in orig):
  holds[w]='original raw and online corpus count do not match';continue
 exact_recipient_loci=[{'frozen_source_sha256':s['pin'],'loci':[dict(line=x['line'],raw_sha256=x['sha256'],type=x['pos'],senses=[k['slot'] for k in x['senses'] if k['glosses'] and not k['form_of']]) for x in s['found'][w] if x['pos']==lexical_pos[tag] and any(k['glosses'] and not k['form_of'] for k in x['senses'])]} for s in native]
 if not any(z['loci'] for z in exact_recipient_loci):
  holds[w]='no frozen candidate POS locus';continue
 assert c.execute("select id from ipm_lexeme where language='it' and lower(word)=lower(?)",(w,)).fetchall()==[(i,)]
 old=c.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone()
 v=json.loads(old[2])
 ws=c.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.lexeme_id=? order by m.id',(i,)).fetchall()
 if len(ws)!=1 or ws[0][0]!=scoped:
  holds[w]='exact historical active scope alias requires separate proof';continue
 assert not c.execute('select 1 from residual where protected=1 and id=?',(scoped,)).fetchone()
 assert not c.execute('select 1 from owner_model_resolution where scope=?',(scoped,)).fetchone()
 ar=json.loads(a.execute('select payload from archival_diagnostic where id=?',(scoped,)).fetchone()[0])
 assert (ar['lexeme_id'],ar['sense_id'],ar['family_id'],ar['word'])==(i,ws[0][1],ws[0][2],w)
 observed,sp,pay=c.execute('select observed_ipm,state,payload from ipm_spelling where source_id=? and language=? and word=?',(S,'it',w)).fetchone()
 hi=v['IPM'][S][1]
 if v['IPM'][S][0]!=0 or v['conflicts'] or hi!=observed:
  holds[w]='ipm aggregate upper not current source bound, unapproved alias case';continue
 assert c.execute('select ipm_lower,ipm_upper,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,S)).fetchone()==(0,hi,None)
 lo=float((Decimal(count)*1000000/Decimal(den)).quantize(Decimal('.000001'),rounding=ROUND_DOWN))
 if not 0<lo or (hi is not None and not lo<hi):
  holds[w]='positive floor rounded out or equal to upper';continue
 assert abs(float(Decimal(qc['count'])*1000000/den)-observed)<=0.0000005
 ipm=dict(v['IPM']); ipm[S]=[lo,hi]
 F,_=recalc(sources,ipm)
 for _,z in v['legacy_F_constraints']:F=intersect(F,z)
 assert F and F[0]>=old[0]-1e-10 and F[1]<=old[1]+1e-10
 assert F[0]>required['admitted_pool']['maximum_rival_F']
 d={'schema':'stage643-itwac-original-replay195-contextual-floors/1','language':'it','source':S,'source_sha256':pin,'lexeme':i,'lemma':w,
    'evidence_id':'stage643-itwac-original-context-195:'+i,'sense_IPM_certified':False,'lexical_IPM_point_certified':False,'certifies_no_absence':True,
    'source_bound_previous':[0,hi],'proposed_IPM_interval':[lo,hi],'corpus_context':ctx,'completed_corresponding_original_aggregate':qc,
    'fixed_normalization_denominator':den,'original_raw_loci':orig,'case_exact_lowercase_control':mode,'original_approved_spelling_IPM':observed,'spelling_state':sp,'approved_original_source':{k:v for k,v in raw.items() if k!='literal_rows'},
    'official_corpus_token_count':1909826323,'official_corpus_info_sha256':digest(O/'bellatrix-demo-corp_info.json'),
    'reviewed_frozen_recipient_loci':exact_recipient_loci,'editorial_gloss_bridge':e['hypothesis'],
    'independently_verified_inflection_subset':forms,'publisher_original_url':('https://www.treccani.it/vocabolario/'+pagespecial.get(w,w)+'/' if pagespecial.get(w,w)!=':' else 'https://dizionario.internazionale.it/parola/'+w),
    'exact_unchanged_binding':{'scope':scoped,'sense':ws[0][1],'family':ws[0][2],'model':ws[0][3],'archive_locus':ar['locator'],'archive_gloss':ar['gloss']},
    'F_before':list(old[:2]),'F_projected':F,'replay_input_sha256':sha,'rank_plan_sha256':planpin,'rank_strict_thresholds':required}
 rows.append(d)
out.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in sorted(rows,key=lambda a:a['lexeme'])).encode(),mtime=0))
print(digest(out),len(rows),'raise_F',sum(r['F_projected'][0]>r['F_before'][0] for r in rows),'holds',holds)
for r in rows:print(r['lemma'],r['corpus_context']['count'],r['proposed_IPM_interval'],r['F_before'],r['F_projected'])
