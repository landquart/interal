"""Conservative source-native wordform envelope for one recorded DE rival."""
from pathlib import Path
import collections,hashlib,json,re,sqlite3,sys,unicodedata
from decimal import ROUND_CEILING
from read_public_7z import member_bytes
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import RANKS,documented,need,J,sha,recalc,quant,count_ipm

EVENT="stage643_owner_postroot_batch_model_split_history"
ARCH="stage643_original_cap_model_disposition"
POOL="stage643_current_recorded_pool"
FLAG="new_or_changed_model_competitor_coverage_requires_recheck"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
GOOD="unique_in_documented_and_current_recorded_pool"
OLD="stage643:model:ven:de:prefix:together:con"
TARGET="stage643:model:ven:de:latin-pivot:conventio"
WEB="de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
SUB="de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json"
WEB_ORIG="1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c"
WEB_BODY="0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d"
SUB_ORIG="a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc"
APP_PINS={WEB:"3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289",
          SUB:"9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2"}
WEB_DEN=1146309487
SUB_DEN=155349177
PAT_B=re.compile(rb'[kc]onven(?:ie|i)r',re.I)
PAT_S=re.compile(r'[kc]onven(?:ie|i)r')
ARCH_PINS=["f976fd3030cf5a249740358fe6ad53bbf1c259a84d02c08f64f9916b3bac5987",
           "8e38649ef127f611aeaff1651c4f3704dd96ad014cf90177f0767b8786b6cf1f"]

def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
def h(p):return hashlib.sha256(p.encode()).hexdigest()
def get(c,q,a,pin=None):
    rows=c.execute(q,a).fetchall()
    need(len(rows)==1,"not an exact archived row")
    s=rows[0][0];need(pin is None or h(s)==pin,"source row changed");return json.loads(s)

def scan(web,sub,approved):
    need(sha(web)==WEB_ORIG and sha(sub)==SUB_ORIG,"original raw source lock")
    for s,k in APP_PINS.items():need(sha(approved/s)==k,"approved source lock")
    digest=hashlib.sha256();rest=b'';n=mass=0;ws=[]
    for buf in member_bytes(web):
        digest.update(buf)
        lines=(rest+buf).split(b'\n')
        rest=lines.pop()
        for line in lines:
            x,w=line.rstrip(b'\r').split(b'\t',1)
            n+=1;q=int(x);mass+=q
            if PAT_B.search(w):ws.append([n,w.decode('latin1'),q])
    need(not rest.strip() and (n,mass,digest.hexdigest())==(14793403,1627169557,WEB_BODY),"full original web body census")
    sub_rows=[];den=0
    with sub.open(encoding="utf-8") as f:
        for i,line in enumerate(f,1):
            w,q=line.rstrip().rsplit(maxsplit=1);q=int(q);v=w.lower().strip()
            if v.isalpha() and len(v)<=45:den+=q
            k="".join(ch for ch in unicodedata.normalize("NFKC",w.casefold()) if ch.isalpha())
            if PAT_S.search(k):sub_rows.append([i,w,q])
    need((i,den)==(1157685,SUB_DEN),"full original subtitle census")
    w0=sum(x[2] for x in ws);s0=sum(x[2] for x in sub_rows)
    need(w0>0 and s0>0 and any(x[1]=="konvenieren" for x in ws) and any(x[1]=="konvenieren" for x in sub_rows),
         "positive literal core evidence")
    k=collections.Counter()
    for _,w,v in sub_rows:k[w.lower().strip()]+=v
    # Account for the per-key quantization of the historical subtitle producer.
    sub_up=max(quant(count_ipm(s0,den),ROUND_CEILING),
               round(sum(quant(count_ipm(x,den),ROUND_CEILING) for x in k.values()),6))
    return dict(web_hash=WEB_ORIG,web_body=WEB_BODY,web_rows=n,web_token_count=mass,web_denominator=WEB_DEN,
                web_stem_matches=ws,web_stem_count=w0,web_upper=quant(count_ipm(max(99,w0),WEB_DEN),ROUND_CEILING),
                sub_hash=SUB_ORIG,sub_rows=i,sub_denominator=den,sub_stem_matches=sub_rows,sub_stem_count=s0,
                sub_upper=sub_up,approved_source_pins=APP_PINS,
                scope="normalized recorded spelling/inflection superset; does not allocate any sense or type a bare archive literal")

def compile(c,source):
    need(source["web_upper"]>0 and source["sub_upper"]>0,"invalid source envelopes")
    cfg={s:{"category":cat} for s,cat,dig in c.execute("SELECT id,category,sha256 FROM ipm_source WHERE language='de' AND available=1")
         if s not in APP_PINS or dig==APP_PINS[s]}
    need(len(cfg)==4 and cfg[WEB]["category"]=="web" and cfg[SUB]["category"]=="subtitles","source roster or category changed")
    ips={s:[0,(source["web_upper"] if s==WEB else source["sub_upper"] if s==SUB else None)] for s in cfg}
    F,cats=recalc(cfg,ips)
    need(F[0]==0 and cats["normative"]["mean_IPM"]==[0,None],"uncertain normative category must remain unbounded")
    event=get(c,f"SELECT payload FROM {EVENT} WHERE revision=126 AND legacy_model=?",(OLD,),
              "e26622e10a32a9aaacc7b480d50721ee983b5718b83662e9bcaeb5a43bbad2d6")
    need(c.execute(f"SELECT revision FROM {EVENT} WHERE legacy_model=?",(OLD,)).fetchall()==[(126,)]
         and event["authority"]=="user_direct_correction" and event["legacy_model_survives"]
         and not event["archived_original_competitors_require_scope_routing"] and not event["comparator_arrays_copied_to_children"]
         and not event["suspended_scope_locks_kept_on_legacy"],"owner membership history changed")
    exact={}
    q="""SELECT b.model_id,m.lexeme_id,m.sense_id,i.word FROM binding b JOIN membership m ON b.membership_id=m.id
        JOIN lexical_identity i ON i.id=m.lexeme_id WHERE m.id=?"""
    for sc,m in event["exact_scope_routing"].items():
        z=event["original_admitted_binding_locks"][sc]
        ids=(z["lexeme"],z["sense"],z["word"])
        need(c.execute(q,(sc,)).fetchall()==[(m,*ids)],"scope identity drift")
        if m==TARGET:exact[sc]=list(ids)
    need(set(exact)=={sc for sc, in c.execute("SELECT membership_id FROM binding WHERE model_id=?",(TARGET,))},
         "current child membership not fully accounted")
    q="SELECT payload FROM stage643_v34_verified_national_scoped_compound_readings WHERE model=? AND reference=? AND reading=?"
    v=get(c,q,(OLD,"konvenieren","de-untyped-lookup:konvenieren"),
          "906935e5b9c6e16d823ac4e91c13fce4642ffab351ff85372465b99f760ec454")
    need(v["original_rank_reference_kept_untyped"] and not v["membership_admitted"] and v["other_readings_remain_open"],
         "bare archive decision changed")
    dd="c30d366f5462a7326f2b2b28647f7e3705c386d46c285e1f12fde74b193e6709"
    z=get(c,"SELECT payload FROM stage643_v181_reconciled_census WHERE id=?",(dd,),
          "f9d144191cde24e6bab4a258cc9de3856b46424e8e70d444f3322ec4bd2c6895")
    need(z["v181_whole_typed_model"]==TARGET and z["reference"]=="unkonventionell\tadj" and not z["supplementary_slots"]
         and z["source_articles"]==1 and len(z["slots"])==2 and all(x["model"]==TARGET and not x["holds"] for x in z["slots"]),
         "documented other archive reference changed")
    need(c.execute("SELECT id FROM stage643_v181_reconciled_census WHERE instr(payload,?)>0",('"'+TARGET+'"',)).fetchall()==[(dd,)],
         "untracked child contender")
    for tab in ("residual","direct_model_review","direct_preferred_model"):
        need(not c.execute(f"SELECT 1 FROM {tab} WHERE instr(payload,?)>0 LIMIT 1",('"'+TARGET+'"',)).fetchone(),
             "additional unresolved child scope")
    result=[]
    for t,ap in zip(RANKS,ARCH_PINS,strict=True):
        a=get(c,f"SELECT payload FROM {ARCH} WHERE rank_table=? AND model=?",(t,OLD),ap)
        p0=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,OLD))
        p1=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,TARGET))
        e=a["recorded_competitors"]
        need([w[1] for w in p0["recorded_competitors"]]==["konvenieren"] and
             [w[1] for w in p1["recorded_competitors"]]==["unkonventionell\tadj"] and
             collections.Counter(map(tuple,e))==collections.Counter(map(tuple,p0["recorded_competitors"]+p1["recorded_competitors"])) and
             json.loads(event["original_rank"][t][1])["recorded_competitors"]==e,"archived spelling edges lost or changed")
        rank=get(c,f"SELECT payload FROM {t} WHERE model=?",(TARGET,))
        ds={x["lexeme"]:x["F"] for x in rank["documented_candidates"]}
        need(set(ds)=={x[0] for x in exact.values()} and len(ds)==len(rank["documented_candidates"]),"child candidate mismatch")
        winF,poss,w=documented(ds);live=p1["recorded_competitors"]
        M=max([F[1]]+[u[-1] for u in live])
        need(rank[FLAG] and rank[STRICT] is None and not rank["open_internal_competitors"] and not rank["open_prior_competitors"]
             and sorted(map(tuple,rank["open_external_competitors"]))==sorted((x[1],x[2]) for x in live)
             and p1["strict_recorded_representative"] is None and poss==p1["possible_documented_representatives"]
             and w=="et11:lexeme:1025"==rank["documented_representative"]==p1["documented_representative"]
             and winF==rank["frequency_bounds"] and p1["representative_F_lower"]==winF[0] and M<winF[0],
             "child exact strict choice not verified")
        result.append(dict(rank_table=t,model=TARGET,winner=w,F=winF,current_retained=live,parent_retained=p0["recorded_competitors"],
                           maximum_possible_F=M,old_archive_sha256=ap,exact_scopes=exact))
    return dict(models=result,native_sources=source,konvenieren_possible_F=F,normative_stays_unknown=True,
                original_literal_retained_untyped=True,global_certified=False)

if __name__=="__main__":
    db,web,sub,approved,out=map(Path,sys.argv[1:])
    native=scan(web,sub,approved)
    with ro(db) as c:y=compile(c,native)
    out.write_text(json.dumps(y,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(J([dict(t=z["rank_table"],F=z["F"],winner=z["winner"],max=z["maximum_possible_F"]) for z in y["models"]]))
