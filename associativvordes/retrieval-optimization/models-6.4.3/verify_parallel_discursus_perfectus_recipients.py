"""Attest sense-specific descents from the spoken noun and the completed adjective."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="parallel-curr-fac-discursus-perfectus"
EN=("curr-disc-en-ah.html","a6b3596e0b7cf9a116e759e7ec31b69f0dc0944bfab31197429e32ea66160dd6",
 "https://ahdictionary.com/word/search.html?q=discourse",("Verbal exchange or conversation","Latin discursus","of discurrere"))
IT=("curr-disc-it-treccani.html","73a551164102e559ea2953766dd1e6beb209ab931c75b20ee42e82b784542b48",
 "https://www.treccani.it/vocabolario/discorso2/",("discursus -us, der. di discurrĕre","pronunciata in pubblico"))
RU=("curr-disc-ru-gramota.html","908af2421dfbad95175fdd48be0eb61258295cca42b5a6c3c214af9a25441d46",
 "https://gramota.ru/poisk?mode=slovari&query=%D0%B4%D0%B8%D1%81%D0%BA%D1%83%D1%80%D1%81",
 ("от лат. discursus - речь, разговор","Беседа, текст; речевая деятельность"))
ES=("fac-perfecto-rae.html","85fd315c6124538b593ea60f269e45c1e7022594741931b43285ced2602db124",
 "https://temporalweb.asale.org/diccionario-estudiante/perfecto",("Que tiene las mejores cualidades posibles","carece de errores o defectos"))
PER=("fac-perfect-ah.html","5f1ff4762d1f6aaa9fb4181ea107f917165f2c36da4a917591ea8ac4f46f8450",
 "https://ahdictionary.com/word/search.html?q=perfect",("perfectus, past participle of perficere","per-, per- + facere"))
VERN=("fac-verification-webster.html","bcd70ef1862b3a706c8ce434846a6d1dba0c40ccde9c21c1eeee233c32d1e8a2",
 "https://webstersdictionary1828.com/Dictionary/verification",("The act of verifying or proving to be true",))
VERB=("fac-verifier-cnrtl.html","16a6ee39fc660b11f658837444b540e0728bce14e98feb940bf3042637c887f3",
 "https://www.cnrtl.fr/etymologie/v%C3%A9rifier",("verificare « présenter comme vrai »","verus « vrai"))
VERFR=("fac-verification-cnrtl.html","32b8f31b69554e2481a99184b52a96fc696b233e8d2ad30ae1557ae9a2ab5043",
 "https://www.cnrtl.fr/etymologie/v%C3%A9rification",("vérification","verificare"))
RECTN=("fac-rectification-webster.html","105022fb3af4d84341ae25d1d44b2bdc173d5ed084072adda1b3ff5503765ea4",
 "https://webstersdictionary1828.com/Dictionary/rectification",("act or operation of correcting, amending or setting right",))
RECTFR=("fac-rectification-cnrtl.html","9b8a9b84787362c7d8606c64ef224a05a6d9e2edaad9b75e565cb85f825e806e",
 "https://www.cnrtl.fr/etymologie/rectification",("rectificatio « redressement »","de rectificare"))
RECTB=("fac-rectifier-cnrtl.html","c3f7bec91fb0948d1e3b583db2b52291195c2518bcb743267e0e46ddb772712d",
 "https://www.cnrtl.fr/etymologie/rectifier",("rectificare « redresser »","de rectus « droit"))
D=("n14247","n14239")
CASES={
 "3267":Case("curr","en","discourse","noun",0,"Verbal exchange, conversation.",(EN,),None,D,
  "dis-","prefix:apart:dis",
  "The conversation noun reflects the separately indexed late Latin noun discursus and its earlier prefixed verb. The adjacent Latin participle and unrelated English senses are not used.",
  exact_native_article_sha256="f6e5a8b0ec0836a88c0ea6ed17f9d0e6c2b904407f97a9657d895760d027963b"),
 "3316":Case("curr","it","discorso","noun",0,"speech, address, discourse",(IT,),None,D,
  "dis-","prefix:apart:dis",
  "The native editorial entry explicitly verifies the address sense and a borrowing path through Latin discursus -us, the noun from discurrere, not the participial homograph.",
  exact_native_article_sha256="07d3e1d792cbd8ace6d4a9c3e858ba93a27dddf9ab32cfbc2d3946eca802f6b3"),
 "3323":Case("curr","ru","дискурс","noun",0,"discourse",(RU,),None,D,
  "dis-","prefix:apart:dis",
  "The general Russian linguistic speech/conversation noun explicitly refers to Latin discursus. No particular intermediary language, narrower philosophical sense, or English frequency is claimed.",
  exact_native_article_sha256="462b27d72e89da8bbbf69200a0de620694e6161beba59f9a5b9ed628c1f4adc8"),
 "1309":Case("fac","es","perfecto","adj",0,"perfect",(ES,PER),None,("n34899","n34910","n17516"),
  "per-","prefix:completion:per",
  "The exact Spanish descriptive adjective, not the grammatical tense noun, reflects the Latin perfectus participle from perficio, its earliest formative prefix denoting completion just as for the documented Italian sibling.",
  exact_native_article_sha256="3a90a0027023fe3570c72eff033c5e4f849879af8c58e2c4eb7a5bcf997a1939"),
 "1196":Case("fac","en","verification","noun",0,"The act or process of verifying.",(VERN,VERFR,VERB),None,("n17516",),
  "veri-:lexical_compound","latin-pivot:verifico",
  "The exact act-of-verifying noun has an independent English entry. French verification and medieval verificatio routes share the verified late Latin compound verificare, verus plus facere. Do not select only one direct loan route or a later English suffix.",
  exact_native_article_sha256="b74aad414d6fc18ef9cc2881c430878df0bc3a953e22b58365ebdb8ef95ca162"),
 "1176":Case("fac","en","rectification","noun",0,"The action or process of rectifying.",(RECTN,RECTFR,RECTB),None,("n40659","n17516"),
  "recti-:lexical_compound","latin-pivot:rectifico",
  "Independent historical English evidence establishes the correction reading. Old French rectification and Latin rectificatio/rectificare retain the earlier rectus-facio compound; the Latin entry on harmonizing corroborates the components, not the current reading.",
  exact_native_article_sha256="e410daa4bbf68d97f0b583736b7a68d99bdf30385035e0fbad13fac5bfd6029e"),
}
HISTORICAL={
 "n40659":("rectificatio",b'<etym>rectus-facio</etym>'),
 "n14247":("discursus",b'<etym>discurro</etym>',b'a conversation, discourse'),
 "n14239":("dis-curro",b'to run'),
 "n34899":("perfectus",b'perficio'),
 "n34910":("per-ficio",b'to achieve'),
 "n17516":("facio",b'<pos>v. a. and n.</pos>'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
