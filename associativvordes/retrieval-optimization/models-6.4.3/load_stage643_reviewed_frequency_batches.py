"""Consume digest-approved incremental lexical frequencies; no sense allocation."""
import json,math
from hashlib import sha256
from pathlib import Path
from recover_corpes_original_lemma_pos import SID

LATIN_03="de993d184cca006a24d01e62fe5af520e7e173492dbb26f1bb79ffec8a763be2"
CORPES_PINS={"cea048d546535de31fc656d29d182445ef7405b4aa70837a3bffaa2946d5e201",
             "5667f97aba7d2d57ebab947c386b7bc803336b98f07eff9ee41168838c5b428b"}
LEXIQUE="fr/lexique383.livres.lemma.cleaned_ipm6.json"
LEXIQUE_PIN="637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"
BNC="en/bnc-clean2.lemmatized_spacy_ipm6.json"
BNC_PIN="2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f"
APPROVED = {
 '99cd87d85d0fcbc7a201955d5f2fb9f8496907a40a0059fea93df742e7dce0a5': (
   'unigram', {'895a309d38d6b7e1e8cdc7ec1fcef888f7fc3cc6189c1e9fe36306bb6cb63132'},
   {'et11:membership:5225': 'noun'}),
 '56afae870d7e36e9910964ed0c15c7001b2270e38cb48b8172ee6b0fc2d8ebbf': (
   'corpes', {'895a309d38d6b7e1e8cdc7ec1fcef888f7fc3cc6189c1e9fe36306bb6cb63132'},
   {'et11:membership:5214': 'noun'}),
 '9104589a88d724ef202989615cfde44331b35782af668599d0e8235b1e5ef9e8': (
   'unigram', {'d9ba5ff63012cdc426f29943d54e21dfc09a16e15ab39a2051b4fe40e910b7e8'},
   {'et11:membership:5192': 'adj', 'et11:membership:5229': 'adj'}),
 'f2a2696e9f3255e0cad1cd83923024e9236eb8f9aff517e43c5c795ce055814b': (
   'lexique', {'d9ba5ff63012cdc426f29943d54e21dfc09a16e15ab39a2051b4fe40e910b7e8'},
   {'et11:membership:5208': 'adj'}),
 'f25dfa6b58923fa68c9125831298c0349dda06e15a47896ae7a337249c1a0e40': (
   'corpes', {'d9ba5ff63012cdc426f29943d54e21dfc09a16e15ab39a2051b4fe40e910b7e8'},
   {'et11:membership:5218': 'adj'}),
 '08988c40dea1c4f6c980920140bf23520433c5c7f53a5b8170e30cb4df43a387': ('corpes', {'5b6886605084a3568cdc81b0bcba6158663ac5610fd6d666bf6021efcf08b398', 'd0e4f284f6cea6bc5c35d3218964a981c28a39d4286647c679d408d907d030cc', 'ffdef7e8973c1129c564db514e83db33c69306c66f52e82715663d7173ffa8ff'}, {'et11:membership:2753': 'noun', 'et11:membership:4252': 'noun', 'et11:membership:91': 'verb', 'et11:membership:92': 'noun'}),
 'c6182e59f25ba89cefb374b2d38a28fca018ed83f679f1bd2df7174091bce840': ('ru_dual_pos', {'1f21e9d999b68a8f09eb59c02a3efe21a6f6f08769f0825189ac902e2e7e8a24', '52baf1cc8c6f996e98ada1817e94cc9cbc61e7e13614e46d872e54ad62e4e349', '6be8f88614adcc17be176ea5d84c61fcc21f8218d196ee8cbf3c04a510577e96', '7850bc3de8762d7b5483b3c626322fa05b86d88ab658ecdc95b4d0bf958d0a41', '8f78f43392aa837607ee1a28c200b75ca6caf2e281e4ea8172ee3d0ab546fdb2'}, {'et11:membership:3250': 'noun', 'et11:membership:4487': 'verb', 'et11:membership:8632': 'noun', 'et11:membership:8633': 'noun', 'et11:membership:9757': 'noun'}),
 'd040995b36935310fe387699cecec3e893c76c8fe4714b5d7c351c828aeb8f35': ('lexique', {'a075bc11c436361de3be705522d9ec1719a7a6cabdcd3d9be6da2a51daadea37'}, {'et11:membership:9279': 'noun'}),
 '64411b5f83552dea9d21e509873d0ed447aa0043f61e6723796ada4f443b79aa': ('lexique', {'fc8263fc480109b60d0a1e180cc095b0556503496a92ce07274abfc7034c587b', 'fed4973f53864b0e2a5083d2bd79fffa7fe4bd82c013cf83cf8914fdc6751fbb'}, {'et11:membership:11723': 'verb', 'et11:membership:4517': 'verb'}),
 '7aab456672e30fc9e350d7024d1ad57eb6d9c86207d88880b1c47197bba10b3d': ('dlex_literal', {'188ba346d887dde4be15287d7c5ac7a3fc48ba7fdb6ee1689d3766514e74dd38', '88783e6233581e619efe8ba2f3a8dfcd26713fb61cfd33bd1e472880486bda9e'}, {'et11:membership:1028': 'adj', 'et11:membership:10986': 'adj'}),
 '87c895e86910e7de2cec8e2a2ea2391b7dfbd53d4f0e94cb01a97a4247d3c9a0': ('corpes', {'08d64cdd3fd901f2fb72f093a3ce351870bcb9621392077a94d6835d1279b890'}, {'et11:membership:11473': 'verb'}),
 'ea3765a18ee20794b3c1ff5ff861cf2bbc6697d8e84a4c65a8ba1590cf5f3239': ('ru_dual_pos', {'6be8f88614adcc17be176ea5d84c61fcc21f8218d196ee8cbf3c04a510577e96', '8f78f43392aa837607ee1a28c200b75ca6caf2e281e4ea8172ee3d0ab546fdb2', '9f0533cf950f5784a6f6182c460c902855ab0a86d0720d0275aab08988ad6ca5'}, {'et11:membership:10958': 'noun', 'et11:membership:12339': 'noun', 'et11:membership:4485': 'verb', 'et11:membership:8539': 'noun'}),
 'f7e24db6498012036df19e8c348426a114913caee61ad3af42ae221188489344': ('corpes', {'08d64cdd3fd901f2fb72f093a3ce351870bcb9621392077a94d6835d1279b890', 'ccc6f5a2126c01b933818b47e4cdf22e8e7b74a594d7e86cee42cc27c8b73b5c'}, {'et11:membership:12726': 'adj', 'et11:membership:1754': 'noun', 'et11:membership:3565': 'noun', 'et11:membership:3997': 'verb', 'et11:membership:4000': 'noun'}),
 '112ab1d176019d010a9951f82735585c3c05bfd1ea9171bd0d9e5e7e8e882b50': (
   'ru_dual_pos', {'9f0533cf950f5784a6f6182c460c902855ab0a86d0720d0275aab08988ad6ca5','8f78f43392aa837607ee1a28c200b75ca6caf2e281e4ea8172ee3d0ab546fdb2'},
   {'et11:membership:3753':'noun','et11:membership:7117':'noun'}),
 '1fa83acf5797f84ec7a31e6c2c48f439bf4b2373047d558a630ea1de32f708c8': ('corpes', {'6e984d6dea4f8328aaa6ee9556d6887f34c7e2b7544d23fcf63779f975450c6c', '9414999c0cf0fa1814e08e5cf4581191575910ee6e3190c9b5774ad73b3c49c2', 'd52d32a2ffefb20cc6f02915826487cd8b61af1886e2739e22b68d8d4ad5dfd0'}, {'et11:membership:12787': 'adj', 'et11:membership:8086': 'verb', 'et11:membership:978': 'verb'}),
 "8c572c2b2bee875590d1021c67a966533c2f5a14c53086c6e5eb48a69c0c6429": (
   "lexique", {'2513ee9395f5e1ecbaf06cf65fca590d3d6ed7cc2f4ebc0e3d16cbd226b5cf1b', '26d9e27c4217cc8666a5408bb0d41a4c27d691543541c58626259c0d3ba54c74'},
   {"et11:membership:3947":"adj","et11:membership:8562":"noun"}),
 "5ce3d619575ca1c893f41263b0a779a1a8764a8618a063f951ed6634e2622d0c": (
   "ru_dual_pos", {'4f9cde80c6c8b931ed93d91dd723e1c0dfdf8b4591b4afc94a7b42d8a7d95e79', '8f78f43392aa837607ee1a28c200b75ca6caf2e281e4ea8172ee3d0ab546fdb2'},
   {"et11:membership:8544":"verb","et11:membership:12217":"noun","et11:membership:7115":"noun"}),
 "a313380c44a2a9a2791ce5e7383fcdb761b25eb84dbd61b61244f998e815d50b": (
   "corpes", {'2bb73c126bbd4b5dbb938aced53c339d5a0a72cc8e2d94b8e3de958b9a4fe665', '9414999c0cf0fa1814e08e5cf4581191575910ee6e3190c9b5774ad73b3c49c2', 'e5b401ec194a0ada65d52fe0c751bd70cc900bd3856d3d68e5cc5b43ab54a0c0'},
   {"et11:membership:4452":"noun","et11:membership:5274":"verb","et11:membership:2882":"adj","et11:membership:4523":"noun"}),
 "091e39450ecc2535ccf20d6509264453d7531edad3ffd336555d1dc681604816": (
   "unigram", {"91de70a460669cdac12a1ba6d7398b67d705ab57dae55e8e2b423994a88761a8"},
   {"et11:membership:428":"adj"}),
 "2ab875fd49ca780b5860a49be1d1e4d1e90a3da1e15c3d8a099377ad5142446c": (
   "ru_dual_pos", {"4f9cde80c6c8b931ed93d91dd723e1c0dfdf8b4591b4afc94a7b42d8a7d95e79"},
   {"et11:membership:9222":"noun"}),
 "711cc9f6274641896faa29fcc4a8fd404a4dbdb8cf7d16b516c87693470341da": (
   "lexique", {"63d6378e09ef2d4070053dde51c2e1d316ed5b0dbdb45a4509359fdb19be70c6"},
   {"et11:membership:399":"verb"}),
 "7f1582aec30cae066a3f061d1f3b8aa90eb906a43648f869eb41a4a5263c2854": (
   "corpes", {"91de70a460669cdac12a1ba6d7398b67d705ab57dae55e8e2b423994a88761a8"},
   {"et11:membership:1825":"verb","et11:membership:423":"verb"}),
 "8d2a2d1c1f4ec50c25a33da76e649ddbeda4ba8f36ffab6bc802335a7ebfb342": (
   "unigram", {"e31e662d91f519147e863822c85bfa053e95eb006ea97798ab86b820e3d2b9e8"},
   {"et11:membership:1782":"noun"}),
 "7b90086bc49942163e284ef4df413a4abe3a08e693b73f964886447e2b2ee44d": (
   "ru_dual_pos", {"7850bc3de8762d7b5483b3c626322fa05b86d88ab658ecdc95b4d0bf958d0a41"},
   {"et11:membership:9319":"noun"}),
 "fc45f86a1f61c015765337724009eb0f6b759389108da12992e7aae13a0c4277": (
   "corpes", {"6e984d6dea4f8328aaa6ee9556d6887f34c7e2b7544d23fcf63779f975450c6c"},
   {"et11:membership:12023":"noun"}),
 "0ed2313b9ae1010ba9f69450b40712d564f8f6f8ed120a0cd6126f352b26be36": (
   "lexique", {"c48839f94c4aa96696ae14aa2c20ce94e41b457a1555a2c861bb1fe91df5e343"},
   {"et11:membership:382":"adj"}),
 "cbd45708d85ed2054490079915b033b7d7058393e554b9fe4c7508893fc5f033": (
   "ru_dual_pos", {"34f7284a864edc060c8b614ae8b2bc9cf2a72fdb8c5f6e86f292ba1fd731d689"},
   {"et11:membership:9315":"verb"}),
 "27121c3fe1fb600d08a5bfa6b48081b1ee0f282f52b6a276d80aadaaea5d75f7": (
   "corpes", {"2bb73c126bbd4b5dbb938aced53c339d5a0a72cc8e2d94b8e3de958b9a4fe665",
              "d52d32a2ffefb20cc6f02915826487cd8b61af1886e2739e22b68d8d4ad5dfd0"},
   {"et11:membership:936":"adj","et11:membership:10437":"noun"}),
 "22f0542ceca98e1d8ac6e1cff691a1f5e7f859898a1afb8654ce2f218cd14e96": (
   "dlex_literal", {"33b44683c9095701881db991c2400a2d587d7af43f0c5d8c5a6f0d139f032272"},
   {"et11:membership:10776":"adj"}),
 "69b375ae21b2d971b7a02f9a631f6c3c44e4ec2cd85110b87f5818ae5403d707": (
   "dlex_literal", {"33b44683c9095701881db991c2400a2d587d7af43f0c5d8c5a6f0d139f032272"},
   {"et11:membership:6726":"noun"}),
 "8298a711e4133cefd1f341cf659005f3956d731a87e3b601b3bbc39eb5395f08": (
   "ru_dual_pos", {"1e6a47ce93eccab5a3d3b957416d6925cec7b1ff87d4a7d2de51689235ac1330",
                   "1e47a9f32e44055c3097c64485d77f6da7159f06190e9a790eb6969fdb7d6bec"},
   {"et11:membership:12294":"noun","et11:membership:12558":"noun"}),
 "5d545c50a797a38ede536b1d4172d7ba304f6d1a57bd9c667ac6f82f7575ede5": (
   "bnc_context", {"2b12187be0e2b34dee56003011ba8d622504e102e4d55fb3686b4d3e9d1b6415"},
   {"et11:membership:1007":"noun","et11:membership:12677":"verb"}),
 "7e28e5f9f4b592cb7f4f6705b7a929071aa1b1cfc0693e925ff62f209b050b07": (
   "bnc_literal", {"2b12187be0e2b34dee56003011ba8d622504e102e4d55fb3686b4d3e9d1b6415"},
   {"et11:membership:1005":"noun"}),
 "cadab47ef290d149d7a2635855326e9223d1c3b78e74e38e77d88bc7a51cc45c": (
   "lexique", {LATIN_03}, {"et11:membership:856":"adj"}),
 "49e96d93f919743ce46e396c1a415e6b8d5baba5532b696475755c4d7ee68082": (
   "corpes", {"d5c38bbdbe6ae4165abb1a4f943d6612e9a7bfe1946f9117f5cedd3c49409b6f"},
   {"et11:membership:12530":"adj","et11:membership:1308":"verb","et11:membership:9992":"adj"}),
 "61651c214099ab80684f788c8babcca327cc7bb8c9b27e6d8d01d8cd8a7aa708": (
   "unigram", {"d5c38bbdbe6ae4165abb1a4f943d6612e9a7bfe1946f9117f5cedd3c49409b6f"},
   {"et11:membership:1721":"noun"}),
 "d1cacaec64357a03557b3783eeb5ec759b7c2e06ad71b45ec1da0389d7c78c76": ("corpes", CORPES_PINS, {
   "et11:membership:12647":"adj","et11:membership:4448":"adj",
   "et11:membership:5307":"adj","et11:membership:5769":"noun",
 }),
 "50e62693ed672ae4af36bcd93efe56c26f7c8ac349ece92ac70d648cb6fba44a": (
   "corpes", {LATIN_03}, {"et11:membership:7483":"adj"}),
 "9ae2e54c675532f7e6eb853abab596592ec1d47f31cbfbace2eef8efddd54466": (
   "unigram", {LATIN_03}, {"et11:membership:12299":"noun","et11:membership:1091":"adj","et11:membership:10449":"noun"}),
}
WEB={
 "en":("en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
       "4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b",1/3),
 "it":("it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
       "aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1",1/2),
}
WEB_LOCK="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"

def verified_russian_dual_pos(q,m,pos):
    from decimal import Decimal
    from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm
    from review_frequency_model_frontier import recalc
    proof_cfg={f"ru/{r['approved']}":r for r in SOURCES.values()}
    settings={name:{"category":cat} for name,cat in
              zip((f"ru/{SOURCES[k]['approved']}" for k in ("rnc","ruwac")),("normative","web"))}
    settings["ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json"]={"category":"subtitles"}
    if q["language"]!="ru" or pos not in {"noun","verb"} or q["lexical_head"]["pos"]!=pos:
        raise ValueError("reviewed Russian part-of-speech drift")
    head=q["lexical_head"]; ref=m["source"]
    if any(head[k]!=ref[k] for k in ("line","slot","raw_sha256")) or head["edition_sha256"]!=ref["native_edition_sha256"]:
        raise ValueError("reviewed Russian source head drift")
    loci=q["typed_corpus_counts"]; obs=q["spelling_frequency_observations"]
    if (len(loci)!=2 or {r["source"] for r in loci}!=proof_cfg.keys()
            or len(obs)!=3 or {r["source"] for r in obs}!=settings.keys()):
        raise ValueError("reviewed Russian source scope drift")
    lower={}
    for r in loci:
        cfg=proof_cfg[r["source"]]; ((line,tag,count),)=r["original_loci"]
        ipm=Decimal(r["exact_IPM"])
        if (r["source_sha256"]!=cfg["sha256"] or r["denominator"]!=cfg["denominator"]
                or tag!=cfg["tags"][pos] or r["POS_tag"]!=tag or not r["rank"].isdigit()
                or line<1 or count<1 or ipm!=rounded_ipm(count,cfg["denominator"])):
            raise ValueError("reviewed Russian corpus provenance drift")
        lower[r["source"]]=float(ipm)
    for r in obs:
        l,h=r["ipm"]
        if l!=lower.get(r["source"],0) or (h is not None and (not math.isfinite(h) or h<l)):
            raise ValueError("reviewed Russian lexical corpus observation drift")
    f,_=recalc(obs,settings)
    return f


def verified_dlex_literal(q,m,pos):
    from decimal import Decimal
    from recover_dlex_tagged_lemma_frequency import N,SID,LEMMA_SHA
    from recover_sharoff_ru_pos_strata import rounded_ipm
    from review_frequency_model_frontier import recalc
    cfg={
        "de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json":{"category":"subtitles"},
        "de/deu_lemma_rank_word_ipm_corrected.json":{"category":"normative"},
        SID:{"category":"normative"},
        "de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json":{"category":"web"},
    }
    loc,word,count,value=q["original_case_lexical_locus"]
    ipm=Decimal(q["typed_corpus_ipm"])
    head=q["lexical_head"]; ref=m["source"]
    if (q["language"]!="de" or pos not in {"noun","adj"} or head["pos"]!=pos or q["original_token_POS_claimed"]
            or q["raw_normalizer"]!=N or q["original_lemma_sha256"]!=LEMMA_SHA or q["source"]!=SID
            or q["source_sha256"]!="250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4"
            or head["edition_sha256"]!=ref["native_edition_sha256"]
            or any(head[k]!=ref[k] for k in ("line","raw_sha256"))
            or word!=q["word"] or loc<1 or count<1 or ipm!=rounded_ipm(count,N)
            or Decimal(value).quantize(Decimal(".000001"))!=ipm):
        raise ValueError("reviewed dlexDB lemma or dictionary evidence drift")
    if pos=="adj" and q.get("unique_casefolded_original_lemma") is True:
        if (word!=word.lower() or "excluded_uppercase_noun_locus" in q or
                q.get("lexical_editorial")!=ref.get("publisher") or ref.get("identity_bridge") is not None):
            raise ValueError("reviewed dlexDB unique head provenance drift")
    elif pos=="adj":
        alt_loc,alt,alt_count,alt_value=q["excluded_uppercase_noun_locus"]
        if (word!=word.lower() or alt!=word[0].upper()+word[1:] or alt_loc<1 or loc==alt_loc
                or alt_count<1 or Decimal(alt_value).quantize(Decimal(".000001"))!=rounded_ipm(alt_count,N)):
            raise ValueError("reviewed dlexDB competing case not separated")
    obs=q["spelling_frequency_observations"]
    if len(obs)!=4 or {r["source"] for r in obs}!=cfg.keys():
        raise ValueError("reviewed dlexDB frequency source drift")
    for r in obs:
        l,h=r["ipm"]
        if l!=(float(ipm) if r["source"]==SID else 0) or (h is not None and (not math.isfinite(h) or h<l)):
            raise ValueError("reviewed dlexDB lexical corpus observation drift")
    f,_=recalc(obs,cfg)
    return f


def provenance(q, lane, pos):
    if lane=="corpes":
        if q["language"]!="es" or q["source"]!=SID or q["lexical_head"]["pos"]!=pos:
            raise ValueError("reviewed frequency scope identity drift")
        if not q["original_loci"] or any(a[1]!={"noun":"N","adj":"A","verb":"V"}[pos] for a in q["original_loci"]):
            raise ValueError("reviewed POS provenance not present")
        return float(q["typed_corpus_ipm"]),3/7
    if lane=="lexique":
        heads=q["lexical_head_review"]
        if (q["language"]!="fr" or (q["source"],q["source_sha256"])!=(LEXIQUE,LEXIQUE_PIN)
            or len(heads)!=2 or {h.get("role",h["edition"]) for h in heads}!={"supplement","native"}
            or any(h["pos"]!=pos or h["spelling"]!=q["word"] for h in heads)):
            raise ValueError("reviewed French POS head drift")
        loc=q["original_loci"]
        if not loc or any(a[0]<1 or a[1]!={"noun":"NOM","adj":"ADJ","verb":"VER"}[pos] for a in loc):
            raise ValueError("reviewed Lexique original POS drift")
        from decimal import Decimal
        ipm=Decimal(q["typed_corpus_ipm"])
        if ipm!=sum(Decimal(a[2]) for a in loc):
            raise ValueError("reviewed Lexique POS corpus total drift")
        return float(ipm),1/3
    if lane=="bnc_literal":
        from decimal import Decimal, ROUND_HALF_UP
        if (q["language"]!="en" or (q["source"],q["source_sha256"])!=(BNC,BNC_PIN)
            or not q["plural_published_separately"] or q["lexical_head"]["pos"]!=pos or q["raw_pos"]!="SUBST"):
            raise ValueError("reviewed BNC literal noun drift")
        loc,=q["original_loci"]
        ipm=Decimal(q["typed_corpus_ipm"])
        if (loc!=[q["exact_raw_bnc_spelling_tokens"],"SUBST","NN1",q["word"],str(ipm)]
            or q["exact_raw_bnc_spelling_tokens"]<=0 or (Decimal(loc[0])*1_000_000/95796123).quantize(Decimal(".000001"),rounding=ROUND_HALF_UP)!=ipm):
            raise ValueError("reviewed BNC literal token or tag drift")
        return float(ipm),1/3
    if lane=="bnc_context":
        from collections import Counter
        from decimal import Decimal, ROUND_DOWN
        ac=q["original_loci"]
        n=q["exact_context_guarded_tokens"]
        want_pos={"noun":"SUBST","verb":"VERB"}[pos]
        raw_counts={w:c for w,c,_ in q["approved_raw_wordform_contributors"]}
        ipm=Decimal(q["typed_corpus_ipm"])
        if (q["language"]!="en" or (q["source"],q["source_sha256"])!=(BNC,BNC_PIN)
            or not q["archived_reading_guarded_lower_bound_not_frequency"]
            or not 0<n==len(ac)==len({(a["document"],a["byte_offset"]) for a in ac})
            or any(a["pos"]!=want_pos or a["source_wordform_line"]<1 or a["byte_offset"]<0 or not a["manual_reason"] for a in ac)
            or not Counter(a["literal_form"] for a in ac)<=Counter(raw_counts)
            or ipm!=(Decimal(n)*1_000_000/95796123).quantize(Decimal(".000001"),rounding=ROUND_DOWN)):
            raise ValueError("reviewed BNC context evidence drift")
        return float(ipm),1/3
    language=q["language"]
    web=WEB.get(language)
    heads=q["lexical_head_review"]
    editions={"en"} if language=="en" else {"it","it-native"}
    if (not web or (q["source"],q["source_sha256"])!=web[:2]
        or len(heads)!=len(editions) or {h.get("role",h["edition"]) for h in heads}!=editions
        or any(h["pos"]!=pos or h["spelling"]!=q["word"] for h in heads)
        or not q["rank"].isdigit() or int(q["rank"])<1):
        raise ValueError("reviewed lexical unigram provenance drift")
    return float(q["lower_ipm"]),web[2]

def load_frequency_batches(paths, formation_bindings, already_bound, *, provenance_by_scope=None):
    if not paths:return {}
    if not formation_bindings:raise ValueError("reviewed frequencies require validated development model packets")
    result={}; sources={}
    for path in paths:
        raw=Path(path).read_bytes(); lock=APPROVED.get(sha256(raw).hexdigest())
        if lock is None:raise ValueError("reviewed frequency packet not checksum-approved")
        lane,pins,lock=lock
        p=json.loads(raw)
        proved_pins=set(p["model_packet_pins"].values()) if lane in {"corpes","lexique","bnc_literal","bnc_context","ru_dual_pos","dlex_literal"} else {p["model_packet_sha256"]}
        if lane=="lexique" and (p["original_sha256"]!=LEXIQUE_PIN or not p["raw_original_replayed"]):raise ValueError("reviewed Lexique source lock drift")
        if lane=="bnc_literal" and (p["normalizer"]!=95796123 or not p["checked_source_token_counts_only"]):
            raise ValueError("reviewed BNC locked normalizer drift")
        if lane=="bnc_context" and (p["normalizer"]!=95796123 or p["guard_sha256"]!="e88f212e3810eb06faa7ecec603e543ccadb358565cda40825ea15e9e540665f"):
            raise ValueError("reviewed BNC context receipt drift")
        if lane=="ru_dual_pos" and not p["original_archive_replayed"]:raise ValueError("reviewed Russian POS raw evidence absent")
        if lane=="dlex_literal" and (not p["original_archive_replayed"] or p["original_archive_member_crc32"]!="e7b13cf0" or p["original_archive_member"]!="dlex/data/lem.tsv"):
            raise ValueError("reviewed dlexDB original member drift")
        if lane in {"unigram","ru_dual_pos","dlex_literal"} and p["source_lock_sha256"]!=WEB_LOCK:raise ValueError("reviewed unigram source lock drift")
        if any(p[k] for k in ("production_changed","global_representative_certified","applied_to_experimental_registry")) or proved_pins!=pins:
            raise ValueError("reviewed frequency authority or model packet drift")
        seen=set()
        for q in p["rows"]:
            i=q["scope"]
            if i not in lock or i in already_bound or i in result or i not in formation_bindings:
                raise ValueError("frequency scope not newly documented or already bound")
            m=formation_bindings[i]
            if (not q["frequency_is_lemma_not_specific_sense"] or not q["working_only"] or not m["development_only"]
                or any(q[k]!=m[k] for k in ("language","word","family","lexeme","sense"))
                or (q["model"],q["first_component"])!=(m["documented_model"],m["documented_first_component"])):
                raise ValueError("reviewed frequency scope identity drift")
            lo,hi=q["F"]
            if lane in {"ru_dual_pos","dlex_literal"}:
                f=(verified_russian_dual_pos if lane=="ru_dual_pos" else verified_dlex_literal)(q,m,lock[i])
                valid=all(math.isclose(a,b,abs_tol=1e-9,rel_tol=1e-12) for a,b in zip(f,(lo,hi)))
            else:
                ipm,weight=provenance(q,lane,lock[i])
                expected=weight*min(100,100*math.log1p(ipm)/math.log(301))
                valid=math.isfinite(ipm) and ipm>0 and math.isclose(lo,expected,abs_tol=1e-9,rel_tol=1e-12)
            if not (valid and math.isfinite(lo) and math.isfinite(hi)
                    and 0<lo<=hi<=min(100,m["spelling_upper_F"]+1e-8)):
                raise ValueError("reviewed frequency interval conflicts with provenance or spelling cap")
            result[i]=[lo,hi];sources[i]=lane;seen.add(i)
        if seen!=lock.keys():raise ValueError("reviewed frequency packet scope loss")
    if provenance_by_scope is not None:
        provenance_by_scope.update(sources)
    return result
