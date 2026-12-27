"""Non-normative source/sense review joined to D427; current family decisions are not inferred from absence. Raw source texts are read locally only."""
import argparse,collections,hashlib,json,pathlib,sqlite3,sys,zipfile
from r20_native_lexical import N
from r18_public_native_screen import LANG,PINS,sha
H=pathlib.Path(__file__).parent
# Selected BEFORE corpus queries; distinct donor spellings and distinct targets. These are witness verdicts, not rejections of whole roots.
# Links in the companion note distinguish dictionary-confirmed corrections from follow-up proposals.
CASES=[
('atomus','14619225-n','reuse_existing_family','Ровно физический атом. EN/FR/ES: указанное прилагательное и это значение уже включены в семью method:p28:atom. Новая семья не нужна. FR atome уже имеет подтверждение в нужном значении.'),
('pilus','05254795-n','direct_countercheck','ES/IT pelo и FR poil сами называют волос; derivatum «волосатый» не доказывает отсутствия первичного слова. Значения волоса на теле и волос на голове разделять.'),
('aquila','01613294-n','direct_countercheck','Eaglet, aiglon, aquilotto называют птенца орла. В EN/FR/IT прямые названия орла тоже есть; ES águila засвидетельствовано. Само наличие уменьшительного не даёт три языка без первичного.'),
('autumnus','15236859-n','direct_countercheck','Осенний сезон и относительное прилагательное совпадают по смысловой области. EN/FR/IT прямые названия того же сезона. Нем. Herbst и рус. осень не свидетельствуют об исходном элементе autumn-.'),
('porus','05245906-n','broader_derivative','Нужна пора в коже животного. Porous/poreux/poroso относится также к отверстиям в минералах и материалах. Без привязки к коже не переносить все чтения; прямые названия поры есть в EN/FR/IT.'),
('ūrīna','14855724-n','direct_countercheck','Orinar/uriner/orinare называют выделение мочи, соответствующие существительные называют саму жидкость. В этих языках присутствие деривата не доказывает неполноту первичного представления.'),
('alimentum','07570720-n','direct_countercheck','Alimentar/alimenter/alimentare в значении давать пищу связаны с питанием. Не считать переносное снабжение устройства; Различать предмет-пищу от действия питания и распределить частоту по значениям.'),
('spatium','00028651-n','broader_derivative','Цель — неограниченное пространство, не отдельное место или свободное место между предметами. Пространственное прилагательное не различает эти употребления: нужен контекст.'),
('vōtum','00183505-n','direct_countercheck','Голос, поданный за вариант, и действие голосовать связаны, но голос не тождествен процессу голосования. Развести одну поданную волю, процедуру и итоги голосования по значениям.'),
('vulva','05521636-n','direct_countercheck','EN/ES/FR/IT имеют прямые названия наружных женских половых органов. Прилагательные относятся к той же структуре; автоматически приписать отсутствие первичного слова этим языкам нельзя.'),
('syllaba','06304671-n','direct_countercheck','Глаголы в ES/FR/IT действительно обозначают членение или произнесение по слогам. Они сосуществуют с прямым названием слога; показаний этих трёх языков недостаточно для обыкновенного корня.'),
('caput','09892831-n','donor_not_demonstrated','Капитан военного корабля и должность капитана. Современные опоры имеют капитанскую основу, не голую основу caput «голова». Родство не устраняет обязательность проверить сохранность и нужный смысл; не считать автоматически семейством caput.'),
('verbum','06323612-n','donor_not_demonstrated','Adverbial относится к наречию как части речи, а не к слову вообще. Маршрут идёт через целое adverbium. Направить именно adverbium на отдельную проверку; наличие в нём verbum не даёт первичного «наречие».'),
('faciō','05868954-n','specific_witness_rejected','Цель — составляющая предмета или ситуации. Все три указанные глагольные строки принадлежат значению «разложить многочлен на множители». Этот маршрут к нематематической составляющей не засчитан.'),
('calamus','07601809-n','specific_witness_rejected','Цель — отдельная жевательная конфета. Превращение нагреваемого сахара в карамельную массу не есть получение именно такой конфеты. Этот маршрут не засчитан; допускается отдельное исследование массы.'),
('codex','06667317-n','national_witness_corrected','Цель — свод правил/законов. FR coder в строке R19 не подменяет codifier — засвидетельствованный производный глагол составления свода законов. EN codify допустим именно в правовом значении; отдельной проверке подлежит соответствие исторического элемента.'),
('moneō','04076713-n','broader_derivative','Цель — погребальный склеп. Относительное monumental для памятника вообще не подтверждает значение склепа; не переносить устоявшуюся модель к конкретному погребальному значению без контекста.'),
('opera','07026352-n','direct_countercheck','Цель — музыкальная драма. EN operatic указывает на неё, но английское opera само обозначает этот жанр. Остальные пять языков также имеют прямые названия; они не становятся автоматически шестью частотно подтверждёнными первичными словами.'),
('gubernō','10140314-n','donor_not_demonstrated','Цель — лицо (глава правительства штата), не глагол управлять. Governorship/governatorato относятся к должности. Названия должностного лица с агентным формантом не служат безаффиксальными первичными для глагольного корня; проверить профиль губернатора отдельно.'),
('specio','11420831-n','donor_not_demonstrated','Цель — спектр излучения. Формы относятся к spectrum/spectral, а не к действию смотреть. Не переносить это значение на уже существующую семью spec «смотреть».'),
('sedeō','09428967-n','donor_not_demonstrated','Осадок и осадочный относятся к sedimentum; это не подтверждает эквивалентности осадка самостоятельному «сидеть». Оценивать современную осадочную основу отдельно.'),
('professor','10480730-n','direct_countercheck','Профессор и относящийся к профессорам: прямые названия представлены в шести языках. Это основание проверить первичные слова по частоте и границам понятия, а не готовый гибрид; исп./фр. школьного учителя нельзя целиком засчитать для университетского понятия.'),
('ē','11410625-n','donor_not_demonstrated','Сближение e-/ex- в event и effect не даёт общей основы со значением «последствие». Не считать односложный латинский предлог первичным для этого значения или словом-эквивалентом.'),
('ops','03104594-n','specific_witness_rejected','Цель — материальная копия предмета. Указанный глагольный синсет обозначает подражание поведению/внешности человека. Этот конкретный маршрут отвергнут; глагол изготовления копии требует другого чтения.')]
MATRIX={'atomus': '0b x 0b 0b 0b 0b', 'pilus': '0o x 1s 0b 1b 0o', 'aquila': '1h x 1h 0h 0b 0o', 'autumnus': '0b 0o 0b 0h 0h 1o', 'porus': '0b x 0b x 0b x', 'ūrīna': '3b x 2b 1b 1b 0o', 'alimentum': '0b 0o 0b 0b 1b 3o', 'spatium': '1h x 0h 0h 0h 0o', 'vōtum': '2s 0s 3s 1s 1s 2s', 'vulva': '0b x 1b 0b 0b x', 'syllaba': '0h x 0h 0h 0h 0o', 'caput': '0h 0h 0h 0h 0h 0h', 'verbum': '0h 0h 0h x 0h x', 'faciō': '3s 0o 2s 3s 2s x', 'calamus': '0s x 0s 0s 0s x', 'codex': '0b 1b 0b 0h 0b x', 'moneō': '0s 3s 1s 1s x x', 'opera': '0b 1b 0b 0b 2b 0b', 'gubernō': '0h 0h 0h 0h 1h 0h', 'specio': '0h 2h 1h 0h 0h 0h', 'sedeō': '1h 0o 1h 1h 2h x', 'professor': '1b 2b 0s 0s 2s 1b', 'ē': '1h 5h 2h 1h 2h 9h', 'ops': '0s x 0s 0s 0s 0s'}
LANG_ORDER=("en","de","fr","es","it","ru")
FLAGS={"x":"no_target_slot_in_these_tested_resources","o":"word_for_target_not_evidence_for_candidate_form","b":"candidate_lexical_and_formal_route_not_full_primary","h":"historic_or_nearer_base_check_required_not_an_automatic_correspondence","s":"scope_or_derivative_sense_requires_disambiguation"}
def build(freq_file,output):
 data=(H/'r19-named-donors.json').read_bytes();assert hashlib.sha256(data).hexdigest()=='edad65269c1038cdcb7217fc06a480110f22dc2c25f4d72ce3b7410876823bf8'
 data=json.loads(data)
 assert sha(H/'r18-public-screen.json')==data['r18_json_sha256']
 r18=json.load(open(H/'r18-public-screen.json'));alt=collections.defaultdict(set)
 for typ,attr in [('ordinary','language_rows'),('hybrid_broad','derivative_language_rows')]:
  for rr in r18[typ]:
   for ll,nn in rr[attr].items():alt[rr['target_synset'],rr['derivative_synset'],tuple(rr['english_pointer']),ll].update(nn)
 T=json.load(open(H/'r18-target-lexemes-private.json'));freq=json.load(open(freq_file))
 assert sha(H/'r18-target-lexemes-private.json')==data['r18_private_targets_sha256']
 db=sqlite3.connect('file:'+str(H/'recovered-r17.sqlite')+'?mode=ro',uri=True)
 morph={}
 for l,p in LANG.items():
  p=p+'.derivational.v1.tsv';assert sha(H/p)==PINS[p];morph[l]=[x.split('\t') for x in (H/p).read_text().splitlines()]
 ru=sqlite3.connect('file:'+str(H/'ruwordnet.db')+'?mode=ro',uri=True);assert sha(H/'ruwordnet.db')==PINS['ruwordnet.db']
 out=[];counts=collections.Counter();used={}
 for donor,sy,category,note in CASES:
  rs=[{'screen':typ,**r} for typ in ['ordinary','hybrid'] for r in data[typ] if r['donor_form']==donor and r['donor_language']=='la' and r['target_synset']==sy]
  assert rs,(donor,sy); langs={}
  for l in LANG:
   # Exact source ordinals rather than redistribution of source glosses/lexicon dumps.
   slotcode=MATRIX[donor].split()[LANG_ORDER.index(l)];kind=slotcode[-1];slot=None if kind=='x' else int(slotcode[:-1]);ls=T.get(sy,{}).get(l,[]);assert (slot is None and not ls) or (slot is not None and 0<=slot<len(ls));loc=[]; observed=set()
   for r in rs:
    for field in ('language_paths','derivative_language_paths'):
     if l in r.get(field,{}):
      v=r[field][l];p,w,pp,wp,aff,side=morph[l][v['row']-1];observed.update([p.lower(),w.lower()]);loc.append({'donor_id':r['donor_id'],'source_row':v['row'],'target_synset':sy,'derivative_synset':v['derivative_synset'],'same_parent_listed_as_target':p in T.get(sy,{}).get(l,[]),'other_national_rows_same_semantic_pointer_not_yet_admitted':sorted(alt[sy,v['derivative_synset'],tuple(v['english_pointer']),l]-{v['row']})})
   eq=T.get(sy,{}).get(l,[]); observed.update(x.lower() for x in eq)
   if kind=='x':
    nw,ref,just,dis=N[donor,l];observed.add(nw.lower().replace('́',''));
    if ref.startswith('RuWordNet:'):assert ru.execute('select lemma from sense where id=?',(ref.split(':')[1],)).fetchone()==(nw.upper(),)
   if donor=='codex' and l=='fr':observed.add('codifier')
   saved={w:freq[l+':'+w][0] for w in sorted(observed) if freq.get(l+':'+w)}
   for w,row in saved.items():used[l+':'+w]=row
   langs[l]={'national_target_lexicon_entries':len(eq),'reviewed_target_slot':slot,'reviewed_target_interpretation':FLAGS[kind],'matched_derivative_routes':loc,'frequency_addresses':[l+':'+w for w in saved],'interpretation':'no_absence_inference' if not eq else 'target_lexicon_candidates_not_automatic_primaries'}
   if kind=='x':langs[l]['national_source_recheck']={'lemma':nw,'ref':ref,'reading_review':just,'disposition':dis}
  if donor=='codex':
   alternatives={n for a in langs['fr']['matched_derivative_routes'] for n in a['other_national_rows_same_semantic_pointer_not_yet_admitted']}
   assert 19947 in alternatives and morph['fr'][19946][:4]==['code','codifier','N','V']
   langs['fr']['adjudicated_replacement']={'source_row':19947,'replaces_row':942,'scope':'French legal codification, not message encoding','parent_article':'https://www.dictionnaire-academie.fr/article/A9C2779','rejected_verb_article':'https://dictionnaire-academie.fr/article/A9C2783','confirmed_verb_article':'https://www.dictionnaire-academie.fr/article/A9C2790','chain_status':'national_formation_and_sense_confirmed_not_root_admission'}
  out.append(dict(donor=donor,target=sy,origin_ids=sorted(set(r['donor_id'] for r in rs)),witness_verdict=category,review=note,languages=langs));counts[category]+=1
 assert len(out)==len({r['donor'] for r in out})==len({r['target'] for r in out})==24
 assert set(N)=={(r['donor'],l) for r in out for l,x in r['languages'].items() if x['reviewed_target_slot'] is None}
 c=db.execute('select family,lemma,source,scope,source_ref,lower_ipm from recovery_primary_receipt where family=?',('method:p28:atom',)).fetchall()
 assert len(c)==1 and c[0][1]=='atome' and c[0][-1]>=3
 res={'basis':'R19 + exact WordNet/OMW/OdeNet/RuWordNet target addresses + MorphyNet listed source rows + manual sense review. Purposive pilot; no extrapolated accuracy. All six languages reviewed per case. No absence inferred from missing source entries.','existing_primary_scope_verified':c,'case_count':24,'language_cells':144,'witness_verdict_counts':counts,'rows':out,'frequency_addresses':used,'upper_bound_decisions':{k:{'max_observed_lemma_ipm':max(v for _,v in used[k]['positive_ipm']),'threshold_noun':3,'decision':'these_recorded_sources_cannot_certify_the_primary_noun_even_at_100_percent_target_sense','other_sources_or_alternative_lexemes':'not_rejected'} for k in ('en:aliment','en:adverb','fr:adverbe') if k in used and len(used[k]['positive_ipm'])>0 and max(v for _,v in used[k]['positive_ipm'])<3},'frequency_note':'Only positive same-form list observations are stored. Corpus identifiers are independent. Same-form IPM is an upper bound on specific-sense IPM within a list, never a proof of primary. Search snapshot positive IPMs are not POS/sense frequencies.','new_primary_decisions':0,'new_root_admissions':0}
 pathlib.Path(output).write_text(json.dumps(res,ensure_ascii=False,sort_keys=True,indent=1)+'\n');print({k:res[k] for k in ('case_count','language_cells','witness_verdict_counts')},'verified_frequency_addresses',len(used))
if __name__=='__main__':build(sys.argv[1],sys.argv[2])
