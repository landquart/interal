"""Both archive spellings trace one model; never add a model or frequency for spelling alone."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="mirabilis-exact-spelling-variant-readings"
AH=("marvelous-ah.html","0f63025f08379f5a1dc0e086bed02acb436edfc3990df2a71e80cdb6cdf15d61",
 "https://ahdictionary.com/word/search.html?q=marvelous",("Causing wonder or astonishment","mar·vel·ous also mar·vel·lous"))
ROOT=("marvel-ah.html","04615699d70b17183a297f72ef171f8af632b5b485c9019778947ddde80cdb68",
 "https://ahdictionary.com/word/search.html?q=marvel",("from Old French merveille","alteration of Latin mīrābilia","pl. of mīrābilis"))
AND=("merveillus-and.html","f25b453cdfb694ad2a0422c32c62123453d284a209a822442129c35cafdb7cae",
 "https://www.anglo-norman.net/entry/merveillus",("marvelous, marvellous","wondrous, miraculous, extraordinary"))
FR=("merveilleux-cnrtl.html","bbac418c64cf122f1aae775995d400a196fc70cddd94f9b5caaea35a77145898",
 "https://www.cnrtl.fr/etymologie/merveilleux",("Dér. de","merveille","-eux"))
BASE="Exciting wonder or surprise; astonishing; wonderful."
CASES={i:Case("mir","en",form,"adj",0,BASE,(AH,ROOT,AND,FR),None,("n29213","n29234"),
          "-bilis","latin-pivot:mirabilis",
          "A spelling variant of the same adjective in the exact wonder-causing sense; its Anglo-Norman and Old French ancestry reaches the mirabilis branch already attested by the marvel noun. The two archive spellings do not define two formation models, and no counting or allocation of variants' frequency is done here.",
          exact_native_article_sha256=pin)
    for i,form,pin in (
     ("7462","marvellous","e4680645befba7cb75afac51f884ea2e5abcd71d719f8699967a782e2c40105e"),
     ("7463","marvelous","55a7f1e8571965240010358973eb811e7203aff7dd18fe6c5a554fa3e1bc2ef1"))}
HISTORICAL={
 "n29213":("mirabilis",b'<etym>miror</etym>',b'to be wondered at'),
 "n29234":("miror",b'to wonder'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
