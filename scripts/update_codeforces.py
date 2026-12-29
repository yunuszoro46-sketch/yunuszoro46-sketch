"""Refresh assets/codeforces.svg and the Codeforces parts of README.md.

Run daily by .github/workflows/codeforces.yml. Standard library only.

The public API does not list every solve shown on the profile page, so the
solved count is: solved_on_profile + (API count now - solved_in_api_then).
If it drifts, set both numbers in codeforces.json to their current values.
"""
import json
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from math import ceil, floor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARD, README = ROOT / "assets/codeforces.svg", ROOT / "README.md"
CFG = json.loads((ROOT / "scripts/codeforces.json").read_text())
HANDLE = CFG["handle"]
URL = f"https://codeforces.com/profile/{HANDLE}"
DHAKA = timezone(timedelta(hours=6))

GREEN, EMERALD, GOLD = "#4ade80", "#34d399", "#fbbf24"
DIM, TEXT, BRIGHT = "#5f7a6d", "#9fb3aa", "#e2f5ec"
FONT = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
STYLE = (".bl{animation:bl 2.4s ease-in-out infinite}@keyframes bl{50%{opacity:.25}}"
         "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")


def api(method):
    error = None
    for attempt in range(4):
        time.sleep(3 * attempt + 1)
        try:
            req = urllib.request.Request(f"https://codeforces.com/api/{method}",
                                         headers={"User-Agent": "profile-readme-card"})
            with urllib.request.urlopen(req, timeout=30) as res:
                data = json.load(res)
            if data.get("status") == "OK":
                return data["result"]
            error = data.get("comment")
        except (OSError, ValueError) as exc:
            error = exc
    raise SystemExit(f"Codeforces API failed for {method}: {error}")


def day(contest, year=True):
    d = datetime.fromtimestamp(contest["ratingUpdateTimeSeconds"], DHAKA)
    return f"{d.day} {d:%b %Y}" if year else f"{d.day} {d:%b}"


def short_name(name):
    m = re.search(r"Round (\d+)", name)
    if not m:
        return name[:14]
    return ("Edu Round " if name.startswith("Educational") else "Round ") + m[1]


def text(x, y, s, size=20, fill=TEXT, extra=""):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" xml:space="preserve"{extra}>{s}</text>'


def card(rating, peak, solved, contests, today, label):
    bold, mid, end = ' font-weight="700"', ' text-anchor="middle"', ' text-anchor="end"'
    best = min(c["rank"] for c in contests)
    b = '<rect x="1" y="1" width="1498" height="428" rx="14" fill="#070b09" stroke="#10b981" stroke-opacity=".45" stroke-width="2"/>'
    b += text(48, 66, f'<tspan fill="{DIM}">codeforces/</tspan>{HANDLE}', 30, GREEN, bold)
    b += text(1452, 63, f"as of {today:%Y-%m-%d}", 18, DIM, end)
    x = 48 + len(str(rating)) * 84 * .602 + 12
    b += text(48, 176, rating, 84, GREEN, bold) + text(x, 142, "current rating")
    b += text(x, 172, "= personal best" if rating >= peak else f"peak {peak}", 20, GOLD)
    b += f'<path d="M48 212H660" stroke="{DIM}" stroke-opacity=".5" stroke-width="1.5"/>'
    for x, value, name in ((48, solved, "problems solved"), (262, len(contests), "rated contests"),
                           (462, best, "best contest rank")):
        b += text(x, 264, f"{value:,}", 36, BRIGHT, bold) + text(x, 294, name, 18)
    x = 48
    for chip in ("c++", "implementation", "math", "greedy"):
        w = len(chip) * 12.04 + 26
        b += (f'<rect x="{x:.1f}" y="326" width="{w:.1f}" height="36" rx="6" fill="#0a110d" '
              f'stroke="{GREEN}" stroke-opacity=".55" stroke-width="1.5"/>') + text(round(x + 13, 1), 351, chip, 20, GREEN)
        x += w + 12
    b += text(48, 398, f'→ open profile   <tspan fill="{DIM}">(click the card)</tspan>', 20, EMERALD)

    shown = contests[-6:]  # more points than this and the labels collide
    values = [c["newRating"] for c in shown]
    lo = floor((min(values) - 100) / 200) * 200
    hi = ceil((max(values) + 50) / 200) * 200
    step = 200 * ceil((hi - lo) / 1000)
    hi = lo + step * ceil((hi - lo) / step)

    def ypos(r):
        return 340 - (r - lo) * 210 / (hi - lo)

    title = "rating after each rated contest" if shown == contests else f"rating after the last {len(shown)} rated contests"
    b += text(790, 112, title, 18)
    for r in range(lo, hi + 1, step):
        b += f'<path d="M850 {ypos(r):.1f}H1452" stroke="{DIM}" stroke-opacity=".28" stroke-width="1"/>'
        b += text(836, round(ypos(r) + 6, 1), r, 17, DIM, end)
    n = len(shown)
    xs = [1150] if n == 1 else [930 + 440 * i / (n - 1) for i in range(n)]
    line = "M" + "L".join(f"{x:.1f} {ypos(v):.1f}" for x, v in zip(xs, values))
    b += f'<path d="{line}V340H{xs[0]:.1f}Z" fill="{GREEN}" fill-opacity=".10"/>'
    b += f'<path d="{line}" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linejoin="round"/>'
    for i, (x, v, c) in enumerate(zip(xs, values, shown)):
        x = round(x, 1)
        blink = ' class="bl"' if i == n - 1 else ""
        b += f'<circle{blink} cx="{x}" cy="{ypos(v):.1f}" r="7" fill="{GREEN}" stroke="#070b09" stroke-width="2"/>'
        b += text(x, round(ypos(v) - 18), v, 22, BRIGHT, mid + bold)
        if n <= 4:
            b += text(x, 370, escape(short_name(c["contestName"])), 17, TEXT, mid) + text(x, 394, day(c), 16, DIM, mid)
        else:
            b += text(x, 370, day(c, year=False), 16, DIM, mid)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="430" viewBox="0 0 1500 430" role="img" '
            f'aria-label="{label}"><title>{label}</title><style>{STYLE}</style><g font-family="{FONT}">{b}</g></svg>')


def contest_table(contests):
    best = min(c["rank"] for c in contests)
    rows = ["| Contest | Date | Rank | Rating |", "|---|---|---|---|"]
    for i in reversed(range(max(0, len(contests) - 10), len(contests))):
        c = contests[i]
        name = escape(c["contestName"].replace("Rated for Div. 2", "Div. 2")).translate(
            {ord(ch): f"&#{ord(ch)};" for ch in "|[]*_`"})
        rank = f"**{c['rank']:,}**" if c["rank"] == best else f"{c['rank']:,}"
        new = f"**{c['newRating']}**" if i == len(contests) - 1 else c["newRating"]
        old = c["oldRating"] if i else "first rated contest"
        rows.append(f"| [{name}](https://codeforces.com/contest/{int(c['contestId'])}) | {day(c)} | {rank} | {old} → {new} |")
    return "\n".join(rows)


def replace_block(source, name, body):
    pattern = rf"(<!-- {name}:start -->\n).*?(\n<!-- {name}:end -->)"
    result, count = re.subn(pattern, lambda m: m[1] + body + m[2], source, flags=re.S)
    if count != 1:
        raise SystemExit(f"README.md needs exactly one {name} block, found {count}")
    return result


def main():
    user = api(f"user.info?handles={HANDLE}")[0]
    contests = api(f"user.rating?handle={HANDLE}")
    submissions = api(f"user.status?handle={HANDLE}")
    if not contests or "rating" not in user:
        raise SystemExit("No rating data returned; keeping the current card")
    in_api = len({(s["problem"].get("contestId"), s["problem"]["index"])
                  for s in submissions if s.get("verdict") == "OK"})
    solved = CFG["solved_on_profile"] + max(0, in_api - CFG["solved_in_api_then"])
    rating, peak = user["rating"], user["maxRating"]
    today = datetime.now(DHAKA)

    def label(date):
        best = min(c["rank"] for c in contests)
        peak_note = "a personal best" if rating >= peak else f"peak {peak}"
        return (f"Codeforces profile {HANDLE}: rating {rating}, {peak_note}. {solved} problems solved, "
                f"{len(contests)} rated contests, best contest rank {best:,}. As of {date.day} {date:%B %Y}.")

    # Redraw with the old card's date first: if that matches, nothing changed and there is nothing to commit.
    old = CARD.read_text() if CARD.exists() else ""
    stamp = re.search(r"as of (\d{4}-\d\d-\d\d)", old)
    date = datetime.strptime(stamp[1], "%Y-%m-%d") if stamp else today
    if card(rating, peak, solved, contests, date, label(date)) != old:
        date = today
    CARD.write_text(card(rating, peak, solved, contests, date, label(date)))

    readme = README.read_text()
    readme = replace_block(readme, "codeforces-card",
                           f'<a href="{URL}"><img src="./assets/codeforces.svg" width="100%" alt="{label(date)}" /></a>')
    readme = replace_block(readme, "codeforces-contests", "\n" + contest_table(contests) + "\n")
    README.write_text(readme)
    print(label(date), f"(API lists {in_api} solved)")


if __name__ == "__main__":
    main()
