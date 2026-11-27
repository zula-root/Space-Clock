"""Turns the launch log into the Space Clock's sentences.
Run:  python3 -I build/make.py data-raw/gcat   (writes build/sentences.tsv and prints a summary)

What goes in: successful launches to orbit or to deep space, timed to the minute.
What stays out: launches in left-out.tsv, any launch that carried a defence satellite, and any
launch the payload list does not yet say anything about (so nothing slips in unchecked).

A minute that no such launch falls on is given, where there is one, a research rocket that did not
go to orbit: only rockets flown by civil space agencies, on science flights, from the sites in
places.tsv. Minutes that have a launch to orbit show no research rockets.

Some of those minutes instead show something an Apollo crew said at that minute, Houston time: the
lines chosen by hand in picks.tsv and approved by Zula, taken from voices.tsv (made by voices.py).
A crew line takes the place of any research rocket at its minute.
Each launch is put in the local time of its launch site, and filed under that minute of the day.
The lists are data from elsewhere: they are only read, never run."""
import sys, re, os, collections, datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1]

def read(path):
    head, rows = None, []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("#"):
            if head is None: head = line.lstrip("#").split("\t")
            continue
        f = [x.strip() for x in line.split("\t")]
        if len(f) >= len(head) - 2: rows.append(dict(zip(head, f + [""] * 3)))
    return rows
def notes(path):
    return [l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")]

launches = read(os.path.join(DATA, "launch.tsv"))
payloads = read(os.path.join(DATA, "psatcat.tsv"))
left_out = {f[0] for f in notes(os.path.join(HERE, "left-out.tsv"))}
places = {f[0]: {"place": f[1], "country": f[2], "zone": f[3], "how": f[4] if len(f) > 4 else ""} for f in notes(os.path.join(HERE, "places.tsv"))}

def tag_of(piece):
    """Which launch a payload rode on: "1981-092A" -> "1981-092"; "1957 ALP 2" -> "1957 ALP"; "1962 B PI 1" -> "1962 B PI"."""
    m = re.match(r"^(\d{4}-\d{3})", piece)
    return m.group(1) if m else re.sub(r" \d+$", "", piece)
defence = {tag_of(p["Piece"]) for p in payloads if "D" in p["Class"]}
known = {tag_of(p["Piece"]) for p in payloads}      # launches the payload list says something about
carried = collections.defaultdict(list)
for p in payloads: carried[tag_of(p["Piece"])].append(p["Name"])

PLANES = {"L-1011", "NB-52B", "B-52", "COSMIC GIRL", "F-15"}      # the rocket was dropped from an aircraft
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
when = re.compile(r"^(\d{4}) (\w{3}) ?\s?(\d{1,2}) (\d{2})(\d{2})(?::(\d{2}))?$")
def say(h, m):
    if (h, m) == (0, 0): return "midnight"
    if (h, m) == (12, 0): return "noon"
    return f"{h % 12 or 12}:{m:02d} {'a.m.' if h < 12 else 'p.m.'}"

out, skipped = [], collections.Counter()
for r in launches:
    if r["LaunchCode"] not in ("OS", "DS"): continue      # reached orbit, or left for deep space
    m = when.match(re.sub(r"\s+", " ", r["Launch_Date"]))
    if not m: skipped["no time to the minute"] += 1; continue
    if r["Launch_Tag"] in left_out: skipped["on the left-out list"] += 1; continue
    if r["Launch_Tag"] in defence: skipped["carried a defence satellite"] += 1; continue
    if r["Launch_Tag"] not in known: skipped["the payload list does not yet say what it carried"] += 1; continue
    p = places.get(r["Launch_Site"])
    if not p: skipped["site not in places.tsv: " + r["Launch_Site"]] += 1; continue
    utc = datetime.datetime(int(m[1]), MON[m[2]], int(m[3]), int(m[4]), int(m[5]), tzinfo=datetime.timezone.utc)
    t = utc.astimezone(ZoneInfo(p["zone"]))
    name = r["Flight"] if r["Flight"] not in ("", "-") else r["Mission"]
    if r["LV_Type"] == "Space Shuttle" and r["Flight_ID"].startswith("STS-"): name = r["Flight_ID"]      # a Shuttle flight goes by its number
    plane = r["Platform"] in PLANES
    if plane: left = f"was launched from a plane out of {p['place']}"
    elif p["how"] == "sea": left = f"lifted off from {p['place']}" if p["place"].startswith("the San") else f"lifted off from a ship in {p['place']}"
    else: left = f"lifted off from {p['place']}"
    out.append({"min": t.hour * 60 + t.minute, "time": say(t.hour, t.minute), "name": name, "left": left,
                "rocket": r["LV_Type"], "place": p["place"], "country": p["country"], "year": str(t.year),
                "tag": r["Launch_Tag"], "mission": r["Mission"], "flight_id": r["Flight_ID"], "payloads": carried.get(r["Launch_Tag"], [])})

for x in out: x["kind"] = "launch"; x["what"] = ""

# Research rockets, for the minutes no launch falls on.
CIVIL = {"GSFC", "WFF", "WFC", "JPL", "ARC", "MSFC", "DLR", "DFVLR", "ISAS", "NASDA", "JAXA", "ISRO", "CNES", "ESRO", "ESA", "SSC", "NRCC", "SRC", "JMA", "SUI", "CSA", "INPE", "ASI", "NSC"}
SCIENCE = re.compile(r"Astron|Solar|Aeron|Ionos|Auror|Plasma|Micrograv|Meteo|Magnetosph|Atmospheric|Fields|Eclipse|Edu|CR\b|Meteorites|Ozone", re.I)
NOT_SCIENCE = re.compile(r"Test|Target|Nuclear|Hypersonic|Reentry|Military|Missile|Weapon", re.I)
WHAT = [(r"XR Astron", "X-ray astronomy"), (r"UV Astron", "ultraviolet astronomy"), (r"IR Astron", "infrared astronomy"), (r"Astron", "astronomy"),
        (r"Solar", "the Sun"), (r"Auror", "the aurora"), (r"Ionos", "the ionosphere"), (r"Plasma|Magnetosph|Fields", "space plasma"),
        (r"Meteo", "weather"), (r"Micrograv", "microgravity"), (r"Ozone", "ozone"), (r"Aeron|Atmospheric", "the upper atmosphere"),
        (r"Eclipse", "an eclipse"), (r"CR\b", "cosmic rays"), (r"Meteorites", "meteor dust"), (r"Edu", "a student experiment")]
def a(word):
    first = word.split()[0]
    acronym = bool(re.match(r"^[A-Z0-9]+(-|$)", first)) and len(re.sub(r"[^A-Z]", "", first)) <= 4
    return "an" if (first[:1] in "AEIO" or (acronym and first[:1] in "AEFHILMNORSX")) else "a"
taken = {x["min"] for x in out}
rockets = []
for r in launches:
    if r["LaunchCode"][:1] not in "SAH" or r["LaunchCode"][1:2] != "S": continue
    m = when.match(re.sub(r"\s+", " ", r["Launch_Date"]))
    if not m or not set(re.split(r"[/ ]", r["Agency"])) <= CIVIL: continue
    if not SCIENCE.search(r["Category"]) or NOT_SCIENCE.search(r["Category"]): continue
    p = places.get(r["Launch_Site"])
    if not p or r["Platform"] not in ("", "-"): continue
    t = datetime.datetime(int(m[1]), MON[m[2]], int(m[3]), int(m[4]), int(m[5]), tzinfo=datetime.timezone.utc).astimezone(ZoneInfo(p["zone"]))
    mn = t.hour * 60 + t.minute
    if mn in taken: continue
    what = next((words for pat, words in WHAT if re.search(pat, r["Category"], re.I)), "")
    rockets.append({"min": mn, "time": say(t.hour, t.minute), "name": f"{a(r['LV_Type'])} {r['LV_Type']} research rocket", "left": f"lifted off from {p['place']}",
                    "rocket": r["LV_Type"], "place": p["place"], "country": p["country"], "year": str(t.year), "tag": r["Launch_Tag"], "kind": "research rocket", "what": what})
# What the crews said, for the minutes picked by hand.
crew = []
picks_path, voices_path = os.path.join(HERE, "picks.tsv"), os.path.join(HERE, "voices.tsv")
if os.path.exists(picks_path) and os.path.exists(voices_path):
    said = collections.defaultdict(list)
    for f in notes(voices_path): said[f[0]].append(f)
    for pick in notes(picks_path):
        hhmm, start = pick[0], pick[1]
        mn = int(hhmm[:2]) * 60 + int(hhmm[3:])
        assert mn not in taken, f"{hhmm} has a launch to orbit; a crew line does not belong there"
        if start.startswith("="):      # typed by hand from the scanned page
            who, mission, day, page, words = [x.strip() for x in start[1:].split("|")]
        else:
            hit = [f for f in said[hhmm] if f[4].startswith(start)]
            assert hit, f"picks.tsv: nothing at {hhmm} begins {start!r}"
            mission, day, who, words = hit[0][1], hit[0][2], hit[0][3], hit[0][4]
        crew.append({"min": mn, "sentence": f"At {say(mn // 60, mn % 60)}, {who} said, “{words}”", "kind": "crew", "under": f"{mission} · {day} · Houston time", "year": day[-4:], "tag": mission})
spoken = {x["min"] for x in crew}
rockets = [x for x in rockets if x["min"] not in spoken]

for x in out: x["sentence"] = f"At {x['time']}, {x['name']} {x['left']}."; x["under"] = " · ".join(v for v in (x["rocket"], x["place"], "" if x["country"] == "at sea" else x["country"], x["year"]) if v)
for x in rockets: x["sentence"] = f"At {x['time']}, {x['name']} {x['left']}."; x["under"] = " · ".join(v for v in (("Studying " + x["what"]) if x["what"] else "", x["place"], x["country"], x["year"]) if v)
out += rockets + crew
ORDER = {"launch": 0, "crew": 1, "research rocket": 2}
out.sort(key=lambda x: (x["min"], ORDER[x["kind"]], x["year"]))
with open(os.path.join(HERE, "sentences.tsv"), "w", encoding="utf-8") as f:
    f.write("# minute\tsentence\tkind\tthe small line underneath\ttag\n")
    for x in out:
        f.write(f"{x['min'] // 60:02d}:{x['min'] % 60:02d}\t{x['sentence']}\t{x['kind']}\t{x['under']}\t{x['tag']}\n")

per = collections.Counter(x["min"] for x in out)
print("sentences written:", len(out), " launches:", sum(1 for x in out if x["kind"] == "launch"), " crew lines:", len(crew), " research rockets:", len(rockets))
print("minutes that show a crew line:", len(spoken), " minutes that show a research rocket:", len({x["min"] for x in rockets}))
print("left out:", dict(skipped))
print("minutes of the day with something to show:", len(per), "of 1440; empty:", 1440 - len(per))
print("  with one launch:", sum(1 for v in per.values() if v == 1), " with 2-4:", sum(1 for v in per.values() if 2 <= v <= 4), " with 5 or more:", sum(1 for v in per.values() if v >= 5))
by_hour = collections.Counter()
for mnt in range(1440):
    if mnt not in per: by_hour[mnt // 60] += 1
print("empty minutes by hour of the day:", [by_hour[h] for h in range(24)])
print("by decade:", sorted(collections.Counter(x["year"][:3] + "0s" for x in out).items()))
print("still empty:", " ".join(f"{m // 60:02d}:{m % 60:02d}" for m in range(1440) if m not in per))
