"""Writes the Space Clock page's data files from sentences.tsv.
Run:  python3 -I build/page-data.py build data
data/HH.json    { "HH:MM": [ { b, a, k, u } ] }   the sentence is b + the time + a, so the page can write
                the time the way the reader's own clock does; k is launch, crew or rocket; u is the
                small line underneath.
data/index.json { "counts": [1440 numbers] }       how many launches lifted off at each minute."""
import sys, os, json, collections
SRC, OUT = sys.argv[1], sys.argv[2]
def clock(m):
    h, mi = m // 60, m % 60
    return "midnight" if (h, mi) == (0, 0) else "noon" if (h, mi) == (12, 0) else f"{h % 12 or 12}:{mi:02d} {'a.m.' if h < 12 else 'p.m.'}"
hours = collections.defaultdict(lambda: collections.defaultdict(list))
counts = [0] * 1440
for line in open(os.path.join(SRC, "sentences.tsv"), encoding="utf-8"):
    if line.startswith("#"): continue
    hhmm, sentence, kind, under, tag = line.rstrip("\n").split("\t")
    m = int(hhmm[:2]) * 60 + int(hhmm[3:])
    lead = "At " + clock(m)
    assert sentence.startswith(lead), (hhmm, sentence[:40])
    hours[hhmm[:2]][hhmm].append({"b": "At ", "a": sentence[len(lead):], "k": {"research rocket": "rocket"}.get(kind, kind), "u": under})
    counts[m] += 1
os.makedirs(OUT, exist_ok=True)
for h in range(24):
    json.dump(hours[f"{h:02d}"], open(os.path.join(OUT, f"{h:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump({"counts": counts}, open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"), separators=(",", ":"))
print("minutes with something:", sum(1 for c in counts if c), " sentences:", sum(counts))
