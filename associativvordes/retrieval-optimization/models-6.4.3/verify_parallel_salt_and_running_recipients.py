"""Attest independent French salt and English running-family readings."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="parallel-sal-curr-exact-readings"
SALADE=("salade-cnrtl.html","136bc96f5d7b47e42d1aeda628b610f9c96eb4d771a705322991a659f0607c0e",
 "https://www.cnrtl.fr/definition/salade",("herbes potagères crues","nom donné aux herbes potagères","salada, salata","du lat. tardif salare"))
SALER=("sal-saler-cnrtl.html","090b88f3af6851cadc3967fb2eabb80caea0fc052971dd7cc45d9d8cacd8e916",
 "https://www.cnrtl.fr/etymologie/saler",("changement de conjug. du lat. salire","dér. de sal"))
WEBSTER=("curr-curriculum-webster.html","ab755017d840febbba8e3f9591ea930cecc884fdf37c4e7b5679887fd0d8c108",
 "https://www.cyberlibrary.org/en/books/the-gutenberg-webster-s-unabridged-dictionary-section-c-661/chapters/105/",("A race course; a place for running","currere to run"))
AHCURRICULUM=("curriculum-ah.html","dd7bf985d6f65915882bac02829bcb3e8c61cce20629e4a9508c9bc21e3c5641",
 "https://ahdictionary.com/word/search.html?q=curriculum",("Latin, course, from currere, to run",))
AHCURSOR=("curr-cursor-ah.html","4b105b5aec8fd7f16746e14d91abfbac24104997089568218d7e071f04c6723f",
 "https://ahdictionary.com/word/search.html?q=cursor",("A movable indicator on a display","Middle English, runner, from Latin","past participle of currere"))
ENGELBART=("curr-engelbart-1967.html","7f94e83c12b10eacbc2c05b8810aa3c7417ad9d33633d2c48fd95c3ef7280cf2",
 "https://dougengelbart.org/content/view/145/",("position a cursor","on the CRT screen","the mouse was both faster and more accurate"))
CASES={
 "10143":Case("sal","fr","salade","noun",0,"salad (raw vegetables in general)",
  (SALADE,SALER),None,("n42335","n42285"),"-ire:denominal_verb","latin-pivot:salio1",
  "The vegetable noun traces through northern Italian salada or salata to the salt verb. TLFi separately attributes later salare to a conjugation change from the earlier salt verb salire derived from sal. The homographic jump verb n42336 and the helmet noun do not establish this formation.",
  exact_native_article_sha256="ed14c3bc1e9ffb1ef17a02bda3cd84df4bc64f37413b5c1aa10c0181dc91cea8"),
 "3259":Case("curr","en","curriculum","noun",2,"A racecourse; a place for running.",
  (WEBSTER,AHCURRICULUM),("n12028",),("n12028","n12030"),
  "curriculum_deverbal_course_noun","latin-pivot:curriculum",
  "Historical English separately attests a place for running and the later course-of-study meaning. Latin curriculum's race-ground reading and the historically explicit derivation from currere bind only the archived racing sense."),
 "3260":Case("curr","en","cursor","noun",1,"A moving icon or other representation of the position of the pointing device.",
  (AHCURSOR,ENGELBART),None,("n12040","n12030"),"cursor_deverbal_agent_noun","latin-pivot:cursor",
  "The 1967 primary computing paper explicitly names the screen cursor positioned by a mouse; modern American Heritage describes the movable indicator and identifies the runner ancestor. Use the classical runner noun n12040, not the proper name n12041; no transfer to the inserted-text marker or the Russian instrument reading.",
  exact_native_article_sha256="5c26e4ee0289f5b7d1e4fc3b7158072f46cd26430890bec5f62c825d0ce37593"),
}
HISTORICAL={
 "n42335":("salio",b'To salt down',b'sall-'),
 "n42285":("sal",b'<itype>sal'),
 "n12028":("curriculum",b'A race-ground',b'<etym>id.</etym>'),
 "n12030":("curro",b'to run'),
 "n12040":("cursor",b'a runner',b'A runner in a race'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
