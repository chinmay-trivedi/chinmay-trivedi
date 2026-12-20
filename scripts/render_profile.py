"""Render assets/*.svg from live GitHub data. README.md is hand-edited except asset paths and the metrics alt text; run: python scripts/render_profile.py"""
import hashlib, json, re, subprocess
from pathlib import Path
from xml.sax.saxutils import escape

USER, REPO = "chinmay-trivedi", "SeriLogExamples"
OUT = Path(__file__).resolve().parent.parent / "assets"
FONT = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"
THEMES = {
    "light": dict(bg="#f6f8fa", fg="#1f2328", muted="#59636e", accent="#0969da", line="#d1d9e0"),
    "dark": dict(bg="#0d1117", fg="#e6edf3", muted="#9198a1", accent="#4493f8", line="#30363d"),
}


def gh(*args):
    try:
        out = subprocess.run(["gh", "api", *args], capture_output=True, text=True, check=True).stdout
    except FileNotFoundError:
        raise SystemExit("render_profile: the gh CLI is not installed or not on PATH (https://cli.github.com)")
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"render_profile: `gh api {' '.join(args)}` failed (exit {e.returncode}):\n{e.stderr.strip()}")
    return json.loads(out)


def attr(s):
    return escape(s, {'"': "&quot;"})


def describe(stats):
    """One sentence for both the SVG aria-label and the README alt text, so they cannot drift from the image."""
    return ", ".join(f"{v} {k}" + (f" on {sub}" if sub else "") for v, k, sub in stats)


def hero(t):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 260" role="img" aria-label="Chinmay Trivedi, .NET Solution Architect and Team Lead">
<rect width="1200" height="260" rx="12" fill="{t['bg']}" stroke="{t['line']}"/>
<rect x="60" y="64" width="64" height="6" rx="3" fill="{t['accent']}"/>
<text x="60" y="130" font-family="{FONT}" font-size="56" font-weight="700" fill="{t['fg']}">Chinmay Trivedi</text>
<text x="60" y="172" font-family="{FONT}" font-size="26" fill="{t['fg']}">.NET Solution Architect &amp; Team Lead</text>
<text x="60" y="210" font-family="{FONT}" font-size="20" fill="{t['muted']}">Cloud-native systems · AI integration · Mentoring</text>
</svg>
"""


def button(t, label, width):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="40" viewBox="0 0 {width} 40" role="img" aria-label="{attr(label)}">
<rect x="0.5" y="0.5" width="{width-1}" height="39" rx="8" fill="{t['bg']}" stroke="{t['line']}"/>
<text x="{width/2}" y="25" text-anchor="middle" font-family="{FONT}" font-size="17" font-weight="600" fill="{t['accent']}">{escape(label)}</text>
</svg>
"""


def metrics(t, stats):
    w = 1200 / len(stats)
    cells = "".join(
        f'<text x="{w*i+w/2}" y="60" text-anchor="middle" font-family="{FONT}" font-size="52" font-weight="700" fill="{t["fg"]}">{escape(v)}</text>'
        f'<text x="{w*i+w/2}" y="92" text-anchor="middle" font-family="{FONT}" font-size="24" fill="{t["muted"]}">{escape(k)}</text>'
        + (f'<text x="{w*i+w/2}" y="118" text-anchor="middle" font-family="{FONT}" font-size="18" fill="{t["muted"]}">{escape(sub)}</text>' if sub else "")
        for i, (v, k, sub) in enumerate(stats)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 136" role="img" aria-label="{attr(describe(stats))}">
<rect width="1200" height="136" rx="12" fill="{t['bg']}" stroke="{t['line']}"/>{cells}
</svg>
"""


def write(name, theme, svg):
    """Hashed filename so GitHub's image cache can never serve a stale asset; README refs are rewritten to match."""
    digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
    for old in OUT.glob(f"{name}-{theme}*.svg"):
        old.unlink()
    (OUT / f"{name}-{theme}-{digest}.svg").write_text(svg, encoding="utf-8")
    readme = OUT.parent / "README.md"
    text = readme.read_bytes().decode("utf-8")  # keep existing line endings
    readme.write_text(re.sub(rf"\./assets/{name}-{theme}(-[0-9a-f]{{8}})?\.svg", f"./assets/{name}-{theme}-{digest}.svg", text), encoding="utf-8", newline="")


def main():
    user = gh(f"users/{USER}")
    repo = gh(f"repos/{USER}/{REPO}")
    merged = gh("-X", "GET", "search/issues", "-f", f"q=repo:{USER}/{REPO} is:pr is:merged -author:app/dependabot")["total_count"]
    stats = [("15+", "years in .NET", ""), (str(user["public_repos"]), "public repos", ""), (str(merged), "merged PRs", REPO), (str(repo["stargazers_count"]), "stars", REPO)]
    OUT.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        write("hero", name, hero(t))
        write("metrics", name, metrics(t, stats))
        write("linkedin", name, button(t, "LinkedIn", 138))
        write("stackoverflow", name, button(t, "Stack Overflow", 160))
    readme = OUT.parent / "README.md"
    text, n = re.subn(r'(<img src="\./assets/metrics-[^"]*" alt=")[^"]*', lambda m: m[1] + attr(describe(stats)), readme.read_bytes().decode("utf-8"))
    if n != 1:
        raise SystemExit(f"render_profile: expected 1 metrics <img> in README.md, found {n}")
    readme.write_text(text, encoding="utf-8", newline="")
    print(stats)


if __name__ == "__main__":
    main()
