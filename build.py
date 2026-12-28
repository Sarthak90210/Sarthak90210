"""Builds the desktop and phone images in out/ from live GitHub data. Standard library plus the gh CLI."""
import base64, datetime, json, pathlib, subprocess

LOGIN = "Sarthak90210"
SONG = ("Keh Do Ki Ye", "Jhoot Hai", "Dhanji, Circle Tone")
TAGLINE = ("I fix software that annoys me.", "Sometimes it flies.")

HERE = pathlib.Path(__file__).parent
GLYPHS = json.loads((HERE / "assets/glyphs.json").read_text())
USED = set()
QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{weekday contributionLevel}}}}
 pullRequests(first:50,states:MERGED,orderBy:{field:CREATED_AT,direction:DESC}){nodes{title mergedAt repository{nameWithOwner owner{login}}}}
 repositories(first:100,ownerAffiliations:OWNER){nodes{name latestRelease{tagName}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "day": dict(face="#d6d1c4", hi="#fffdf5", lo="#8f8978", edge="#2c2a25", paper="#fffdf6", ink="#23211b", dim="#6b6557",
                rule="#e6e0d0", cells=["#ebe6d8", "#b5dbb0", "#79bd80", "#3f9557", "#1f6a3b"]),
    "night": dict(face="#3b454a", hi="#66747a", lo="#1d2427", edge="#090d0f", paper="#151b1e", ink="#ebede6", dim="#98a5a4",
                  rule="#263034", cells=["#232c30", "#1f4d37", "#2c7a4b", "#45a866", "#86e597"]),
}
CAT = """....oo......|...oggo.....|...ogpgo....|...ogppgoooo|...oggggggdg|..ogggggggdg|..oggggggggg|..oggoogggwg|..oggoogggww
..opgggggwwn|..ogggggwwww|...oggggggww|....oooggggg|...oggggoooo|..ogggLLLLLL|..ogggLLLLLL|..ogggLLLLLS|..ogggLLLLLS
..ogggLLLLLL|..ogggLLLLLL|.BBBBBBBBBBB""".replace("\n", "|").split("|")
CAT_COLORS = dict(o="#3a2a20", g="#e59a4b", d="#b96f2c", p="#e8a0a0", w="#fbe9cf", n="#c9625d", L="#9aa7ad", S="#f4f7f6", B="#6e7b81")


def uri(name):
    return f"data:image/png;base64,{base64.b64encode((HERE / 'assets' / name).read_bytes()).decode()}"


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>'


def width(s, size, font="b"):
    return sum(GLYPHS[font[0] + c][0] for c in s) * size / 1000


def text(x, y, s, size, fill, font="b", anchor="start"):
    s = "".join(c if " " <= c <= "~" else "?" for c in s)
    x -= width(s, size, font) * {"start": 0, "middle": .5, "end": 1}[anchor]
    at, uses = 0, ""
    for c in s:
        if c != " ":
            USED.add(font[0] + c)
            uses += f'<use href="#{font[0]}{ord(c)}" x="{at}"/>'
        at += GLYPHS[font[0] + c][0]
    cls = ' class="flash"' if "flash" in font else ""
    return f'<g transform="translate({x:.1f} {y:g}) scale({size / 1000:g})" fill="{fill}"{cls}>{uses}</g>'


def bevel(x, y, w, h, t, face=None, sunk=False):
    a, b = (t["lo"], t["hi"]) if sunk else (t["hi"], t["lo"])
    return (rect(x, y, w, h, b) + rect(x, y, w - 2, h - 2, a) + rect(x + 2, y + 2, w - 4, h - 4, face or t["face"]))


def window(x, y, w, h, title, color, t, paper=None):
    """Window frame. Contents go at x+8, y+36 and are w-16 by h-44."""
    s = rect(x + 6, y + 6, w, h, "#000", 'opacity=".28"') + rect(x - 1, y - 1, w + 2, h + 2, t["edge"]) + bevel(x, y, w, h, t)
    s += rect(x + 5, y + 5, w - 10, 26, color) + text(x + 13, y + 23, title, 16, "#fffdf5", "h")
    for i, glyph in enumerate(["M4 11h7", "M4 4h7v7h-7z", "M4 4l7 7M11 4l-7 7"]):
        bx = x + w - 64 + i * 19
        s += bevel(bx, y + 10, 16, 16, t) + f'<path d="{glyph}" transform="translate({bx} {y + 10})" stroke="{t["ink"]}" stroke-width="1.6" fill="none"/>'
    return s + bevel(x + 6, y + 34, w - 12, h - 40, t, paper or t["paper"], sunk=True)


def cat(x, y, px):
    s = '<g shape-rendering="crispEdges">'
    for r, half in enumerate(CAT):
        row = half + half[::-1]
        c = 0
        while c < len(row):
            n = c
            while n < len(row) and row[n] == row[c]: n += 1
            if row[c] != ".": s += rect(x + c * px, y + r * px, (n - c) * px, px, CAT_COLORS[row[c]])
            c = n
    for cls, c in (("p1", 4), ("p2", 17)):
        s += f'<g class="{cls}">' + rect(x + c * px, y + 18 * px, 3 * px, 2 * px, CAT_COLORS["w"]) + rect(x + c * px, y + 17 * px, 3 * px, px, CAT_COLORS["o"]) + "</g>"
    lids = "".join(rect(x + c * px, y + 7 * px, 2 * px, px, CAT_COLORS["g"]) for c in (5, 17))
    return s + f'<g class="blink">{lids}</g></g>'


def readme(x, y, t):
    s = window(x, y, 500, 196, "readme.txt", "#c4553a", t)
    s += text(x + 26, y + 92, "hi, I'm Sarthak", 38, t["ink"], "h")
    s += text(x + 27, y + 128, TAGLINE[0], 23, t["ink"]) + text(x + 27, y + 154, TAGLINE[1], 23, t["dim"])
    s += rect(x + 32 + width(TAGLINE[1], 23), y + 138, 10, 19, t["ink"], 'class="cursor"')
    return s + cat(x + 362, y + 72, 5)


def music(x, y, t, h=196):
    w = 290
    s = window(x, y, w, h, "music", "#2f7f86", t, "#12181a")
    s += f'<clipPath id="mc">{rect(x + 8, y + 36, w - 16, h - 44, "#000")}</clipPath><g clip-path="url(#mc)">'
    y += (h - 196) // 2
    cx, cy = x + 232, y + 112
    s += f'<circle cx="{cx}" cy="{cy}" r="70" fill="#050607"/>' + "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#2a3033" stroke-width="1"/>' for r in range(36, 70, 5))
    s += f'<path d="M{cx} {cy}L{cx - 40} {cy - 58}A70 70 0 0 1 {cx - 16} {cy - 68}ZM{cx} {cy}L{cx + 40} {cy + 58}A70 70 0 0 1 {cx + 16} {cy + 68}Z" fill="#fff" opacity=".09"/>'
    s += f'<g class="spin" style="transform-origin:{cx}px {cy}px"><circle cx="{cx}" cy="{cy}" r="29" fill="#e79b45"/>'
    s += f'<path d="M{cx - 29} {cy}a29 29 0 0 0 58 0q-14 -11 -29 0t-29 0z" fill="#2f7f86"/><circle cx="{cx + 10}" cy="{cy - 13}" r="6" fill="#fdf0b0"/></g>'
    s += f'<circle cx="{cx}" cy="{cy}" r="4" fill="#050607"/><path d="M{x + 278} {y + 50}V{cy + 14}L{cx + 34} {cy + 34}" stroke="#c9d1d0" stroke-width="4" fill="none"/>'
    s += rect(cx + 24, cy + 28, 16, 11, "#c9d1d0", f'transform="rotate(-38 {cx + 32} {cy + 33})"') + "</g>"
    for i in range(5):
        s += rect(x + 22 + i * 6, y + 52, 4, 16, "#7fd08f", f'class="eq" style="transform-origin:0 {y + 68}px;animation-delay:-{i * .37:.2f}s;animation-duration:{.7 + i * .13:.2f}s"')
    s += text(x + 58, y + 66, "now playing", 17, "#93a3a1")
    s += text(x + 21, y + 97, SONG[0], 17, "#f4f1e6", "h") + text(x + 21, y + 117, SONG[1], 17, "#f4f1e6", "h") + text(x + 21, y + 138, SONG[2], 17, "#93a3a1")
    s += rect(x + 21, y + 152, 116, 5, "#2c3538") + rect(x + 21, y + 152, 116, 5, "#e79b45", f'class="bar" style="transform-origin:{x + 21}px 0"')
    return s + f'<path d="M{x + 21} {y + 166}h3v11h-3zM{x + 38} {y + 166}v11l-10 -5.5zM{x + 48} {y + 166}h4v11h-4zM{x + 56} {y + 166}h4v11h-4zM{x + 70} {y + 166}v11l10 -5.5zM{x + 81} {y + 166}h3v11h-3z" fill="#c9d1d0"/>'


def inbox(x, y, prs, t):
    s = window(x, y, 500, 232, "inbox: merged pull requests", "#3b6ea5", t)
    for i, pr in enumerate(prs):
        ry = y + 38 + i * 47
        owner = pr["repository"]["owner"]["login"]
        icon = {"Team-RotorFPV": "rotor", "ACM-VIT": "acm"}.get(owner)
        if i: s += rect(x + 14, ry, 472, 1, t["rule"])
        s += rect(x + 18, ry + 9, 30, 30, "#f1ede0" if icon else "#3b6ea5")
        s += (f'<image x="{x + 19}" y="{ry + 10}" width="28" height="28" href="{uri(icon + ".png")}"/>' if icon
              else text(x + 33, ry + 31, owner[0].upper(), 20, "#fffdf5", "h", anchor="middle"))
        title = pr["title"] if len(pr["title"]) <= 43 else pr["title"][:41].rstrip(" ,") + "..."
        day = datetime.date.fromisoformat(pr["mergedAt"][:10])
        s += text(x + 60, ry + 23, title, 20, t["ink"]) + text(x + 60, ry + 40, pr["repository"]["nameWithOwner"], 16, t["dim"])
        s += text(x + 484, ry + 23, f"{day.day} {day:%b}", 17, t["dim"], anchor="end")
    return s


def programs(x, y, tags, t):
    s = window(x, y, 290, 232, "my programs", "#4b8f5f", t)
    gear = "".join(f'<rect x="-5" y="-24" width="10" height="48" transform="rotate({a})"/>' for a in (0, 45, 90, 135))
    for i, (repo, name, icon) in enumerate([("Theia", "Theia", "theia"), ("splat-scanner", "Splat Scanner", "splat"),
                                            ("wifi-ap-picker", "WiFi AP Picker", "wifi"), ("-RustPlanner", "RustPlanner", None)]):
        cx, ty = x + 78 + i % 2 * 134, y + 44 + i // 2 * 92
        s += (f'<image x="{cx - 23}" y="{ty}" width="46" height="46" href="{uri(icon + ".png")}"/>' if icon else
              f'<g transform="translate({cx} {ty + 23})" fill="#c4553a">{gear}<circle r="17"/><circle r="7" fill="{t["paper"]}"/></g>')
        s += text(cx, ty + 63, name, 18, t["ink"], anchor="middle")
        s += text(cx, ty + 78, tags.get(repo) or "in progress", 15, t["dim"], anchor="middle")
    return s


def snake(x, y, cal, t):
    pitch, size, ox, oy = 14.6, 12, x + 19, y + 42
    s = window(x, y, 810, 154, "snake.exe: a year of contributions", "#b07a24", t)
    cells = {(c, d["weekday"]): LEVELS.index(d["contributionLevel"]) for c, w in enumerate(cal["weeks"]) for d in w["contributionDays"]}
    # Eat the nearest remaining cell first, moving one square at a time.
    left, at, path, eaten = {k for k, v in cells.items() if v}, (-6, 3), [(-6, 3)], {}
    def walk(to):
        nonlocal at
        while at != to:
            dx, dy = to[0] - at[0], to[1] - at[1]
            at = (at[0] + (dx > 0) - (dx < 0), at[1]) if dx else (at[0], at[1] + (dy > 0) - (dy < 0))
            path.append(at)
            if at in left: left.remove(at); eaten[at] = len(path) - 1
    while left: walk(min(left, key=lambda c: (abs(c[0] - at[0]) + abs(c[1] - at[1]), c)))
    walk((len(cal["weeks"]) + 6, at[1]))
    steps = len(path) - 1
    dur = steps / 11
    for (c, r), lvl in cells.items():
        anim = ""
        if (c, r) in eaten:
            anim = f'<animate attributeName="fill" calcMode="discrete" dur="{dur:.2f}s" repeatCount="indefinite" values="{t["cells"][lvl]};{t["cells"][0]}" keyTimes="0;{eaten[c, r] / steps:.4f}"/>'
        s += f'<rect x="{ox + c * pitch:.1f}" y="{oy + r * pitch:.1f}" width="{size}" height="{size}" fill="{t["cells"][lvl]}">{anim}</rect>'
    d = "M" + "L".join(f"{ox + c * pitch:.1f} {oy + r * pitch:.1f}" for c, r in path)
    s += f'<clipPath id="sc">{rect(x + 8, y + 36, 794, 110, "#000")}</clipPath><path id="sp" d="{d}" fill="none"/><g clip-path="url(#sc)">'
    for k in range(5, -1, -1):
        g = size - k * 1.1
        eye = rect(3, 3, 2.4, 2.4, "#1b1310") + rect(7, 3, 2.4, 2.4, "#1b1310") if k == 0 else ""
        s += (f'<g transform="translate(-99 -99)"><g>{rect((size - g) / 2, (size - g) / 2, g, g, "#ef6a3a")}{eye}'
              f'<animateMotion dur="{dur:.2f}s" begin="{(k / 11 - dur) if k else 0:.2f}s" repeatCount="indefinite" calcMode="linear"><mpath href="#sp"/></animateMotion></g></g>'
              ).replace('translate(-99 -99)', 'translate(0 0)')
    return s + "</g>"


def construction(x, y, t):
    s = window(x, y, 392, 104, "RustPlanner", "#c4553a", t)
    s += f'<clipPath id="hz">{rect(x + 8, y + 36, 376, 10, "#000")}{rect(x + 8, y + 86, 376, 10, "#000")}</clipPath><g clip-path="url(#hz)">{rect(x, y + 30, 392, 70, "#f3c33c")}<g class="march">'
    s += "".join(f'<path d="M{x - 40 + i * 24} {y + 100}l70 -70h12l-70 70z" fill="#1d1a14"/>' for i in range(20)) + "</g></g>"
    s += f'<g transform="translate({x + 38} {y + 66})"><rect x="-12" y="-12" width="24" height="24" transform="rotate(45) scale(.92)" fill="#f3c33c" stroke="#1d1a14" stroke-width="2"/><path d="M-1.6 -9h3.2v10h-3.2zM-1.6 4h3.2v3.4h-3.2z" fill="#1d1a14"/></g>'
    return s + text(x + 66, y + 63, "under construction", 19, t["ink"], "h") + text(x + 66, y + 80, "porting Mission Planner to Rust", 18, t["dim"])


def badges(x, y, total):
    def badge(i, bg, body):
        bx, by = x + i % 4 * 98, y + i // 4 * 43
        return (rect(bx - 1, by - 1, 90, 33, "#0b0b0b") + rect(bx, by, 88, 31, "#fff", 'opacity=".55"') + rect(bx + 1.5, by + 1.5, 86.5, 29.5, "#000", 'opacity=".45"')
                + rect(bx + 1.5, by + 1.5, 85, 28, bg) + f'<g transform="translate({bx} {by})">{body}</g>')
    def img(n): return f'<image x="5" y="4" width="23" height="23" href="{uri(n + ".png")}"/>'
    digits = "".join(rect(6 + i * 15.4, 13, 14, 15, "#1a0605") + text(13 + i * 15.4, 26, d, 18, "#ff5a3c", "b", anchor="middle") for i, d in enumerate(f"{total:05d}"))
    return "".join([
        badge(0, "#f7f3e4", img("theia") + text(32, 14, "Theia", 14, "#23211b", "h") + text(32, 26, "NOW!", 14, "#c4553a", "h flash")),
        badge(1, "#1d2326", img("splat") + text(32, 14, "photos", 15, "#f4f1e6") + text(32, 26, "to 3D", 15, "#f9c74f")),
        badge(2, "#b5431f", text(44, 12, "made with", 13, "#ffe2c4", anchor="middle") + text(44, 26, "RUST", 17, "#fff", "h", anchor="middle")),
        badge(3, "#7a1410", text(44, 11, "CONTRIBUTIONS", 12, "#ffd9c9", anchor="middle") + digits),
        badge(4, "#2f6fb3", text(44, 13, "TypeScript", 13, "#fff", "h", anchor="middle") + text(44, 25, "strict mode", 14, "#ffe066", anchor="middle")),
        badge(5, "#e9f1f4", img("rotor") + text(32, 14, "Team", 15, "#12303a") + text(32, 26, "RotorFPV", 15, "#12303a")),
        badge(6, "#1c5fd0", img("wifi") + text(32, 14, "campus", 15, "#fff") + text(32, 26, "LOCKED", 15, "#b9f5c0", "b flash")),
        badge(7, "#f9c74f", text(44, 13, "Python", 15, "#22476b", "h", anchor="middle") + text(44, 25, "powered", 14, "#22476b", anchor="middle")),
    ])


def taskbar(y, t, w, tasks):
    today = datetime.date.today()
    s = f'<clipPath id="fc">{rect(0, y - 52, w, 52, "#000")}</clipPath><g clip-path="url(#fc)"><g class="fire">'
    s += "".join(f'<image x="{i * 425 - i}" y="{y - 52}" width="426" height="520" preserveAspectRatio="none" class="px" href="{uri("fire.png")}"/>' for i in range(2)) + "</g></g>"
    s += rect(0, y - 1, w, 1, t["edge"]) + rect(0, y, w, 36, t["face"]) + rect(0, y, w, 2, t["hi"]) + bevel(8, y + 5, 84, 26, t)
    s += "".join(rect(16 + i % 2 * 8, y + 11 + i // 2 * 8, 7, 7, c) for i, c in enumerate(["#c4553a", "#4b8f5f", "#3b6ea5", "#e79b45"])) + text(37, y + 23, "start", 15, t["ink"], "h")
    for i, (n, c) in enumerate([("readme", "#c4553a"), ("music", "#2f7f86"), ("inbox", "#3b6ea5"), ("programs", "#4b8f5f"), ("snake", "#b07a24")][:tasks]):
        bx = 104 + i * 108
        s += bevel(bx, y + 5, 102, 26, t) + rect(bx + 9, y + 12, 12, 12, c) + text(bx + 28, y + 23, n, 18, t["ink"])
    s += bevel(w - 112, y + 5, 104, 26, t, sunk=True)
    return s + text(w - 60, y + 23, f"{today.day} {today:%b %Y}", 17, t["ink"], anchor="middle")


def at(x, y, scale, part):
    return f'<g transform="translate({x} {y}) scale({scale:.4f})">{part}</g>'


def build(theme, user, phone):
    USED.clear()
    t = THEMES[theme]
    cal = user["contributionsCollection"]["contributionCalendar"]
    prs = [p for p in user["pullRequests"]["nodes"] if " " in p["title"].strip()][:4]  # skips titles like "pr"
    tags = {r["name"]: "v" + r["latestRelease"]["tagName"].lstrip("v") for r in user["repositories"]["nodes"] if r["latestRelease"]}
    css = f""".px{{image-rendering:pixelated}}
.spin{{animation:spin 4s linear infinite}}@keyframes spin{{to{{transform:rotate(360deg)}}}}
.eq{{animation:eq 1s ease-in-out infinite alternate}}@keyframes eq{{from{{transform:scaleY(.2)}}}}
.bar{{animation:bar 40s linear infinite}}@keyframes bar{{from{{transform:scaleX(0)}}}}
.cursor{{animation:on 1.1s steps(1) infinite}}.flash{{animation:on 1.6s steps(1) infinite}}@keyframes on{{60%{{opacity:0}}}}
.p1{{animation:paw .34s steps(1) infinite}}.p2{{animation:paw .34s steps(1) -.17s infinite}}@keyframes paw{{50%{{transform:translateY(-4px)}}}}
.blink{{opacity:0;animation:blink 4.2s steps(1) infinite}}@keyframes blink{{95%{{opacity:1}}}}
.march{{animation:march 1s linear infinite}}@keyframes march{{to{{transform:translateX(24px)}}}}
.fire{{animation:fire .9s steps(10) infinite}}@keyframes fire{{to{{transform:translateY(-520px)}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    alt = "A 90s style desktop: a readme from Sarthak, a music player, merged pull requests, programs, and a snake eating the contribution graph."
    total = cal["totalContributions"]
    if phone:
        W, H = 540, 1160
        parts = [readme(20, 20, t), at(20, 232, 245 / 290, music(0, 0, t, 232)), at(275, 232, 245 / 290, programs(0, 0, tags, t)), inbox(20, 446, prs, t),
                 at(20, 696, 500 / 810, snake(0, 0, cal, t)), at(20, 809, 500 / 392, construction(0, 0, t)), at(20, 962, 500 / 382, badges(0, 0, total)), taskbar(1124, t, W, 3)]
    else:
        W, H = 850, 888
        parts = [readme(20, 20, t), music(540, 20, t), inbox(20, 236, prs, t), programs(540, 236, tags, t), snake(20, 488, cal, t),
                 construction(20, 662, t), badges(436, 678, total), taskbar(852, t, W, 5)]
    body = f'<image width="{W}" height="{H}" class="px" preserveAspectRatio="xMidYMid slice" href="{uri(f"wall-{theme}.png")}"/>' + "".join(parts)
    letters = "".join(f'<path id="{k[0]}{ord(k[1])}" d="{GLYPHS[k][1]}"/>' for k in sorted(USED))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{alt}"><style>{css}</style>'
            f'<defs>{letters}<clipPath id="all"><rect width="{W}" height="{H}" rx="10"/></clipPath></defs><g clip-path="url(#all)">{body}</g></svg>')


if __name__ == "__main__":
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"u={LOGIN}"], capture_output=True, check=True, timeout=30, encoding="utf-8").stdout
    user = json.loads(out)["data"]["user"]
    (HERE / "out").mkdir(exist_ok=True)
    for theme in THEMES:
        for name, phone in (("desktop", False), ("phone", True)):
            (HERE / "out" / f"{name}-{theme}.svg").write_text(build(theme, user, phone), encoding="utf-8")
