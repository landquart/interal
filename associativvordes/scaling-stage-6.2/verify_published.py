#!/usr/bin/env python3
"""Read-only full provenance/integrity audit; never treats source links as linguistic gold."""
import argparse,collections,hashlib,json,math,sqlite3,time,unicodedata
from pathlib import Path
from native_compact import sha,check,canon,ro,PINS
from support_join import nfc,project
from typed_cache import LANGMAP,norm

def run(db,receipt,source_dir,out):
 t=time.monotonic();r=json.loads(receipt.read_text());check(sha(db)==r['databaseSHA256'],'index checksum');d=ro(db)
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
 counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k in r['counts']};check(counts==r['counts'],'table counts')
 for name,pin in PINS.items():check(sha(source_dir/name)==pin,'source '+name)
 # Compare every original native candidate occurrence and relation locator against raw locked bytes.
 byline=collections.defaultdict(list)
 for a,i,l,w,g,ln in d.execute('select * from native_candidate'):byline[ln].append((i,l,w,g))
 checked=0
 with (source_dir/'etymdb_values.csv').open(encoding='utf-8',newline='') as f:
  for ln,line in enumerate(f,1):
   if ln not in byline:continue
   i,l,_,w,*g=line.rstrip('\r\n').split('\t');got=(i,l,w,'\t'.join(g));check(all(v==got for v in byline[ln]),'candidate locator '+str(ln));checked+=len(byline[ln])
 check(checked==counts['native_candidate'],'native occurrences')
 groups={}
 with (source_dir/'etymdb_links_index.csv').open(encoding='utf-8') as f:
  for line in f:
   i,*v=line.rstrip('\r\n').split('\t');groups[i]=set(v)
 edges=collections.defaultdict(list)
 for a,ln,p,c,k,rp in d.execute('select * from native_evidence'):edges[ln].append((p,c,k,rp))
 checkededges=0
 with (source_dir/'etymdb_links_info.csv').open(encoding='utf-8') as f:
  for ln,line in enumerate(f,1):
   if ln not in edges:continue
   k,c,rp=line.rstrip('\r\n').split('\t')
   for p,child,kind,rawpar in edges[ln]:check((child,kind,rawpar)==(c,k,rp) and p in groups.get(rp,{rp}),'native relation locator');checkededges+=1
 check(checkededges==counts['native_evidence'],'edge count')
 native_slots=0;article_count=0;source_forms=collections.Counter();typed_classes=collections.Counter();typed_by_role=collections.defaultdict(collections.Counter)
 for ed in ('ru','de'):
  for line,l,w,p,slots,h,raw in d.execute(f'select line,language,word,pos,sense_slots,raw_sha256,payload from {ed}_article'):
   x=json.loads(raw);check(hashlib.sha256(raw).hexdigest()==h and (x['lang_code'],nfc(x['word']),x.get('pos'),len(x.get('senses',[])))==(l,w,p,slots),'article bytes and identity')
   got=d.execute(f'select slot,glosses,payload from {ed}_reading where line=? order by slot',(line,)).fetchall();check(got==[(i,canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(x.get('senses',[]))],'reading payload');native_slots+=len(got);article_count+=1
  for cl,cw,al,aw,ch,origin in d.execute(f'select c.language,c.word,a.language,a.word,l.channel,c.channel from {ed}_link l join scope_candidate c on c.id=l.candidate join {ed}_article a using(line)'):
   check(cl==al and (nfc(cw)==aw if ch=='exact' else ch=='etymdb_source_transliteration' and cl=='ru' and origin=='etymdb' and project(aw)==nfc(cw)),'dictionary correspondence retrieval');source_forms[ed+':'+ch]+=1
 check(native_slots==counts['ru_reading']+counts['de_reading'],'reading count')
 # Check every typed source relation at its own native link slot, distinguish self hits.
 for se,sl,ed,ln,ch,slot,lang,w,al,aw,h,raw,role in d.execute('''select l.seed_edition,l.seed_line,l.edition,l.line,l.channel,l.source_slot,s.language,s.word,a.language,a.word,a.raw_sha256,a.payload,u.source_role from typed_link l join typed_seed s on (s.edition,s.line)=(l.seed_edition,l.seed_line) join typed_article a on (a.edition,a.line)=(l.edition,l.line) join unit u on u.id='W:'||s.edition||':'||s.line'''):
  check(hashlib.sha256(raw).hexdigest()==h,'typed article bytes');x=json.loads(raw)
  if ch=='same_language_exact_spelling':
   check(slot==-1 and lang==al and norm(w)==norm(aw),'typed spelling scope');status='self_article' if (se,sl)==(ed,ln) else 'same_spelling_identity_unresolved'
  else:
   check(ch=='explicit_language_qualified_etymology_link','typed channel');surface,target=x['etymology_links'][slot];page,sep,frag=target.partition('#');label=frag.strip();m=label.rsplit('(',1);label=m[-1][:-1] if len(m)==2 and label.endswith(')') else label;check(sep and LANGMAP.get(norm(label))==lang and norm(w) in {norm(surface),norm(page)},'typed etymology scope');status='source_link_semantics_unassessed'
  typed_classes[status]+=1;typed_by_role[role][status]+=1
 check(sum(typed_classes.values())==counts['typed_link'],'typed links')
 for cl,cw,al,w1,w2,e,ch,origin in d.execute('select c.language,c.word,o.language,o.lemma1,o.lemma2,l.endpoint,l.channel,c.channel from glemm_link l join glemm_observation o using(source_id,line) join scope_candidate c on c.id=l.candidate'):
  w=w1 if e==1 else w2;check(e in (1,2) and cl==al and (nfc(cw)==w if ch=='exact' else ch=='etymdb_source_transliteration' and cl=='ru' and origin=='etymdb' and project(w)==nfc(cw)),'GLeMM endpoint');source_forms['glemm:'+ch]+=1
 for cl,cw,word,ch,origin in d.execute('select c.language,c.word,a.word,l.channel,c.channel from vasmer_link l join vasmer_article a on a.number=l.article join scope_candidate c on c.id=l.candidate'):
  check(cl=='ru' and (nfc(cw)==word if ch=='exact' else ch=='etymdb_source_transliteration' and origin=='etymdb' and project(word)==nfc(cw)),'Vasmer endpoint');source_forms['vasmer:'+ch]+=1
 check(sum(source_forms.values())==sum(counts[x+'_link'] for x in ('ru','de','glemm','vasmer')),'link totals')
 check(d.execute("select count(*) from review_queue where membership<>'not_assessed' or model_id is not null or representative is not null or canonical_sense_id is not null or A_low is not null or P_low is not null").fetchone()[0]==0,'unproved promotion')
 check(d.execute('select count(*) from scope_candidate c left join review_queue q on c.id=q.candidate where q.candidate is null').fetchone()[0]==0,'lost review queue')
 coverage={l:[n,s] for l,n,s in d.execute('select language,count(*),sum(ru_links+de_links+glemm_links+vasmer_links>0) from review_queue group by language')}
 roles={k:[n,m,s] for k,n,m,s in d.execute('select u.source_role,count(distinct u.id),count(c.id),coalesce(sum(q.ru_links+q.de_links+q.glemm_links+q.vasmer_links>0),0) from unit u left join scope_candidate c on c.unit=u.id left join review_queue q on q.candidate=c.id group by u.source_role')}
 sizes=[n for n, in d.execute('select count(c.id) from unit u left join scope_candidate c on c.unit=u.id group by u.id order by count(c.id)')];check(len(sizes)==counts['unit'],'unit sizes')
 franges=dict(d.execute('select case when F_high=0 then "0" when F_high<15 then "(0,15)" when F_high<35 then "[15,35)" when F_high<75 then "[35,75)" when F_high<100 then "[75,100)" else "100" end b,count(*) from frequency_profile group by b'))
 d.close();result={'schema':'stage62-portable-provenance-audit/1','databaseSHA256':r['databaseSHA256'],'tableCountsVerified':len(counts),'rawNativeCandidateOccurrencesVerified':checked,'rawNativeRelationOccurrencesVerified':checkededges,'rawDictionaryArticlesVerified':article_count,'dictionaryReadingSlotsVerified':native_slots,'retrievalLinksByChannel':dict(source_forms),'typedLinkClasses':dict(typed_classes),'typedLinkClassesByRole':dict(typed_by_role),'coverageByLanguage':coverage,'coverageBySourceRole':roles,'unitSizeDistribution':{'zero':sizes.count(0),'median':sizes[len(sizes)//2],'p95':sizes[math.ceil(.95*len(sizes))-1],'p99':sizes[math.ceil(.99*len(sizes))-1],'max':sizes[-1]},'conditionalFUpperRanges':franges,'newMemberships':0,'independentLinguisticPrecisionRecallF1':None,'scientificAcceptance':False,'wallSeconds':time.monotonic()-t}
 out.write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('db','receipt','source_dir','out')];a=p.parse_args();run(a.db,a.receipt,a.source_dir,a.out)
