import io, json, os, urllib.request
from PIL import Image

USERNAME = os.environ.get("GITHUB_USERNAME", "atixwasfound")
TOKEN = os.environ["GITHUB_TOKEN"]
AVATAR_URL = "https://avatars.githubusercontent.com/u/90951877?v=4"
os.makedirs("assets", exist_ok=True)

BG = "#090e0a"
CARD = "#0f1711"
BORDER = "#1c2b20"
TEXT = "#e6edf3"
MUTED = "#7d8590"
# Darkest to brightest green (matches GitSkins empty -> level 4)
GREENS = ["#131d16", "#0e4429", "#006d32", "#26a641", "#39d353"]

FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes {
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""

def fetch_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())["data"]["user"]

def avatar_to_grid_svg(avatar_url, start_x=24, start_y=24, grid_size=28, cell=4.6, gap=1.2):
    req = urllib.request.Request(avatar_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        img_bytes = resp.read()

    raw = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (9, 14, 10, 255))
    img = Image.alpha_composite(bg, raw).convert("L")
    img = img.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
    pixels = list(img.getdata())

    lo, hi = min(pixels), max(pixels)
    span = max(hi - lo, 1)

    rects = []
    step = cell + gap
    for r in range(grid_size):
        for c in range(grid_size):
            val = ((pixels[r * grid_size + c] - lo) / span) ** 1.4
            if val < 0.15:
                lvl = 0
            elif val < 0.35:
                lvl = 1
            elif val < 0.55:
                lvl = 2
            elif val < 0.78:
                lvl = 3
            else:
                lvl = 4
            rects.append(
                f'<rect x="{start_x + c * step:.1f}" y="{start_y + r * step:.1f}" '
                f'width="{cell}" height="{cell}" rx="1" fill="{GREENS[lvl]}"/>'
            )
    return "\n  ".join(rects)

def name_to_grid_svg(name, start_x=224, start_y=64, cell=6, gap=1.6):
    rects = []
    step = cell + gap
    x = start_x
    for ch in name.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        cols = len(glyph[0])
        for r in range(7):
            for c in range(cols):
                on = glyph[r][c] == "1"
                fill = GREENS[4] if on else GREENS[0]
                rects.append(
                    f'<rect x="{x + c * step:.1f}" y="{start_y + r * step:.1f}" '
                    f'width="{cell}" height="{cell}" rx="1.2" fill="{fill}"/>'
                )
        x += (cols + 1) * step
    return "\n    ".join(rects), x - start_x

def level_idx(lvl):
    return {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}.get(lvl, 0)

def compute_streaks(days):
    best = cur = running = 0
    for d in days:
        if d["contributionCount"] > 0:
            running += 1
            best = max(best, running)
        else:
            running = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            cur += 1
        else:
            break
    return cur, best

def build_hero(avatar_url):
    avatar_grid = avatar_to_grid_svg(avatar_url, start_x=24, start_y=24, grid_size=28, cell=4.6, gap=1.2)
    name_grid, grid_w = name_to_grid_svg("ATIKSH SHARMA", start_x=224, start_y=64, cell=6, gap=1.6)
    wipe_end = 224 + grid_w + 10
    wipe_w = grid_w + 10

    svg = f'''<svg width="860" height="214" viewBox="0 0 860 214" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <!-- Mono text gets clipped away from left to right -->
    <clipPath id="mono-wipe">
      <rect x="224" y="54" width="{wipe_w:.1f}" height="70">
        <animate attributeName="x"
                 values="224;224;{wipe_end:.1f};{wipe_end:.1f};224"
                 keyTimes="0;0.25;0.50;0.85;1"
                 dur="7s"
                 repeatCount="indefinite"/>
        <animate attributeName="width"
                 values="{wipe_w:.1f};{wipe_w:.1f};0;0;{wipe_w:.1f}"
                 keyTimes="0;0.25;0.50;0.85;1"
                 dur="7s"
                 repeatCount="indefinite"/>
      </rect>
    </clipPath>

    <!-- Commit-grid name reveals from left to right -->
    <clipPath id="grid-wipe">
      <rect x="224" y="54" width="0" height="70">
        <animate attributeName="width"
                 values="0;0;{wipe_w:.1f};{wipe_w:.1f};0"
                 keyTimes="0;0.25;0.50;0.85;1"
                 dur="7s"
                 repeatCount="indefinite"/>
      </rect>
    </clipPath>
  </defs>

  <rect width="860" height="214" rx="10" fill="{CARD}" stroke="{BORDER}"/>
  {avatar_grid}
  <text x="224" y="48" fill="{MUTED}" font-family="monospace" font-size="13">~/{USERNAME} $ whoami</text>

  <!-- Phase 1: Mono text -->
  <g clip-path="url(#mono-wipe)">
    <text x="224" y="108" fill="{GREENS[4]}" font-family="monospace" font-size="42" font-weight="bold" letter-spacing="2">Atiksh Sharma</text>
  </g>

  <!-- Phase 2: Commit-grid pixel matrix -->
  <g clip-path="url(#grid-wipe)">
    {name_grid}
  </g>

  <text x="224" y="142" fill="{TEXT}" font-family="monospace" font-size="17" font-weight="bold">Creator of Wyzer Programming Language</text>
  <text x="224" y="168" fill="{GREENS[3]}" font-family="monospace" font-size="13">⌖ Assam, India   •   @{USERNAME}</text>
  <text x="724" y="132" fill="{MUTED}" font-family="monospace" font-size="10">Less</text>
  <rect x="752" y="124" width="8" height="8" rx="1.5" fill="{GREENS[0]}"/>
  <rect x="762" y="124" width="8" height="8" rx="1.5" fill="{GREENS[1]}"/>
  <rect x="772" y="124" width="8" height="8" rx="1.5" fill="{GREENS[2]}"/>
  <rect x="782" y="124" width="8" height="8" rx="1.5" fill="{GREENS[3]}"/>
  <rect x="792" y="124" width="8" height="8" rx="1.5" fill="{GREENS[4]}"/>
  <text x="806" y="132" fill="{MUTED}" font-family="monospace" font-size="10">More</text>
</svg>'''
    open("assets/hero.svg", "w").write(svg)

def build_git_log(total):
    svg = f'''<svg width="860" height="175" viewBox="0 0 860 175" xmlns="http://www.w3.org/2000/svg">
  <rect width="860" height="175" rx="10" fill="{CARD}" stroke="{BORDER}"/>
  <text x="24" y="34" fill="{MUTED}" font-family="monospace" font-size="13">$ git log --graph --oneline --decorate</text>
  <line x1="32" y1="54" x2="32" y2="146" stroke="{GREENS[2]}" stroke-width="2"/>
  <circle cx="32" cy="60" r="4" fill="{GREENS[4]}"/>
  <text x="50" y="65" fill="{GREENS[3]}" font-family="monospace" font-size="13">c12a3c7  (HEAD -> main) <tspan fill="{TEXT}" font-weight="bold">Lead Developer of The Wyzer Programming Language</tspan></text>
  <text x="836" y="65" text-anchor="end" fill="{MUTED}" font-family="monospace" font-size="12">now</text>
  <circle cx="32" cy="90" r="4" fill="{GREENS[3]}"/>
  <text x="50" y="95" fill="{GREENS[2]}" font-family="monospace" font-size="13">22d61e5  <tspan fill="{TEXT}">Writing C, Rust, Assembly, Makefile</tspan></text>
  <text x="836" y="95" text-anchor="end" fill="{MUTED}" font-family="monospace" font-size="12">stack</text>
  <circle cx="32" cy="120" r="4" fill="{GREENS[3]}"/>
  <text x="50" y="125" fill="{GREENS[2]}" font-family="monospace" font-size="13">08c0a16  <tspan fill="{TEXT}">Working on Wyzer Programming Language</tspan></text>
  <text x="836" y="125" text-anchor="end" fill="{MUTED}" font-family="monospace" font-size="12">work</text>
  <circle cx="32" cy="146" r="4" fill="{GREENS[4]}"/>
  <text x="50" y="151" fill="{GREENS[2]}" font-family="monospace" font-size="13">4a8f1e6  <tspan fill="{TEXT}">{total} contributions in the last year</tspan></text>
  <text x="836" y="151" text-anchor="end" fill="{MUTED}" font-family="monospace" font-size="12">last 12 mo</text>
</svg>'''
    open("assets/gitlog.svg", "w").write(svg)

def build_waffle_languages(repos):
    totals = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            totals[name] = totals.get(name, 0) + e["size"]
    top = sorted(totals.items(), key=lambda x: -x[1])[:4]
    grand = sum(v for _, v in top) or 1
    pcts = [(n, round(v * 100 / grand)) for n, v in top]

    squares, cells = [], []
    palette = [GREENS[4], GREENS[3], GREENS[2], GREENS[1]]
    for i, (_, p) in enumerate(pcts):
        cells.extend([palette[i]] * p)
    while len(cells) < 100:
        cells.append(GREENS[0])

    for i in range(100):
        r, c = divmod(i, 10)
        squares.append(f'<rect x="{24 + c*14}" y="{34 + r*14}" width="11" height="11" rx="2" fill="{cells[i]}"/>')

    legend = []
    for i, (n, p) in enumerate(pcts):
        y = 50 + i * 26
        legend.append(f'<rect x="190" y="{y-10}" width="10" height="10" rx="2" fill="{palette[i]}"/>')
        legend.append(f'<text x="208" y="{y}" fill="{TEXT}" font-family="monospace" font-size="13">{n}</text>')
        legend.append(f'<text x="396" y="{y}" text-anchor="end" fill="{MUTED}" font-family="monospace" font-size="13">{p}%</text>')

    svg = f'''<svg width="420" height="195" viewBox="0 0 420 195" xmlns="http://www.w3.org/2000/svg">
  <rect width="420" height="195" rx="10" fill="{CARD}" stroke="{BORDER}"/>
  {"".join(squares)}
  {"".join(legend)}
  <text x="24" y="182" fill="{MUTED}" font-family="monospace" font-size="11">1 square = 1%</text>
</svg>'''
    open("assets/languages.svg", "w").write(svg)

def build_contributions(cal):
    weeks = cal["weeks"]
    all_days = [d for w in weeks for d in w["contributionDays"]]
    cur_streak, best_streak = compute_streaks(all_days)

    grid = []
    for wi, w in enumerate(weeks[-52:]):
        for di, d in enumerate(w["contributionDays"]):
            c = GREENS[level_idx(d["contributionLevel"])]
            grid.append(f'<rect x="{24 + wi*12}" y="{54 + di*12}" width="9" height="9" rx="2" fill="{c}"/>')

    svg = f'''<svg width="860" height="185" viewBox="0 0 860 185" xmlns="http://www.w3.org/2000/svg">
  <rect width="860" height="185" rx="10" fill="{CARD}" stroke="{BORDER}"/>
  <text x="24" y="34" fill="{GREENS[4]}" font-family="monospace" font-size="15" font-weight="bold">Contributions</text>
  <text x="155" y="34" fill="{MUTED}" font-family="monospace" font-size="12">Last 12 months</text>
  {"".join(grid)}
  <text x="24" y="160" fill="{MUTED}" font-family="monospace" font-size="12">{cal["totalContributions"]} contributions in the last year</text>
  <line x1="664" y1="24" x2="664" y2="161" stroke="{BORDER}"/>
  <text x="684" y="42" fill="{MUTED}" font-family="monospace" font-size="11">Total contributions</text>
  <text x="684" y="64" fill="{TEXT}" font-family="monospace" font-size="22" font-weight="bold">{cal["totalContributions"]}</text>
  <text x="684" y="88" fill="{MUTED}" font-family="monospace" font-size="11">Current streak</text>
  <text x="684" y="110" fill="{TEXT}" font-family="monospace" font-size="20" font-weight="bold">{cur_streak} days</text>
  <text x="684" y="134" fill="{MUTED}" font-family="monospace" font-size="11">Longest streak</text>
  <text x="684" y="156" fill="{GREENS[4]}" font-family="monospace" font-size="20" font-weight="bold">{best_streak} days</text>
</svg>'''
    open("assets/contributions.svg", "w").write(svg)

def build_footer():
    bars = "".join(
        f'<rect x="{24 + i*14}" y="48" width="10" height="10" rx="2" fill="{GREENS[4] if i < 38 else GREENS[1]}"/>'
        for i in range(58)
    )
    svg = f'''<svg width="860" height="96" viewBox="0 0 860 96" xmlns="http://www.w3.org/2000/svg">
  <rect width="860" height="96" rx="10" fill="{CARD}" stroke="{BORDER}"/>
  <text x="24" y="34" fill="{TEXT}" font-family="monospace" font-size="14">$ git push origin main</text>
  {bars}
  <text x="24" y="80" fill="{GREENS[4]}" font-family="monospace" font-size="13">Everything up-to-date</text>
  <text x="836" y="80" text-anchor="end" fill="{MUTED}" font-family="monospace" font-size="11">github.com/{USERNAME}</text>
</svg>'''
    open("assets/footer.svg", "w").write(svg)

if __name__ == "__main__":
    user = fetch_data()
    cal = user["contributionsCollection"]["contributionCalendar"]
    build_hero(AVATAR_URL)
    build_git_log(cal["totalContributions"])
    build_waffle_languages(user["repositories"]["nodes"])
    build_contributions(cal)
    build_footer()
