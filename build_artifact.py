#!/usr/bin/env python3
"""Render the master document as a self-contained HTML artifact.

NOTE on image encoding: the web PNGs MUST be true-colour with alpha flattened.
An earlier version used ImageMagick's `PNG8:` with `-colors 64` to save bytes;
those files passed a structural chunk-walk but decoded with corrupt black
regions in browsers. Byte savings were not worth it (2.8 MB vs 1.0 MB, against
a 16 MB budget). Regenerate them with:

    convert src.png -resize 1200x -background '#fbfaf7' -alpha remove -alpha off \
            -define png:compression-level=9 -strip out.png
"""
import base64, os, re, subprocess, html

ROOT=os.path.dirname(os.path.abspath(__file__))
WEB=os.path.join(ROOT,"build","web")

FIGCAP={
 "D01":"Every vertical is two halves. The return path is the one that decides your efficiency.",
 "D02":"Voltage peaks at the tip; current peaks at the feedpoint. V² weighting puts ~82% of the ground coupling in the outer half.",
 "D03":"N6LF, QEX Mar/Apr 2009 Part 3, Table 4. Getting the wire off the ground is worth ~5 dB; the shape is worth under 1 dB.",
 "D04":"One radial is a bent dipole, not a ground plane.",
 "D05":"Fold the tail back parallel and clear. Do not twist it around the wire, and never coil it.",
 "D06":"Four antenna threads drawn to true scale. Three pairs will cross-thread and destroy a mount.",
 "D07":"Squares in true relative area. On 10 m one cloth essentially is a ground screen; on 40 m you would need 25.",
 "D08":"A choke does not isolate the shield. Skin effect makes its inside and outside two separate conductors.",
 "D09":"Where PVC risers actually break, and the plug that stops it.",
 "D10":"The order is the trick: the ground system changes your tuning, so it goes down before the analyser comes out.",
 "D11":"Tripling coil Q buys 1.4 dB over perfect ground and 0.35 dB over a poor one.",
 "D12":"Tip height is what decouples you. Feedpoint height is a refinement worth about half a decibel.",
 "D13":"Four tests, ordered by how common the cause actually is.",
 "D14":"PVC only competes by being fat. Guy it before you buy anything stiffer.",
 "D15":"Rules vary by park unit, not by agency.",
 "D16":"One S-unit is 6 dB. Nothing in this package moves the needle a full S-unit \u2014 what a few dB changes is the marginal contact.",
}
def datauri(code):
    for f in os.listdir(WEB):
        if f.startswith(code):
            with open(os.path.join(WEB,f),"rb") as fh:
                return "data:image/png;base64,"+base64.b64encode(fh.read()).decode()
    raise FileNotFoundError(code)

body = subprocess.run(["pandoc","-f","markdown","-t","html5","--no-highlight",
                       os.path.join(ROOT,"portable-vertical-reference.md")],
                      capture_output=True,text=True,check=True).stdout

# --- figures: turn "See Dnn (caption)." into an embedded figure
def figure(m):
    code=m.group(1)
    return (f'<figure class="fig"><img src="{datauri(code)}" alt="{html.escape(FIGCAP.get(code,code))}" loading="lazy">'
            f'<figcaption><span class="figno">{code}</span>{html.escape(FIGCAP.get(code,""))}</figcaption></figure>')
body = re.sub(r'<p><em>See (D\d\d)[^<]*</em></p>', figure, body)

# --- section ids + eyebrow numbering (the document really is numbered)
secs=[]
def h2(m):
    t=m.group(1)
    num=""; label=t
    mm=re.match(r'^(\d+)\.\s+(.*)$',t)
    if mm: num, label = mm.group(1), mm.group(2)
    elif t.startswith("Appendix"):
        mm2=re.match(r'^Appendix ([AB])\s*—\s*(.*)$',t)
        if mm2: num, label = mm2.group(1), mm2.group(2)
    sid="s"+(num or re.sub(r'\W+','',t)[:8]).lower()
    secs.append((sid,num,re.sub(r'<[^>]+>','',label)))
    eb=f'<span class="eyebrow">{num}</span>' if num else ''
    return f'<h2 id="{sid}">{eb}<span>{label}</span></h2>'
body = re.sub(r'<h2[^>]*>(.*?)</h2>', h2, body, flags=re.S)
body = re.sub(r'<h3[^>]*>(.*?)</h3>', lambda m:f'<h3>{m.group(1)}</h3>', body, flags=re.S)

# --- tables get their own scroll container.
# NOTE: pandoc emits <table style="width:100%;"> for tables with explicit column widths and a
# bare <table> otherwise. Matching only the bare form left an unbalanced </div> that closed
# <main> early and dumped the rest of the page into the nav-rail grid column. Match both.
body = re.sub(r'<table(\s[^>]*)?>', lambda m: '<div class="tw"><table%s>' % (m.group(1) or ''), body)
body = body.replace("</table>", "</table></div>")
_open, _close = body.count('<div'), body.count('</div>')
assert _open == _close, f"div imbalance in body: {_open} open, {_close} close"
# --- blockquotes carrying the key claims
body = body.replace("<blockquote>", '<blockquote class="claim">')

toc = "\n".join(
  f'<li><a href="#{sid}"><span class="tn">{num or "&#183;"}</span>{html.escape(lab)}</a></li>'
  for sid,num,lab in secs)

CSS = """
:root{
  --paper:#F6F7F7; --panel:#FFFFFF; --ink:#15181A; --ink-mid:#545B60; --ink-soft:#838B90;
  --rule:#D7DCDE; --rule-soft:#E7EBEC; --accent:#A63C28; --accent-soft:#F0E2DE;
  --cool:#2F5D78; --cool-soft:#E0E8ED; --good:#47663A; --warn:#856012;
  --shadow:0 1px 2px rgba(21,24,26,.05),0 8px 24px -12px rgba(21,24,26,.14);
}
:root:not([data-theme="light"]) { }
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --paper:#14171A; --panel:#1B1F23; --ink:#E7EAEB; --ink-mid:#A5ADB2; --ink-soft:#7C858B;
    --rule:#2C3238; --rule-soft:#232930; --accent:#D9705A; --accent-soft:#3A241F;
    --cool:#7FB0CC; --cool-soft:#1E2C36; --good:#8FB07F; --warn:#C8A057;
    --shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px -14px rgba(0,0,0,.6);
  }
}
:root[data-theme="dark"]{
  --paper:#14171A; --panel:#1B1F23; --ink:#E7EAEB; --ink-mid:#A5ADB2; --ink-soft:#7C858B;
  --rule:#2C3238; --rule-soft:#232930; --accent:#D9705A; --accent-soft:#3A241F;
  --cool:#7FB0CC; --cool-soft:#1E2C36; --good:#8FB07F; --warn:#C8A057;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px -14px rgba(0,0,0,.6);
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--paper); color:var(--ink);
  font-family:"Source Serif 4",Georgia,"Times New Roman",serif;
  font-size:18px; line-height:1.62; font-synthesis-weight:none;
}
.wrap{max-width:1180px;margin:0 auto;padding:0 28px 120px;display:grid;grid-template-columns:1fr;gap:0}
@media(min-width:1080px){ .wrap{grid-template-columns:212px minmax(0,1fr);gap:56px;padding-right:40px} }

/* ---------- masthead ---------- */
header.mast{grid-column:1/-1;padding:78px 0 30px;border-bottom:2px solid var(--ink);margin-bottom:44px}
.kicker{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:11.5px;font-weight:600;
  letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin:0 0 18px}
h1{font-family:"IBM Plex Sans",system-ui,sans-serif;font-weight:600;letter-spacing:-.022em;
  font-size:clamp(2.3rem,5.4vw,3.5rem);line-height:1.04;margin:0 0 20px;text-wrap:balance;max-width:17ch}
.standfirst{font-size:clamp(1.05rem,2vw,1.24rem);color:var(--ink-mid);max-width:62ch;margin:0 0 26px;line-height:1.52}
.meta{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:11.5px;color:var(--ink-soft);
  display:flex;flex-wrap:wrap;gap:8px 22px;letter-spacing:.02em}
.meta b{color:var(--ink-mid);font-weight:500}

/* ---------- nav rail ---------- */
nav.rail{display:none}
@media(min-width:1080px){
  nav.rail{display:block;position:sticky;top:0;align-self:start;max-height:100vh;overflow-y:auto;
    padding:8px 0 40px;font-family:"IBM Plex Sans",system-ui,sans-serif}
  nav.rail h2{font-size:10.5px;letter-spacing:.15em;text-transform:uppercase;color:var(--ink-soft);
    margin:0 0 14px;font-weight:600;border:0;padding:0}
  nav.rail ol{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:1px}
  nav.rail a{display:grid;grid-template-columns:22px 1fr;gap:8px;align-items:baseline;
    padding:5px 8px 5px 0;color:var(--ink-mid);text-decoration:none;font-size:13.2px;line-height:1.32;
    border-left:2px solid transparent;padding-left:10px;transition:color .15s,border-color .15s}
  nav.rail a:hover{color:var(--accent);border-left-color:var(--accent)}
  nav.rail a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .tn{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--ink-soft);font-weight:500}
}
main{min-width:0}

/* ---------- headings ---------- */
h2{font-family:"IBM Plex Sans",system-ui,sans-serif;font-weight:600;letter-spacing:-.012em;
  font-size:clamp(1.5rem,2.9vw,1.98rem);line-height:1.16;margin:76px 0 8px;padding-top:26px;
  border-top:1px solid var(--rule);text-wrap:balance;display:flex;gap:14px;align-items:baseline}
h2 .eyebrow{font-family:"IBM Plex Mono",monospace;font-size:.62em;font-weight:500;color:var(--accent);
  letter-spacing:0;flex:none}
h3{font-family:"IBM Plex Sans",system-ui,sans-serif;font-weight:600;font-size:1.08rem;letter-spacing:-.004em;
  margin:40px 0 6px;color:var(--ink);text-wrap:balance;line-height:1.3}
h2+h3{margin-top:26px}

/* ---------- prose ---------- */
p,ul,ol{max-width:68ch}
p{margin:0 0 1.05em}
ul,ol{margin:0 0 1.15em;padding-left:1.3em}
li{margin:0 0 .42em}
li::marker{color:var(--ink-soft)}
strong{font-weight:600;color:var(--ink)}
em{font-style:italic}
a{color:var(--accent);text-underline-offset:2px;text-decoration-thickness:1px}
hr{border:0;border-top:1px solid var(--rule);margin:56px 0}
code{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:.855em;background:var(--rule-soft);
  padding:.12em .38em;border-radius:3px;color:var(--ink)}

/* ---------- the claims ---------- */
blockquote.claim{margin:30px 0;padding:20px 26px;background:var(--accent-soft);
  border-left:3px solid var(--accent);border-radius:0 4px 4px 0;max-width:68ch}
blockquote.claim p{margin:0 0 .6em;font-size:1.06rem;line-height:1.5;color:var(--ink)}
blockquote.claim p:last-child{margin:0}
blockquote.claim strong{color:var(--accent)}

/* ---------- tables ---------- */
.tw{overflow-x:auto;margin:26px 0 30px;border:1px solid var(--rule);border-radius:5px;background:var(--panel)}
table{border-collapse:collapse;width:100%;font-family:"IBM Plex Sans",system-ui,sans-serif;
  font-size:14.2px;line-height:1.42;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:9px 15px;border-bottom:1px solid var(--rule-soft);vertical-align:top}
thead th{font-weight:600;font-size:11px;letter-spacing:.075em;text-transform:uppercase;
  color:var(--ink-soft);background:var(--rule-soft);border-bottom:1px solid var(--rule);white-space:nowrap}
tbody tr:last-child td{border-bottom:0}
td strong{font-weight:600}

/* ---------- figures ---------- */
figure.fig{margin:38px 0 40px;padding:0}
@media(min-width:1080px){ figure.fig{margin-left:-72px;margin-right:-8px} }
figure.fig img{display:block;width:100%;height:auto;border:1px solid var(--rule);border-radius:5px;
  background:#fbfaf7;box-shadow:var(--shadow)}
figcaption{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:12.6px;line-height:1.5;
  color:var(--ink-soft);margin-top:11px;display:flex;gap:10px;align-items:baseline;max-width:78ch}
.figno{font-family:"IBM Plex Mono",monospace;font-size:10.5px;font-weight:600;color:var(--accent);
  border:1px solid var(--accent);border-radius:3px;padding:1px 5px;flex:none;letter-spacing:.03em}

footer{grid-column:1/-1;margin-top:88px;padding-top:26px;border-top:2px solid var(--ink);
  font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:13px;color:var(--ink-soft);
  display:flex;flex-wrap:wrap;gap:8px 28px;max-width:none}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
"""

HTML = f"""<title>Portable HF Antennas</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header class="mast">
    <p class="kicker">Field reference &#183; version 1.0</p>
    <h1>Portable HF Antennas</h1>
    <p class="standfirst">Almost everything written about verticals describes a full-size quarter wave with a
      proper radial field. This is about the other antenna &mdash; the short, coil-loaded one you actually
      carry to a park or a summit, where the rules are different and the ground system decides whether
      anyone hears you.</p>
    <div class="meta">
      <span><b>9,400 words</b></span><span><b>15</b> diagrams</span>
      <span><b>331</b> cached sources</span><span>Feet primary, metric in parentheses</span>
      <span>22 August 2026</span>
    </div>
  </header>
  <nav class="rail" aria-label="Contents">
    <h2>Contents</h2>
    <ol>{toc}</ol>
  </nav>
  <main>{body}</main>
  <footer>
    <span>Every figure is cited or marked as an author calculation.</span>
    <span>Appendix B lists what could not be sourced.</span>
  </footer>
</div>
"""
# final structural guard on the whole page
_o, _c = HTML.count('<div'), HTML.count('</div>')
assert _o == _c, f"div imbalance in page: {_o} open, {_c} close"

out=os.path.join(ROOT,"build","portable-vertical-reference.html")
open(out,"w").write(HTML)
print(f"{out}  {os.path.getsize(out)/1e6:.2f} MB  |  sections: {len(secs)}  |  figures embedded: {HTML.count('figure class')}")
