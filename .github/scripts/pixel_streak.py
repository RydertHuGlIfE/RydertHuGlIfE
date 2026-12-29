"""Turn GitHub Readme Streak Stats' daily JSON into two stand-alone SVG cards."""

from datetime import date
from html import escape
import json
from pathlib import Path
import re
import sys

# Seven rows of five bits per glyph, using the same lettering as the profile.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_>:!+/&%?", [
    "0e11111f111111", "1e11111e11111e", "0f10101010100f", "1e11111111111e",
    "1f10101e10101f", "1f10101e101010", "0f10101711110f", "1111111f111111",
    "0e04040404040e", "0702020212120c", "11121418141211", "1010101010101f",
    "111b1515111111", "11191513111111", "0e11111111110e", "1e11111e101010",
    "0e11111115120d", "1e11111e141211", "0f10100e01011e", "1f040404040404",
    "1111111111110e", "11111111110a04", "1111111515150a", "11110a040a1111",
    "11110a04040404", "1f01020408101f", "0e11131519110e", "040c040404040e",
    "0e11010204081f", "1e01010e01011e", "02060a121f0202", "1f10101e01011e",
    "0e10101e11110e", "1f010204080808", "0e11110e11110e", "0e11110f01010e",
    "00000000000606", "0000001f000000", "0000000000001f", "10080402040810",
    "00040400040400", "04040404040004", "0004041f040400", "01010204081010",
    "0c12140c15120d", "19190204081313", "0e110102040004",
]))
COLORS = {"g": "#74efca", "t": "#40adac", "l": "#bd9afe", "v": "#8764c5",
          "w": "#fff1cd", "y": "#ffce65", "o": "#fb8c4a", "p": "#fc627e"}
ICONS = [
    """
    .............
    .........ggg.
    .........ggg.
    .........ggg.
    .....ggg.ttt.
    .....ggg.ggg.
    .....ttt.ggg.
    .lll.ggg.ttt.
    .lll.ggg.ggg.
    .vvv.ttt.ggg.
    .lll.ggg.ttt.
    .lll.ggg.ggg.
    .............
    """,
    """
    ......p......
    ......pp.....
    .....pop.....
    .....poop....
    ..p.pooop.p..
    ..ppoooypop..
    .ppoooyyoopp.
    .pooyyyyooop.
    .pooyywwyyop.
    .ppoywwwwyop.
    ..poywwwwyp..
    ...poyyyop...
    .....ppp.....
    """,
    """
    ...wwwwyyy...
    .yyywyyyyyyy.
    .y.ywyyyo.oy.
    .y.yyyyo..oy.
    .y.yyyyyo.oy.
    .oyoyyyyooyy.
    ..oooyyyooo..
    .....oyo.....
    ......y......
    .....oyo.....
    ....yyyyy....
    ...vvvvvvv...
    ...lllllll...
    """,
]


def path(color, d):
    return f'<path fill="{color}" d="{d}"/>'


def sprite(pattern, x, y, unit=3):
    paths = {}
    for j, row in enumerate(pattern.split()):
        for i, mark in enumerate(row):
            if mark != ".":
                paths.setdefault(mark, []).append(
                    f"M{x+i*unit} {y+j*unit}h{unit}v{unit}h-{unit}Z")
    return "".join(path(COLORS[k], "".join(runs)) for k, runs in paths.items())


def lettering(label, x, y, unit, color, align="center"):
    width = (6 * len(label) - 1) * unit
    x -= {"left": 0, "center": width / 2, "right": width}[align]
    runs = []
    for i, char in enumerate(label):
        if char == " ":
            continue
        for j, bits in enumerate(bytes.fromhex(FONT[char])):
            for run in re.finditer("1+", f"{bits:05b}"):
                left = x + (6 * i + run.start()) * unit
                size = len(run[0]) * unit
                runs.append(f"M{left:g} {y+j*unit:g}h{size:g}v{unit:g}h-{size:g}Z")
    return path(color, "".join(runs))


def stamp(day, year=False):
    label = day.strftime("%b").upper() + " " + str(day.day)
    return f"{label} {day.year}" if year else label


def metrics(data):
    if "data" in data:
        data = data["data"]
    total = int(data["totalContributions"])
    if total < 0 or data.get("mode", "daily") != "daily":
        raise ValueError("Expected daily contribution data")
    since = stamp(date.fromisoformat(data["firstContribution"]), True) if total else ""
    items = [("TOTAL CONTRIBUTIONS", total, "SINCE " + since if since else "NO ACTIVITY")]
    for key, name in [("currentStreak", "CURRENT STREAK"), ("longestStreak", "LONGEST STREAK")]:
        streak = data[key]
        count = int(streak["length"])
        period = "NO STREAK"
        if count > 0:
            start, end = (date.fromisoformat(streak[k]) for k in ("start", "end"))
            if (end - start).days + 1 != count:
                raise ValueError("Invalid daily streak dates")
            period = stamp(start) if start == end else f"{stamp(start)} - {stamp(end)}"
        items.append((name, count, period))
    return items


def card(items, small=False):
    w, h = (380, 222) if small else (838, 184)
    desc = " · ".join(f"{name} {value} ({dates})" for name, value, dates in items)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">',
        f"<title>{escape(desc)}</title>",
        '<g shape-rendering="crispEdges">',
        path("#403562", f"M4 0H{w-4}v4h4V{h-4}h-4v4H4v-4H0V4H4Z"),
        path("#151329", f"M6 2H{w-6}v4h4V{h-8}h-4v4H6v-4H2V6H6Z"),
    ]
    for i, (label, count, dates) in enumerate(items):
        color = ("#74efca", "#ff91a1", "#ffcf6d")[i]
        digits = str(count)
        if small:
            y = 74 * i
            if i:
                lines.append(path("#403562", f"M14 {y}h352v2H14Z"))
            lines.extend([
                sprite(ICONS[i], 15, y + 18),
                lettering(label, 68, y + 19, 1.7, color, "left"),
                lettering(dates, 68, y + 43, 1.6, "#c8bddf", "left"),
                lettering(digits, 366, y + 26, min(3, 86 / (6*len(digits)-1)), "#fff1cd", "right"),
            ])
        else:
            x = (142, 419, 696)[i]
            if i:
                lines.append(path("#403562", f"M{x-139} 22h2v140h-2Z"))
            lines.extend([
                sprite(ICONS[i], x - 19, 19),
                lettering(digits, x, 71, 5, "#fff1cd"),
                lettering(label, x, 122, 2, color),
                lettering(dates, x, 149, 1.7, "#c8bddf"),
            ])
    return "\n".join(lines + ["</g>", "</svg>", ""])


def main(directory):
    items = metrics(json.load(sys.stdin))
    directory.mkdir(parents=True, exist_ok=True)
    for small, name in [(False, "pixel-streak.svg"), (True, "pixel-streak-small.svg")]:
        (directory / name).write_text(card(items, small), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
