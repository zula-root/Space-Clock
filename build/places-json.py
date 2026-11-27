"""Writes data/places.json: where on the Earth each place named on the clock is, for the picture.
Run:  python3 -I build/places-json.py data-raw/gcat build data
data/places.json  { "place name": [latitude, longitude, country] }

The place names and countries are the ones in places.tsv. The positions come from the GCAT site
list (sites.tsv): a place takes the position of the first of its site codes that has one. Mission
Control in Houston is not a launch site, so its position is written here by hand.
The lists are data from elsewhere: they are only read, never run."""
import sys, os, json
GCAT, BUILD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

where = {}                                   # site code -> (latitude, longitude)
head = None
for line in open(os.path.join(GCAT, "sites.tsv"), encoding="utf-8", errors="replace"):
    line = line.rstrip("\n")
    if line.startswith("#"):
        if head is None: head = line.lstrip("#").split("\t")
        continue
    f = dict(zip(head, [x.strip() for x in line.split("\t")]))
    try: where[f["Site"]] = (float(f["Latitude"]), float(f["Longitude"]))
    except (KeyError, ValueError): pass

places = {}
for line in open(os.path.join(BUILD, "places.tsv"), encoding="utf-8"):
    if line.startswith("#") or not line.strip(): continue
    code, place, country = line.rstrip("\n").split("\t")[:3]
    if place not in places and code in where:
        lat, lon = where[code]
        places[place] = [round(lat, 2), round(lon, 2), "" if country == "at sea" else country]   # the ocean needs no second line
places["Mission Control, Houston"] = [29.56, -95.09, "United States"]

json.dump(places, open(os.path.join(OUT, "places.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(places), "places")
