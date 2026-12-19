from lex import *
import csv

with z.open("posctx.zst", "rt") as f, open("finish/recovered.tsv", "w") as out:
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow("record offset old new form".split())
    for s in f:
        k, t, state, r, id, a, h, x = j.loads(s)
        if state != "hold" or t != "NOUN" or k not in ("primario", "migrante"):
            continue
        w = norm(x[h])
        prev = norm(x[h - 1]) if h else ""
        bag = set(map(norm, x))
        if (
            k == "primario"
            and w == "primarie"
            and prev in {"le", "queste", "quelle", "prossime"}
            and not bag.intersection(
                "scuole scuoletta scuola scolastiche elementari alunni bambini infanzia insegnanti istruzione docenti classi secondarie didattica".split()
            )
        ):
            writer.writerow([id, a, k, "primarie", w])
        if k == "migrante" and (
            (
                w == "migranti"
                and (
                    prev.isdigit()
                    or prev
                    in {
                        "i",
                        "dei",
                        "alcuni",
                        "molti",
                        "altri",
                        "quei",
                        "questi",
                        "tanti",
                        "numerosi",
                        "gli",
                    }
                )
            )
            or (w == "migrante" and prev in {"il", "un", "una", "la", "quel", "questo"})
        ):
            writer.writerow([id, a, k, k, w])
