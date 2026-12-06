from recover import *
pin='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
C0=('prefix:together:con','com-')
N0=('prefix:direction:in','in-')
B0=('native-suffix:profession:-ettiere','-ettiere')
K0=('latin-pivot:panificare','-ficare:lexical_compound')
spec={
13047:(138712,(0,2),C0,'Social company/group readings. Compagnia from compagno; first comp- from medieval Latin companio (cum + panis).',(17222,)),
13048:(17222,(0,),C0,'Ordinary companion/comrade. Source and Treccani document Latin companio, cum + panis.',()),
13050:(48269,(1,),C0,'Accompany or go together with another person. Accompagnare is formed from compagno with later a-; first com- remains.',(17222,)),
13051:(48004,(0,1),C0,'The act of accompanying or being accompanied, not musical or heraldic. Accompagnare from compagno, preserving earlier com-.',(48269,17222)),
13052:(420676,(0,),C0,'Person who accompanies from accompagnare; first com- documented at compagno/compānio.',(48269,17222)),
13056:(122629,(0,),N0,'Coat food in breadcrumbs, distinct from screw-thread verb. Native in-/im- + pane; Treccani derives the culinary homonym from pane. No route through separate panare is stated.',()),
13057:(418360,(0,),N0,'Breadcrumb coating from impanare, ultimately pane. First in-/im- of the documented parent precedes -tura.',(122629,)),
13058:(42946,(0,1),('italian-pivot:panino','-ino'),'Both small roll and filled sandwich in the exact pinned panino noun article; diminutive of pane with -ino. Existing borrowed descendants use the same formative.',()),
13059:(115692,(0,1,2),('italian-pivot:panetto','-etto'),'Small loaf/roll and shaped block readings derive from pane plus diminutive -etto. No extension to unrelated applause slot.',()),
13061:(134816,(0,),B0,'Baker. Treccani and pinned article both derive directly from pane; oldest/variant panattiere is not a warrant for intermediate panetto. Lexical professional suffix is -ettiere here.',()),
13062:(39496,(0,),B0,'Bakery or place selling bread. Exact etymology panetteria from panettiere; direct pane derivation of the latter first contributes professional -ettiere.',(134816,)),
13063:(138195,(0,),('latin-pivot:panarium','-arium:classical_receptacle_noun'),'Literal basket. French panier from Latin panarium, explicitly formed from panis; preserved earlier Latin receptacle suffix -arium.',()),
13064:(39495,(0,1),('latin-pivot:panificium','-ficium:lexical_compound'),'Bakery/production premises, pinned noun and Treccani both identify Latin panificium as independently composed of panis and -ficium.',()),
13065:(75872,(0,),K0,'Breadmaking action from panificare, earlier Late Latin panis + -ficare documented in exact parent.',(222967,)),
13066:(222967,(0,),K0,'Bake or make bread. Treccani and source explicitly identify Late Latin panificare as panis + -ficare.',()),
13067:(224032,(0,),K0,'Baker producing bread; explicitly from panificare, already specified panis + -ficare, before occupational -tore.',(222967,)),
}
s=source(T/'it.gz',{y[0] for y in spec.values()},pin)
def ev(line,slots):
 j,h,k=s[line]; assert j['lang_code']=='it' and j['etymology_texts']
 ss={n:j['senses'][n] for n in slots}
 assert all(not (a.get('form_of') or a.get('alt_of')) and a['glosses'] for a in ss.values()),(line,ss)
 return dict(source_edition_sha256=pin,original_line=line,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j['etymology_texts'],sense_slots={n:a['glosses'] for n,a in ss.items()})
batch=Batch(Path(sys.argv[1]))
for n,(line,slots,(key,comp),reason,parents) in spec.items():
 pr=ev(line,slots); wd=batch.archive(n)['word']; assert pr['lemma']==wd
 pr.update(reason=reason,parent_articles=[ev(pl,next(r[1] for r in spec.values() if r[0]==pl)) for pl in parents],
 publisher='https://www.treccani.it/vocabolario/'+wd+('1/' if n==13056 else '/'))
 if n in range(13047,13053):pr.update(historical_publisher='https://www.treccani.it/magazine/lingua_italiana/articoli/parole/compagno.html')
 batch.use(n,'pan:it:'+key,comp,pr,base=13046)
batch.write(sys.argv[2],16)
