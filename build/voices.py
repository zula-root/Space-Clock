"""What Apollo crews said, and when, in Houston time.
Run:  python3 -I build/voices.py data-raw/nasa build
Reads NASA's raw air-to-ground transcripts (not copyrighted). Each line there is stamped with the
time since launch, and the launch time is known, so every line has a clock time.

Apollo 11 comes as clean text. Apollo 12 is a scan of typed pages, and the text read out of it has
mistakes, so for a scan only lines whose time stamp reads cleanly and falls in order are kept, and
only lines made of ordinary words. A line from a scan should be checked against the page before it
is shown.

Writes build/voices.tsv (every usable line the crews spoke) and build/voices-for-empty-minutes.txt
(candidates for the minutes that have no launch). The transcripts are only read, never run."""
import sys, re, os, html, datetime, collections
from zoneinfo import ZoneInfo

DATA, HERE = sys.argv[1], sys.argv[2]
HOUSTON = ZoneInfo("America/Chicago")
UTC = datetime.timezone.utc
MISSIONS = [
  {"name": "Apollo 11", "file": "a11transcript_tec.html", "kind": "text", "launch": datetime.datetime(1969, 7, 16, 13, 32, 0, tzinfo=UTC),
   "who": {"CDR": "Neil Armstrong", "CMP": "Michael Collins", "LMP": "Buzz Aldrin"}},
  {"name": "Apollo 12", "file": "as12/as12-tec.txt", "kind": "scan", "launch": datetime.datetime(1969, 11, 14, 16, 22, 0, tzinfo=UTC),
   "who": {"CDR": "Pete Conrad", "CMP": "Richard Gordon", "LMP": "Alan Bean"}},
]

def from_text(path):
    text = html.unescape(re.sub(r"<[^>]+>", "", open(path, encoding="utf-8", errors="replace").read()))
    stamp = re.compile(r"^\s*(\d\d) (\d\d) (\d\d) (\d\d)\s+([A-Z][A-Z0-9/]*)(?:\s*\(([A-Z ]+)\))?\s*$")
    said, cur = [], None
    for line in text.split("\n"):
        line = line.rstrip()
        m = stamp.match(line)
        if m:
            d, h, mi, s = (int(m.group(i)) for i in range(1, 5))
            cur = {"get": datetime.timedelta(days=d, hours=h, minutes=mi, seconds=s), "tag": m.group(5), "words": []}
            said.append(cur)
        elif cur is not None:
            if not line.strip(): continue
            if re.match(r"^\s*(\(GOSS NET|APOLLO 11 AIR|Tape \d|Page \d|END OF TAPE|\*\*\*)", line) or re.match(r"^\s*[A-Z ]+\(REV \d+\)\s*$", line): cur = None; continue
            cur["words"].append(line.strip())
    return said

def from_scan(path):
    """Text read out of a scan. A line is kept only if its stamp is all digits and agrees with the
    stamps around it: within three quarters of an hour of the middle value of its twenty neighbours."""
    stamp = re.compile(r"^\W{0,2}(0\d) (\d\d) (\d\d) (\d\d) (CC|CDR|CMP|LMP)\b(?: \([A-Z ]+\))? ?(.*)$")
    anystamp = re.compile(r"^\W{0,3}[0O]\S ?\S{2} \S{2} \S{2} [A-Z]{2,3}\b")
    found, cur, page = [], None, 0
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip()
        pg = re.match(r"^=== page (\d+) ===", line)
        if pg: page = int(pg.group(1))
        m = stamp.match(line)
        if m:
            d, h, mi, s = (int(m.group(i)) for i in range(1, 5))
            cur = None
            if h < 24 and mi < 60 and s < 60:
                cur = {"get": datetime.timedelta(days=d, hours=h, minutes=mi, seconds=s), "tag": m.group(5), "words": [m.group(6)] if m.group(6) else [], "scan": True, "page": page}
                found.append(cur)
        elif anystamp.match(line) or re.match(r"^(=== page|pages:|Tape \d|Page \d|APOLLO|\(GOSS|END OF)", line.strip()):
            cur = None
        elif cur is not None and line.strip():
            cur["words"].append(line.strip())
    said, near = [], datetime.timedelta(minutes=45)
    for i, x in enumerate(found):
        around = sorted(y["get"] for y in found[max(0, i - 10):i + 11])
        if abs(x["get"] - around[len(around) // 2]) <= near: said.append(x)
    return said

def clock(h, m): return "midnight" if (h, m) == (0, 0) else "noon" if (h, m) == (12, 0) else f"{h % 12 or 12}:{m:02d} {'a.m.' if h < 12 else 'p.m.'}"
def usable(w, scan):
    n = len(w.split())
    if n < 4 or n > 30: return False                      # too short to mean anything, or too long for a clock
    if "..." in w or "- -" in w or w.endswith("-"): return False     # garbled, or cut off
    if len(re.findall(r"\d", w)) > 2: return False        # read-outs of numbers
    if re.search(r"\b(Roger|Okay|Over|Go ahead|Stand by|Say again|Copy)\b[.,]?$", w) and n < 7: return False
    if scan:
        if not re.fullmatch(r"[A-Za-z0-9 ,.'?!;:-]+", w): return False            # stray marks from the scan
        if re.search(r"\b[a-z]+[A-Z]|\b[A-Za-z]*\d[A-Za-z]+\b|\b[b-hj-z]\b", w): return False   # words the scan broke
        if not w[0].isupper() or w[-1] not in ".?!": return False                  # not a whole sentence
    return True

good = []
for M in MISSIONS:
    path = os.path.join(DATA, M["file"])
    if not os.path.exists(path): continue
    said = from_text(path) if M["kind"] == "text" else from_scan(path)
    crew = 0
    for x in said:
        if x["tag"] not in M["who"]: continue
        crew += 1
        words = re.sub(r"\s+", " ", " ".join(x["words"])).strip()
        if M["kind"] == "scan": words = re.sub(r"(\w)- (\w)", r"\1\2", words).replace("Just", "just") if " Just " in words else re.sub(r"(\w)- (\w)", r"\1\2", words)
        if words.isupper():      # the Apollo 11 transcript puts its most famous lines in capitals
            words = words[:1] + words[1:].lower()
            for name in ("Eagle", "Houston", "Tranquility"): words = re.sub(rf"\b{name.lower()}\b", name, words)
        if not usable(words, M["kind"] == "scan"): continue
        t = (M["launch"] + x["get"]).astimezone(HOUSTON)
        secs = int(x["get"].total_seconds())
        good.append({"min": f"{t.hour:02d}:{t.minute:02d}", "clock": clock(t.hour, t.minute), "day": t.strftime("%-d %B %Y"), "who": M["who"][x["tag"]],
                     "words": words, "mission": M["name"], "get": f"{secs // 3600:03d}:{secs % 3600 // 60:02d}:{secs % 60:02d}", "scan": M["kind"] == "scan", "page": x.get("page", "")})
    mine = [g for g in good if g["mission"] == M["name"]]
    print(f"{M['name']}: lines read {len(said)}, spoken by the crew {crew}, short and clear enough for a clock {len(mine)}, minutes of the day covered {len({g['min'] for g in mine})}")

per = collections.defaultdict(list)
for x in good: per[x["min"]].append(x)
print("together: usable lines", len(good), " minutes of the day (Houston time) with at least one:", len(per), "of 1440")
with open(os.path.join(HERE, "voices.tsv"), "w", encoding="utf-8") as f:
    f.write("# minute (Houston)\tmission\tday\tspeaker\twords\ttime since launch\tpage of the scan to check it against\n")
    for x in sorted(good, key=lambda x: (x["min"], x["mission"], x["get"])): f.write(f"{x['min']}\t{x['mission']}\t{x['day']}\t{x['who']}\t{x['words']}\t{x['get']}\t{x['page']}\n")

rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(HERE, "sentences.tsv"), encoding="utf-8") if not l.startswith("#")]
have = {r[0] for r in rows}
rocket_only = {r[0] for r in rows if r[2] == "research rocket"} - {r[0] for r in rows if r[2] == "launch"}
empty = sorted({f"{m // 60:02d}:{m % 60:02d}" for m in range(1440)} - have)
print("empty minutes on the Space Clock:", len(empty), " with something a crew said:", sum(1 for m in empty if m in per), " without:", [m for m in empty if m not in per])
print("research-rocket minutes where a crew also said something:", len(rocket_only & set(per)), "of", len(rocket_only))
with open(os.path.join(HERE, "voices-for-empty-minutes.txt"), "w", encoding="utf-8") as f:
    f.write("Things Apollo crews said at the minutes the Space Clock has no launch for.\nHouston time. Pick one for each minute, or none.\nLines marked (scan) were read by machine from a typed page and should be checked against it.\n")
    for m in empty:
        f.write(f"\n{m}\n")
        for x in per.get(m, [])[:10]: f.write(f"   {x['who']}, {x['mission']}, {x['day']}{' (scan)' if x['scan'] else ''}: \"{x['words']}\"\n")
        if m not in per: f.write("   (nothing usable was said at this minute)\n")
by_hour = collections.Counter(m[:2] for m in ({f"{h:02d}:{mi:02d}" for h in range(24) for mi in range(60)} - set(per)))
print("minutes with no crew line, by hour of the day:", [by_hour[f"{h:02d}"] for h in range(24)])
