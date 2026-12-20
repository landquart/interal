#!/usr/bin/env python3
"""Stage 1 deterministic screening of existing French data. No lemmatization or frequency counts.
Requirements: Python 3.12, regex and zstandard. Reruns operate on fresh temp outputs.
"""
from pathlib import Path
import os,sys,re,io,json,hashlib,unicodedata as U,collections as C,sqlite3,argparse,tempfile
import zstandard as z,regex
WORD=regex.compile(r"[\p{L}\p{M}]+(?:[’'\-‐‑][\p{L}\p{M}]+)*")
SEED=b'Interal-FR-Mixed-20261220-v1'
G=['news','fiction','speech','discussion','encyclopedia','science_official']; Q=[10**7]*4+[5*10**6]*2
AP=str.maketrans({'’':"'",'‐':'-','‑':'-','ʼ':"'"})
BOILER=re.compile(r"^(?:modifier(?: le code)?|modifier le wikicode|sauter à la navigation|sauter à la recherche|imprimer cette page|afficher le sommaire|se connecter|liens de navigation|votre adresse e-mail ne sera pas publiée|politique de confidentialité|article principal)\s*[:.]?$",re.I)
BADMARK=re.compile(r"(?i)(?:\{\{(?:wikipédia|contenu wikipédia|copié de wikipédia|crédit d.auteurs?[^}]*wikipédia)|(?:texte|article|paragraphe) (?:est |a été )?(?:repris|importé|copié|issu|provi\w*) (?:en (?:tout|partie) )?(?:(?:de|du|d.un article de) )?(?:la |l.)?wikip[ée]dia)")
CODE=re.compile(r"(?i)(?:^\s*(?:#include\s*<|function\s+[\w$]+\s*\(|def\s+\w+\s*\(|<(?:script|style|html)[ >]|\$\{\w+\}|(?:import|from)\s+[a-z_]+(?:\.[a-z_]+)*\s*(?:import|;|$)|(?:var|const|let)\s+[\w$]+\s*=)|(?:</(?:script|style)>|^\s*try\s*\{|^\s*return\s+[\w\d._(]+[;)])|^\s*</(?:div|span|td|tr)>$)")
REQSRC={'mosel_ytc_dialogue':'unverified_ASR','claire/SUMM-RE':'unverified_ASR','cefc/scientext':'document_level_rights_unresolved'}
MIGRATION='https://fr.wikinews.org/wiki/Wikinews:Droit_d%27auteur'
def h(t):return hashlib.sha256(t.encode()).hexdigest()
def b(t):return hashlib.blake2b(t.encode(),digest_size=16).hexdigest()
def hold(d):
 s=d['source']; t=d.get('title') or ''; date=d.get('year'); dgt=d.get('distribution') or ''
 if s in REQSRC:return REQSRC[s]
 if d.get('asr') not in (False,None,0):return 'asr_not_human_verified'
 if re.search(r'(?i)Frantext|opensubtitles|frWaC',s):return 'overlap_by_source'
 if d.get('cefc') and s=='cefc/comere' and 'wiki' in ((d.get('original_id') or '')+' '+t).lower():return 'Wikipedia_talk'
 if date:
  try:
   if not 1990<=int(date)<=2026:return 'outside_period'
  except (ValueError,TypeError):return 'invalid_year'
 if s in ('wikibooks','vikidia','wikiversity','wikivoyage'):
  if re.search(r"(?i)^(?:Wikibooks|Wikilivres|Wikiversité|Wikivoyage|Vikidia|Utilisateur|Discussion|Aide|Catégorie|Projet|Portail|Modèle|Fichier|Spécial)\s*:",t) or re.search(r"(?i)/(?:version imprimable|print version|corrigé|exercices?|quiz|questions?)(?:/|$)",t) or BADMARK.search(d['text']):return 'wiki_non_reference_or_wikipedia_copy_marker'
  if s in ('wikiversity','wikibooks') and re.search(r'(?i)^(?:programmation|algorithmique|initiation à la programmation)|/(?:travaux pratiques|code source)(?:/|$)',t):return 'mostly_code_or_exercise'
 if s=='wikinews' and ('Wikinews:' in t or re.search(r'(?i)(?:wikipédia:|récapitulatif des brèves)',t)):return 'not_news_article'
 if dgt and re.search(r'(?i)no.?redistribution|local.?only|private|unconfirmed|unknown',dgt):return 'unresolved_distribution'
 if not d.get('license'):return 'missing_license'
 return ''
def screen(d):
 s=d['source'];g=d['genre'];t=d.get('text') or '';reason=hold(d); wc=int(d.get('words') or 0)
 if reason:return None,reason,wc
 t=U.normalize('NFC',t.replace('\r\n','\n').replace('\r','\n'))
 lines=[line.strip() for line in t.split('\n') if not BOILER.search(line.strip()) and not CODE.search(line)]
 t=re.sub(r'\n{3,}','\n\n','\n'.join(lines)).strip()
 if not t or '�' in t or re.search(r'(?i)(?:<script\b|\{\|\s*class|<syntaxhighlight\b|\x00)',t):return None,'encoding_or_markup',wc
 if re.search(r'(?i)(?:g[ée]n[ée]r[ée]e? automatiquement par (?:une )?(?:intelligence artificielle|IA|ChatGPT)|traduction automatique (?:par|générée)|machine translation of)',t[:320]):return None,'declared_MT_or_synthetic',wc
 normterms=WORD.findall(t);words=len(normterms)
 if words<3:return None,'too_short',wc
 if words>=30 and (t.count('{')+t.count('}')>max(8,words//18) or (len(re.findall(r'https?://\S+',t))>max(4,words//20))):return None,'code_or_link_directory',wc
 norm=' '.join(s1.casefold().translate(AP) for s1 in normterms)
 if d.get('lang_confidence') is not None and float(d['lang_confidence'])<(.42 if len(normterms)<30 or g=='speech' else .58):return None,'low_recovered_french_confidence',wc
 if s=='wikinews':
  # The Jan 2025 migration terms also allow adaptation of older CC-BY 2.5 contributions.
  d['license_original_label']=d['license'];d['license']='CC BY-SA 4.0 (French Wikinews reuse terms; pre-2 Jan 2025 CC-BY contributions retain attribution)';d['license_evidence']=MIGRATION
 if s=='vikidia':
  d['license_original_label']=d['license'];d['license']='CC BY-SA 3.0 (Vikidia); per-page exceptions apply';d['license_evidence']='https://fr.vikidia.org/wiki/Vikidia:Droit_d%27auteur'
 if s=='cefc/chambers-rostand':d['license_layers']=['CC BY-NC-SA 3.0 (OTA original corpus)','CEFC ORFÉO v1.5 NC-SA packaging'];d['license_evidence']='https://ota.bodleian.ox.ac.uk/repository/xmlui/handle/20.500.12024/2491'
 # Identify a source URL for documents where checkpoint only supplies source paths.
 if not d.get('url') and s.startswith('cefc/'):d['url']='https://hdl.handle.net/11403/cefc-orfeo/v1.5'
 d['text']=t;d['words']=words;d['sha256']=h(t);d['country']=d.get('country') or d.get('region');d['language']='fr';return (d,norm),'',wc
def prepare(src,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(out/'catalog.tmp.sqlite');db.executescript('PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=MEMORY; CREATE TABLE d(seq INTEGER PRIMARY KEY,id TEXT,source TEXT,genre TEXT,orig TEXT,year TEXT,author TEXT,reg TEXT,topic TEXT,subg TEXT,words INTEGER,norm TEXT,hash TEXT,priority INTEGER,rand TEXT);')
 audit=C.defaultdict(C.Counter);revs=C.Counter();ranks=0;dupids=C.Counter();filename=out/'clean.tmp.zst'
 with open(src,'rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr,open(filename,'wb') as fo,z.ZstdCompressor(level=3,write_checksum=True).stream_writer(fo) as wr:
  for i,sline in enumerate(io.TextIOWrapper(rr,encoding='utf8')):
   r=json.loads(sline);sk=r['source'];g=r['genre'];qc=audit[sk];qc['raw_records']+=1;res,reason,old=screen(r);qc['declared_input_words']+=old
   if reason:qc['records:'+reason]+=1;qc['input_words:'+reason]+=old;continue
   d,norm=res;n=d['words'];qc['screened_words']+=n;qc['screened_records']+=1;qc['recount_change']+=n-old
   if n!=old:qc['changed_count_records']+=1
   orig=str(d.get('original_id') or d.get('source_id') or d['id']);author=d.get('author');author=author if isinstance(author,str) else (json.dumps(author,ensure_ascii=False) if author else '');topic=str(d.get('topic') or (d.get('metadata_tags') or {}).get('discipline') or '');reg=d.get('region') or '';yr=str(d.get('year') or '');sub=str(d.get('subgenre') or '');rank=0 if sk.startswith('cefc/') else 2
   sids=d['id']; order=hashlib.sha256(SEED+b'\0'+sids.encode()).hexdigest()[:16]
   db.execute('INSERT INTO d VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ranks,sids,sk,g,orig,yr,author,reg,topic,sub,n,b(norm),d['sha256'],rank,order))
   wr.write((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode());ranks+=1
 db.executescript('CREATE INDEX kid ON d(id);CREATE INDEX knorm ON d(norm);CREATE INDEX ksource ON d(source,orig);CREATE INDEX korder ON d(genre,priority,rand);');db.commit()
 counts=dict(db.execute('SELECT genre,SUM(words) FROM d GROUP BY genre'))
 stats={'input':Path(src).name,'input_sha256':hashlib.file_digest(open(src,'rb'),'sha256').hexdigest(),'strategy':'Surface-screened, raw before dedup/genre balancing/word selection; held records not a final corpus.','screened_genre_words':counts,'screened_rows':ranks,'duplicate_id_occurrences':db.execute('SELECT coalesce(sum(n-1),0) FROM (SELECT count(*) n FROM d GROUP BY id HAVING n>1)').fetchone()[0],'source':audit}
 db.close();filename.replace(out/'clean.zst');(out/'catalog.tmp.sqlite').replace(out/'catalog.sqlite');(out/'screen-statistics.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2));print({k:v for k,v in stats.items() if k!='source'},flush=True)
if __name__=='__main__':prepare(sys.argv[1],sys.argv[2])
