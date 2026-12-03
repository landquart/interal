"""Attest distinct archived nontechnical communication and international-dealings readings."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="intercursus-communication-dealings-readings"
AH=("intercourse-ah.html","6939e8732c69d69d139c72e499b3f7cefaa8214390d7669f897888718f72ded2",
 "https://ahdictionary.com/word/search.html?q=intercourse",("Dealings or communications between persons or groups","from Old French entrecours","from Latin intercursus","of intercurrere"))
AND=("entrecours-and.html","bec90ad0a188fba1c5d10dbc26219a625b5fb8025f3a6835658105de90612adb",
 "https://anglo-norman.net/entry/entrecours",("mutual dealings (between the inhabitants of different localities)","entrecours de la marchandise"))
PIN="9a04e9a4dc9c18a4694b9278e4124b00d3025976dcca080fab942cb10365b94a"
PATH=("n24211","n24208","n12030")
CASES={
 "3264":Case("curr","en","intercourse","noun",0,"Communication, conversation.",(AH,AND),None,PATH,
  "inter-","prefix:between:inter",
  "The communication noun descends via Old French entrecours and Latin nominal intercursus from inter-currere. The alternate Latin participle and different English readings are not assigned.",
  exact_native_article_sha256=PIN),
 "360":Case("inter","en","intercourse","noun",1,"Dealings between countries.",(AH,AND),None,PATH,
  "currere:lexical_compound","latin-pivot:intercurro",
  "The dealings between places are independently attested in the Anglo-Norman source. Relative to inter as the archived family root, the first lexical partner is currere in intercurro; the later noun and its frequency are kept distinct.",
  exact_native_article_sha256=PIN),
}
HISTORICAL={
 "n24211":("intercursus",b'<gen>m.</gen>',b'<etym>intercurro</etym>',b'a running between'),
 "n24208":("inter-curro",b'to run between'),
 "n12030":("curro",b'to run'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
