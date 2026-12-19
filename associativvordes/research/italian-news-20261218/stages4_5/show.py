import csv, collections


def tsv(name):
    return csv.DictReader(open("output/" + name + ".tsv"), delimiter="\t")


cases = {r["lemma"]: r for r in tsv("unresolved") if r["reason"] != "pending_only"}
et = collections.defaultdict(list)
for r in tsv("etymology"):
    et[r["lemma"], r["upos"]].append(r)
if __name__ == "__main__":
    for l, r in cases.items():
        if r["reason"] != "etymology":
            continue
        print(
            l,
            r["top_pos"],
            r["kept_top"],
            "|".join(
                x["group"] + ":" + (x["gloss_preview"] or x["etymology_excerpt"])[:22]
                for x in et[l, r["top_pos"]]
            ),
        )
