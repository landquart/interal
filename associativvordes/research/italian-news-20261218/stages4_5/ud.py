from lex import *

ud = Counter()
for db, h in [
    ("ISDT", "2e9fa0a228fb99b38256dfeadf0ffabcc3f1c159255ca7b3850781e3f1e40186"),
    ("VIT", "a1a7daddd398fb106ede4db561a303bd4cf875eb1be1440d44f7e76c70fb0f80"),
]:
    p = db + ".train"
    assert hashlib.file_digest(open(p, "rb"), "sha256").hexdigest() == h
    for line in open(p):
        r = line.split("\t")
        if r[0].isdigit():
            ud[norm(r[2]), r[3], norm(r[1])] += 1
