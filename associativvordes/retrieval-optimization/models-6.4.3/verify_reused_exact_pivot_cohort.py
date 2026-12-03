"""Re-use pinned first formations only after separate recipient sense confirmation."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="reused-exact-pivot-recipient-cohort"
AH="https://ahdictionary.com/word/search.html?q="
DONATE=("donate-ah.html","394236bd5155e5def668651a5a146dbd405cdd9a79bb9c4e02bf4470c092a68c",
 AH+"donate",("To present as a gift to a fund or cause","Back-formation from DONATION"))
DONATION=("donation-ah.html","aec26eb5df05e7ca3e89a54574bb61691e7432c1efa742ab3254053cd7c90391",
 AH+"donation",("from Latin dōnātiō","past participle of dōnāre","from dōnum, gift"))
PENSIONE=("pensione-treccani.html","06154338603f27ed2159ec6f8a6cf988faa28ad9faf79a537373c3559f75d3d7",
 "https://www.treccani.it/vocabolario/pensione/",("pensio -onis","pendĕre «pagare»","collocamento a riposo"))
VOLUNTARY=("voluntary-ah.html","cb212340635b262e1842faf1fe19a31a2e1e08dd4509a25fe40cdfdfaba46a8c",
 AH+"voluntary",("Done or undertaken of one's own free will","from Latin voluntārius","from voluntās, choice"))
VOLUNTEER=("volunteer-ah.html","2a4f470331e4e9a8d1a66f460c0661fe591933b62fc140ea4b2a06c2638dd558",
 AH+"volunteer",("A person who performs or offers to perform a service voluntarily","Obsolete French voluntaire","from Latin voluntārius"))
COMM=("commensurable-ah.html","08ae80bf211276806ee174316000a4c970901e10fd0e5aa431c7c3048585bbf8",
 AH+"commensurable",("mēnsūrābilis, measurable","mēnsūrāre, to measure"))
VOL=("n51336","n51337")
CASES={
 "3403":Case("da","en","donate","verb",0,"To make a donation; to give away something of value to support or contribute towards a cause or for the benefit of another.",
  (DONATE,DONATION),("n14735","n14736"),("n14735","n14736"),"donum_deverbal_gift_noun","latin-pivot:donum",
  "The modern gift verb is a back-formation from donation. That later English process does not replace the earlier Latin noun donum on the dōnāre branch; no other donate reading is selected."),
 "8866":Case("pend","it","pensione","noun",0,"pension",
  (PENSIONE,),("n34536",),("n34536","n34485"),"pensio_deverbal_nominalization","latin-pivot:pensio",
  "The separately attested Italian retirement payment follows the exact pensio paying branch earlier confirmed for English, not the lodging or boarding-house sense."),
 "12760":Case("vol","en","voluntary","adj",0,"Done, given, or acting of one's own free will.",
  (VOLUNTARY,),VOL,VOL,"voluntas_deverbal_will_noun","latin-pivot:voluntas",
  "The English free-choice adjective has its own editorial witness and traces voluntarius to voluntas; do not extend to an adjectival legal use or a musical noun."),
 "12761":Case("vol","en","volunteer","noun",0,"One who enters into, or offers themselves for, any service of their own free will, especially when done without pay.",
  (VOLUNTEER,VOLUNTARY),VOL,VOL,"voluntas_deverbal_will_noun","latin-pivot:voluntas",
  "The exact volunteer service noun comes through obsolete French from voluntarius. Its later French loan and specialization do not create an earlier model or add any frequency."),
 "6993":Case("mer","en","commensurable","adj",0,"Able to be measured using a common standard.",
  (COMM,),("n9336","n28717","n28711","n28947"),("n9336","n28717","n28711","n28947"),
  "-ura:deverbal_action_noun","latin-pivot:mensura",
  "The common-measure adjective adds com- after the earlier mensura action noun and mensuro verb. Keep the separately authorized exact commensurable reading; no frequencies are carried.",
  authority="prior_owner_working_scope"),
}
HISTORICAL={
 "n14735":("dono",b'<etym>donum</etym>'),
 "n14736":("donum",b'<etym>do</etym>',b'a gift'),
 "n34536":("pensio",b'<etym>pendo;',b'>a paying</hi>'),
 "n34485":("pendo",b'>to pay</hi>'),
 "n51336":("uoluntarius",b'<etym>voluntas</etym>'),
 "n51337":("uoluntas",b'<etym>1. volo</etym>'),
 "n9336":("commensurabilis",b'<etym>mensuro</etym>',b'having a common measure'),
 "n28717":("mensuro",b'<etym>mensura</etym>'),
 "n28711":("mensura",b'<etym>metior</etym>'),
 "n28947":("metior",b'to measure, mete'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
