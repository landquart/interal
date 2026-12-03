"""Attest architectural pedestal, not admiration, through the Italian foot-support compound."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="piedistallo-architectural-recipients"
AH=("pedestal-ah.html","8f1eb721f72bd1983c8e40c125933658724dcd497c131cdc37935a28c1b3eb4d",
 "https://ahdictionary.com/word/search.html?q=pedestal",("An architectural support or base","from Italian piedistallo","foot (from Latin pēs"))
TRECCANI=("piedistallo-treccani.html","8a1096e9c9dfb92141660e37cbb8441d8236ea061e0d04153c5c0e1d15aae4da",
 "https://www.treccani.it/vocabolario/piedistallo/",("comp. di piede e stallo","funzione di sostegno e di base"))
RAE=("pedestal-rae1884.html","a50549916fa3c8720207b23c3039386f95632e779cf2ec452287ca1e531644f5",
 "https://lalengua.es/d/academia-1884/pedestal",("Del ital. piedestallo","que sostiene una columna"))
DA=("piedestal-academie.html","78e9ace8c9d51f0afcb29147e205018908cea54424397c21f2e39630e505c99d",
 "https://www.dictionnaire-academie.fr/article/A9P2296",("italien piedestallo","composé de piede","une colonne, une statue"))
MODEL="italian-pivot:piedistallo"
CASES={
 "267":Case("ped","en","pedestal","noun",0,"The base or foot of a column, statue, vase, lamp.",
   (AH,TRECCANI,DA),None,("n35756",),"stallo:lexical_compound",MODEL,
   "The exact architectural noun was borrowed through French from the Italian compound built with the descendant of Latin pes. Admiration, railcar, and other later readings are not assigned.",
   exact_native_article_sha256="387f3ac58d2f448086f5a5d43f1a360ce2ba39f8ced6d7466d56bd18539a1cd3"),
 "302":Case("ped","es","pedestal","noun",0,"pedestal (the base or foot of a column, statue, vase, lamp, or the like)",
   (RAE,DA,TRECCANI,AH),None,("n35756",),"stallo:lexical_compound",MODEL,
   "The Spanish architectural noun is already attested by the Academy and linked to Italian piedestallo. Whether intermediated by French or described directly as Italian, the earlier compound piede plus stallo is the same. No sense or frequency is imported from English.",
   exact_native_article_sha256="873aa9f0fb5b83a7e42a03ad3ece629de46c475fdd8aa173c1d08ce3361b7c04"),
 "289":Case("ped","fr","piédestal","noun",0,
   "Support isolé avec base et corniche, qui soutient une statue, une colonne, un candélabre, etc.",
   (DA,TRECCANI,AH),None,("n35756",),"stallo:lexical_compound",MODEL,
   "The separate French local dictionary entry confirms exactly the archived statue or column support, not the figurative sense. The Academy independently identifies the Italian compound.",
   exact_native_article_sha256="1f0504eb0c548bb014da807a0fbc4d91ac9c5402104d1828bcd83e4a6413560b",
   local_gloss_bridge=("pedestal","fr-native.gz","33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c",
      21069,"673b7f695bd29f85030f42aeb03886278cffd093b7eafc98cbe775b033b59524",0,
      "Support isolé avec base et corniche, qui soutient une statue, une colonne, un candélabre, etc.")),
 "316":Case("ped","it","piedistallo","noun",0,
   "Piédestal, support isolé avec base et corniche, qui soutient une statue, une colonne, un candélabre, etc.",
   (TRECCANI,AH),None,("n35756",),"stallo:lexical_compound",MODEL,
   "The native Italian architectural sense is support for a monument or column; Treccani specifies the architectural base and cornice and supplies the actual piede plus stallo composition. It independently matches the archived French gloss, not the later figurative uses.",
   exact_native_article_sha256="3e15614dfff13e319e4e14b4d4f786a25b29c276ffc103b47811610926ed2da6",
   local_gloss_bridge=("pedestal","it-native.gz","075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80",
      414960,"021f3d9323e5a839a65ae6d65f1ce42f09c18cb336c3c104ae147feb11782870",0,
      "base d'appoggio di un monumento o di una colonna")),
}
HISTORICAL={"n35756":("pes",b'<hi rend="ital">a foot</hi> of man or beast')}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
