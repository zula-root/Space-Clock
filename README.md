# Space Clock

A clock made of rocket launches. For every minute of the day it shows a real
rocket that lifted off at exactly that minute, by the clock at its launch
site.

It is one of three **Sentence Clocks**. The others are the
[Transit Clock](https://github.com/zula-root/Transit-Clock), which tells the
time in real train departures, and the
[Docket Clock](https://github.com/zula-root/Docket-Clock), which tells it in
sentences from court opinions. A switch at the foot of each page leads to the
others.

> At **9:32 a.m.**, Apollo 11 lifted off from Kennedy Space Center.
>
> Saturn V · Kennedy Space Center · United States · 1969

**Live:** https://zula-root.github.io/Space-Clock/

## What is on the page

- **The sentence**, with the time under a stroke of highlighter.
- **A small line of facts**: the rocket, the place, the country and the year.
- **The Earth's horizon at night**, seen from above the place the sentence is
  about. When the sentence changes, the Earth slides round underneath until
  the new place is in the middle of the ground. A mark blinks on the place,
  with its name. For a long way round, the view rises on the way and comes
  back down.
- **Another**, when more than one rocket has left at that minute.

The arrow keys step through the day, and Escape comes back to now.

## Where the sentences come from

There are three kinds, 3,813 sentences in all.

- **3,428 launches** to orbit or to deep space, from Jonathan McDowell's
  [General Catalog of Artificial Space Objects](https://planet4589.org/space/gcat/).
  Each one is put in the local time of its launch site.
- **39 things Apollo astronauts said**, from NASA's air-to-ground transcripts
  of Apollo 11 and Apollo 12, at the minute they said them by the clock in
  Houston. These fill minutes at which no rocket has gone to orbit. Each was
  chosen and read by hand. They are listed in
  [build/picks.tsv](build/picks.tsv).
- **346 research rockets** that went up and came back without reaching orbit.
  They are shown only at minutes with no launch to orbit and no astronaut's
  line, and only when a civil space agency flew them for science.

Together they cover 1,424 of the day's 1,440 minutes. The other sixteen are
left empty. There the clock says so, and offers three good minutes to go to
instead.

The launch sentences are written by a script from the catalogue's own names.
So some read like a catalogue: the first satellite appears under its factory
name, PS-1, not as Sputnik.

Every sentence is in [build/sentences.tsv](build/sentences.tsv), in clock
order. If one of them should not be there, please open an issue.

## What is left out

- Launches that failed.
- Flights on which the crew died. They are listed in
  [build/left-out.tsv](build/left-out.tsv).
- Launches from North Korea and Iran, listed in the same file.
- Any launch that carried a defence satellite.
- Any launch whose payload the catalogue does not describe, so that nothing
  goes in unchecked.

## The picture

The picture is drawn by the graphics card, in `graphics/horizon.js`. The
shape of the land is real: it is the same coastline file the Transit Clock
draws its map from. The cloud, the lights of towns and the colours are made
up by the code, so the picture is a likeness, not a photograph. The sunrise
is always on the right.

## Put it on a phone or a tablet

The page is built to be left running on a stand. The **Add to your device**
button at the top of the page gives the steps for whichever device it is
opened on.

On a small, wide screen the clock switches to its **stand face** by itself:
only the sentence, set as large as will fit, the small line under it, and the
time in the corner.

These options go on the end of the address:

| Add this | What it does |
| --- | --- |
| `?theme=dark` or `?theme=light` | Holds one theme whatever the device is set to. |
| `?at=09:32` | Holds the clock at one minute, to share a single sentence. |
| `?face=stand` | The stand face on any screen. `?face=full` keeps the whole page. |
| `?graphic=none` | The sentence alone, with no picture. |

## Run it locally

The page loads its data with `fetch`, so serve the folder instead of opening
the file:

```
python3 -m http.server
```

Then open http://localhost:8000.

## How the data is made

Nothing here needs a build step. The scripts in `build/` only matter if you
want to make the data again. They use Python 3.9 or later and nothing outside
the standard library.

The lists they read are not in this repository. Put GCAT's `launch.tsv`,
`psatcat.tsv` and `sites.tsv` in `data-raw/gcat/`, and NASA's Apollo 11 and
Apollo 12 air-to-ground transcripts in `data-raw/nasa/`. Then:

```
python3 -I build/voices.py data-raw/nasa build
python3 -I build/make.py data-raw/gcat
python3 -I build/page-data.py build data
python3 -I build/places-json.py data-raw/gcat build data
```

- **`build/voices.py`** reads the transcripts and gives every line a Houston
  clock time. The Apollo 12 transcript is a scan of typed pages;
  `build/pdftext.js` reads the text out of it, and `build/pdfpage.js` draws
  one page as a picture, to check a line against the scan.
- **`build/make.py`** writes `build/sentences.tsv` from the launch log, the
  left-out list, the place list and the chosen astronauts' lines.
- **`build/page-data.py`** writes the page's hourly files in `data/`.
- **`build/places-json.py`** writes `data/places.json`, where each place is
  on the Earth, for the picture.

Three lists were made by hand: `build/places.tsv` (each launch site as a
place name and a time zone), `build/left-out.tsv` and `build/picks.tsv`.

## Files

```
index.html            the clock: markup, styles and script in one file
graphics/horizon.js   the picture of the Earth's horizon
data/00.json … 23     one file per hour: the sentences for each minute
data/index.json       how many launches lifted off at each minute
data/places.json      where each place is, for the picture
data/land.json        coastlines, for the picture
build/                the scripts, the hand-made lists, and every sentence shown
manifest.webmanifest  lets a phone install it to the Home Screen
icon.svg, icon-*.png  the icon
```

## Credits

- Launches: McDowell, Jonathan C., 2020. General Catalog of Artificial Space
  Objects, https://planet4589.org/space/gcat. Used under its Creative Commons
  CC-BY licence.
- Astronauts' words: NASA's air-to-ground transcripts of Apollo 11 and
  Apollo 12.
- The idea of a clock made of sentences: the
  [literary clock](https://literature-clock.jenevoldsen.com/), by the
  Guardian's readers, Jaap Meijers and Johannes Enevoldsen.
- Type: Newsreader, Overpass and Overpass Mono.
