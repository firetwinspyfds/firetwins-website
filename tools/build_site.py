"""Builds the static FireTwins website into webpage/site (plain HTML, CSS, JS; no framework, no runtime build step).

Run:  python webpage/tools/build_site.py
Re-running rewrites every .html, css/style.css, js/main.js, the logo/favicon, sitemap.xml and robots.txt.
It never touches simulation/media, validation/img, validation/files, software/img (animations, plots, copied validation material) or assets/img (logo).
Domain, contact email and repository address are set once in the SETTINGS block below.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / "site"

# ---- SETTINGS ------------------------------------------------------------------------------------------------------
DOMAIN = "https://www.fire-twins.com"
EMAIL = "support@fire-twins.com"
REPO = "https://github.com/firetwinspyfds/FireTwins"          # public source repository (confirm before launch)
RELEASES = REPO + "/releases"
INSTALLER_VERSION = "0.3.3"
RELEASE_TAG = "v0.3.3"   # GitHub tag of the Release that holds the installer
INSTALLER = RELEASES + "/download/" + RELEASE_TAG + "/FireTwins-Setup-" + INSTALLER_VERSION + ".exe"
INSTALLER_SHA256 = "bdc6236c2f4822203d0b0e416eed83f940069e6fba3a91d8a823ef8136ea6e23"
INSTALLER_SIZE = "250 MB"
FDS_VERSION = "6.10.1"
STATUS_DATE = "14 December 2026"
# --------------------------------------------------------------------------------------------------------------------

NAV = [("index.html", "Home"), ("simulation/index.html", "Simulation"), ("validation/index.html", "Validation"),
       ("software/index.html", "Software"), ("about.html", "About"), ("contact.html", "Contact")]

CASES = {
    "aalto": dict(name="Aalto Woods", folder="aalto", page="aalto.html",
                  blurb="Wood combustion cases from the FDS validation suite: spruce and pine, flaming and smouldering, with and without nitrogen, plus two room-corner cases.",
                  hasl2="14 of 16 (all cone-calorimeter cases; the two room-corner cases are not run)"),
    "arup": dict(name="ARUP Tunnel", folder="arup", page="arup.html",
                 blurb="A tunnel fire case from the FDS validation suite.", hasl2=False),
    "atf": dict(name="ATF Corridors", folder="atf_corridors", page="atf-corridors.html",
                blurb="Corridor fire cases at 50, 100, 240, 250 and 500 kW and a mixed-power case.", hasl2=False),
    "disp": dict(name="Atmospheric Dispersion", folder="atmospheric_dispersion", page="atmospheric-dispersion.html",
                 blurb="Three plume-rise cases from the FDS validation suite.", hasl2="3 of 3"),
}


def case_counts(folder: str):
    """(files compared, files with no real difference) read from the comparison index that sits in the case folder."""
    p = SITE / "validation" / "files" / folder / "diff_html" / "index.html"
    t = p.read_text(encoding="utf-8")
    t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    return t.count("generated | reference"), len(re.findall(r" identical generated", t))


# ---- shared page frame -----------------------------------------------------------------------------------------------
def frame(rel: str, title: str, desc: str, body: str, og_image: str = "simulation/media/hero-couch-fire-poster.jpg", ld: str = "") -> str:
    depth = rel.count("/")
    root = "../" * depth
    url = f"{DOMAIN}/{rel}" if rel != "index.html" else DOMAIN + "/"
    nav = ""
    for href, label in NAV:
        cur = ' aria-current="page"' if (href == rel or (href != "index.html" and "/" in href and rel.startswith(href.split("/")[0] + "/"))) else ""
        nav += f'<li><a href="{root}{href}"{cur}>{label}</a></li>'
    full_title = title if title.startswith("FireTwins") else f"{title} | FireTwins"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="FireTwins">
<meta property="og:title" content="{html.escape(full_title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{DOMAIN}/{og_image}">
<meta name="theme-color" content="#0f2742">
<link rel="icon" href="{root}assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}css/style.css">
{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="{root}index.html" aria-label="FireTwins home"><img src="{root}assets/img/logo.svg" alt="" width="34" height="34"><span>FireTwins</span></a>
    <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav" aria-label="Menu"><span></span><span></span><span></span></button>
    <nav id="site-nav" aria-label="Main"><ul>{nav}</ul></nav>
  </div>
</header>
<main id="main">
{body.replace("{ROOT}", root)}
</main>
<footer class="site-footer">
  <div class="wrap foot">
    <div>
      <strong>FireTwins</strong><br>
      Fire simulation with FDS, backed by open and reproducible validation.<br>
      <a href="mailto:{EMAIL}">{EMAIL}</a>
    </div>
    <ul class="foot-links">
      <li><a href="{root}simulation/index.html">Simulation and consulting</a></li>
      <li><a href="{root}validation/index.html">Validation</a></li>
      <li><a href="{root}software/index.html">Software</a></li>
      <li><a href="{root}legal.html">Legal and licence</a></li>
      <li><a href="{root}privacy.html">Privacy policy</a></li>
    </ul>
    <p class="small">Simulation results are engineering aids and must be checked by a qualified engineer. FDS and Smokeview are developed by NIST and are not part of FireTwins.</p>
  </div>
</footer>
<script src="{root}js/main.js" defer></script>
</body>
</html>
"""


def video(name: str, label: str, caption: str, hero: bool = False) -> str:
    cls = "media hero-media" if hero else "media"
    return f"""<figure class="{cls}">
  <video muted loop playsinline preload="none" poster="{{ROOT}}simulation/media/{name}-poster.jpg" aria-label="{html.escape(label)}" controls>
    <source data-src="{{ROOT}}simulation/media/{name}.webm" type="video/webm">
    <source data-src="{{ROOT}}simulation/media/{name}.mp4" type="video/mp4">
  </video>
  <button class="vbtn" type="button" aria-label="Pause animation" hidden>Pause</button>
  <figcaption>{caption}</figcaption>
</figure>"""


PAGES: dict[str, str] = {}


def add(rel, title, desc, body, **kw):
    PAGES[rel] = frame(rel, title, desc, body, **kw)


# ---- Home -------------------------------------------------------------------------------------------------------------
total_files = sum(case_counts(c["folder"])[0] for c in CASES.values())
ident_files = sum(case_counts(c["folder"])[1] for c in CASES.values())

org_ld = f"""<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Organization","name":"FireTwins","url":"{DOMAIN}/","email":"{EMAIL}","logo":"{DOMAIN}/assets/img/logo.svg"}}</script>"""

add("index.html", "FireTwins: fire simulation you can verify",
    "FDS fire and smoke modelling for buildings, tunnels and industrial spaces, backed by open tools and published validation.",
    f"""
<section class="hero hero-single" aria-label="FireTwins">
  <div class="slide-bg"><video class="hero-video" muted loop playsinline preload="none" poster="{{ROOT}}simulation/media/hero-couch-fire-poster.jpg" aria-label="Animated 3D view of a simulated couch fire with smoke and temperature slices"><source data-src="{{ROOT}}simulation/media/hero-couch-fire.webm" type="video/webm"><source data-src="{{ROOT}}simulation/media/hero-couch-fire.mp4" type="video/mp4"></video></div>
  <div class="hero-inner wrap">
    <p class="eyebrow">Fire engineering &middot; CFD experts</p>
    <h1>FireTwins</h1>
    <ul class="hero-points">
      <li><a href="{{ROOT}}simulation/index.html">Fire dynamics simulations using FDS/SMV</a></li>
      <li><a href="{{ROOT}}validation/index.html">Extensive Verification &amp; Validation</a></li>
      <li><a href="{{ROOT}}software/index.html">Free, open-source graphical user interface for FDS/SMV</a></li>
    </ul>
  </div>
</section>

<section class="wrap section">
  <h2>What we do</h2>
  <div class="cards">
    <article class="card"><h3>Fire and smoke modelling</h3><p>Fire scenarios in buildings and infrastructure, modelled with the NIST Fire Dynamics Simulator.</p></article>
    <article class="card"><h3>Smoke control and ventilation</h3><p>Smoke movement, ventilation and tenability studies, checked against your design criteria.</p></article>
    <article class="card"><h3>Expert-run studies and reports</h3><p>Our CFD engineers run the simulations and write the report, with every input and assumption stated so the work can be checked.</p></article>
  </div>
  <p><a href="{{ROOT}}simulation/index.html">All services</a></p>
</section>

<section class="band">
  <div class="wrap section">
    <h2>Validation in the open</h2>
    <p class="lead2">We publish our validation work so you can check it. We are testing FireTwins against all 111 case sets of the NIST FDS Validation Guide and show where each one stands, including those not started. For the first {len(CASES)} case sets, an automatic comparison against the official input shows <strong>no real differences in {ident_files} of {total_files} input files</strong>, and two of them also compare simulated results with the experiment.</p>
    <p><a class="btn" href="{{ROOT}}validation/index.html">Open the validation</a></p>
  </div>
</section>

<section class="wrap section two">
  <div>
    <h2>Free, open-source software</h2>
    <p>FireTwins is a desktop program for building, running and viewing FDS models. It is free software under the GNU General Public License, and its source code is public.</p>
    <p><a class="btn ghost-dark" href="{{ROOT}}software/index.html">About the software</a></p>
  </div>
  <div>{video("room-temperature", "Animated temperature slice through a compartment with a door opening", "Compartment with a door opening, temperature slice. Demonstration model.")}</div>
</section>
""", ld=org_ld)

# ---- Services ---------------------------------------------------------------------------------------------------------
add("simulation/index.html", "Consulting services",
    "FDS fire simulation run and reported by senior CFD experts: fire and smoke modelling, smoke control and tenability studies.",
    f"""
<section class="wrap section page-head">
  <h1>Consulting: FDS fire simulation, run and reported by CFD experts</h1>
  <p class="lead2">Every FireTwins study is carried out by senior computational fluid dynamics (CFD) engineers with more than 30 years of combined hands-on experience. We build the model, run the simulations in FDS and deliver a clear engineering report. You receive the answers and the evidence behind them, without having to run or interpret a CFD tool yourself.</p>
</section>
<section class="wrap section">
  <h2>What we deliver</h2>
  <div class="cards">
    <article class="card"><h3>Fire and smoke simulation</h3><p>Design fires, smoke spread, temperatures and visibility in buildings, tunnels, car parks and industrial spaces, simulated with the NIST Fire Dynamics Simulator (FDS).</p></article>
    <article class="card"><h3>Smoke control and tenability</h3><p>Ventilation and smoke-control concepts, and conditions along escape routes over time, compared with the criteria you specify.</p></article>
    <article class="card"><h3>A report you can check</h3><p>Results, conclusions, inputs, assumptions and FDS version, stated in full so an independent reviewer can repeat the work.</p></article>
  </div>
  <p><a href="{{ROOT}}simulation/gallery.html">See animations from our simulations (gallery)</a></p>
  <p class="small">We provide simulation studies and reports. We do not sell training or software support packages.</p>
</section>
<section class="band"><div class="wrap section">
  <h2>How a study runs</h2>
  <ol class="steps">
    <li><strong>Brief.</strong> You share drawings, the fire-safety question and the criteria that apply.</li>
    <li><strong>Expert modelling.</strong> Our CFD engineers build the FDS model and record every assumption.</li>
    <li><strong>Simulation and checks.</strong> We run FDS, check the mesh and numerics, and test sensitivity where it matters.</li>
    <li><strong>Report.</strong> Results, inputs and assumptions are delivered, open to independent review.</li>
  </ol>
  <p class="small">Simulation results are engineering aids and must be checked by a qualified engineer before they are used for design decisions.</p>
  <p><a class="btn" href="mailto:{EMAIL}?subject=Quote%20request">Request a quote</a></p>
</div></section>
""")

# ---- Validation hub: register of all 111 case sets, read from tools/cases.json (written by validation/tools/export_site_cases.py) ----
CASES_DATA = json.loads((Path(__file__).resolve().parent / "cases.json").read_text(encoding="utf-8"))
ALL_CASES = CASES_DATA["cases"]
STAGE_NAMES = ["Not started", "Generated", "Inputs compared", "Run", "Results compared"]
n_total = len(ALL_CASES)
n_gen = sum(c["stage"] >= 1 for c in ALL_CASES)
n_cmp = sum(c["stage"] >= 2 for c in ALL_CASES)
n_match = sum(c["result"].startswith("No real difference") for c in ALL_CASES)
n_res = sum(c["stage"] >= 4 for c in ALL_CASES)
n_sparse = sum(c.get("flag") == "sparse" for c in ALL_CASES)
topics = sorted({c["topic"] for c in ALL_CASES})


def _chip(stage, flag=""):
    if flag == "sparse":
        return '<span class="chip sp">Guide too sparse</span>'
    return f'<span class="chip st{stage}">{STAGE_NAMES[stage]}</span>'


def _simtxt(c):
    s = c.get("sim")
    if not s:
        return "Nothing has been simulated, so no result of FDS is shown and the case is not verified."
    t = float(s["sim_time"]) if s["sim_time"] else 0
    if s["status"] == "COMPLETED":
        return f"We ran the first generated input ({html.escape(s['file'])}) with FDS 6.10.1 to its end ({t:g} s simulated, about {s['wall_min']} min on 2 cores). No comparison with the experiment is shown yet, so the case is not verified."
    if s["status"] == "TIMEOUT":
        return f"We ran the first generated input ({html.escape(s['file'])}) with FDS 6.10.1. It started and ran without errors but was stopped at the 30 minute cap after {t:g} s of simulated time. This is a partial run. No comparison with the experiment is shown, so the case is not verified."
    return f"The first generated input ({html.escape(s['file'])}) was run with FDS 6.10.1 and failed: {html.escape(s['note'])}. The case is not verified."

def _result(c):
    if not c["result"]:
        return '<span class="muted">-</span>'
    cls = "ok" if c["result"].startswith("No real difference") else ("muted" if c.get("flag") == "sparse" else "warn")
    return f'<span class="res {cls}">{html.escape(c["result"])}</span>'


reg_rows = ""
for c in ALL_CASES:
    name = html.escape(c["name"])
    link = f'<a href="{{ROOT}}validation/{c["page"]}">{name}</a>' if c["page"] else name
    reg_rows += (f'<tr data-topic="{html.escape(c["topic"])}" data-stage="{"sp" if c.get("flag") == "sparse" else c["stage"]}" data-text="{html.escape((c["sec"] + " " + c["name"] + " " + c["topic"]).lower())}">'
                 f'<td>{c["sec"]}</td><td>{link}</td><td>{html.escape(c["topic"])}</td><td>{_chip(c["stage"], c.get("flag", ""))}</td><td>{_result(c)}</td><td>{c["ref_files"] or "-"}</td></tr>')
topic_opts = "".join(f'<option value="{html.escape(t)}">{html.escape(t)}</option>' for t in topics)
cmp_rows = ""
for c in sorted((c for c in ALL_CASES if c["stage"] >= 2 and c.get("flag") != "sparse"), key=lambda c: [int(x) for x in c["sec"].split(".")]):
    res = c["result"].split(";")[0].replace("Differences found: ", "")
    cmp_rows += (f'<tr><td>{c["sec"]}</td><td><a href="../validation/{c["page"]}">{html.escape(c["name"])}</a></td><td>{html.escape(c["topic"])}</td>'
                 f'<td>{c["ref_files"]}</td><td>{html.escape(res)}</td></tr>')
n_cmp_rows = cmp_rows.count("<tr>")
stage_opts = "".join(f'<option value="{i}">{n}</option>' for i, n in enumerate(STAGE_NAMES)) + '<option value="sp">Guide too sparse</option>'

add("validation/index.html", "Validation",
    "FireTwins validation against the 111 case sets of the NIST FDS Validation Guide: what is built, what has been compared and what has been simulated, stated plainly.",
    f"""
<section class="wrap section page-head">
  <h1>Validation</h1>
  <p class="lead2">We are testing FireTwins against all 111 case sets of the FDS Validation Guide, published by NIST. This page shows where every case stands today, including those we have not started. Each step is defined below, and a case is never called validated because a file was generated.</p>
</section>
<section class="wrap section">
  <div class="stats">
    <div class="stat"><b>{n_total}</b>case sets in the guide</div>
    <div class="stat"><b>{n_gen}</b>generated in FireTwins</div>
    <div class="stat"><b>{n_cmp}</b>inputs compared with the NIST input</div>
    <div class="stat"><b>{n_match}</b>with no real input difference</div>
    <div class="stat"><b>{n_res}</b>results compared with the experiment</div>
    <div class="stat"><b>{n_sparse}</b>cannot be built from the guide alone</div>
  </div>
  <p class="small">Of the {n_res} cases compared with an experiment, one (Aalto Woods) is partial: 14 of its 16 inputs. The guide-only cases Frankman vegetation and Restivo air flow do not agree well enough to count as validated. Status as of {STATUS_DATE}.</p>

  <h2>How a case moves forward</h2>
  <ol class="ladder">
    <li><strong>Generated.</strong> We build the FDS input in FireTwins.</li>
    <li><strong>Inputs compared.</strong> The input file is compared line by line with the official NIST input. Every real difference is counted.</li>
    <li><strong>Run.</strong> FDS simulates the input.</li>
    <li><strong>Results compared.</strong> The simulated results are compared with the experiment and the outcome is published, favourable or not.</li>
  </ol>
  <p class="small"><strong>Guide too sparse</strong> marks a case whose guide section describes the experiment but gives no table, no figure and no dimensions to build an input from. We do not invent values for these. <a href="{{ROOT}}validation/sparse.html">See what each one lacks</a>.</p>
  <p><a href="{{ROOT}}validation/method.html">Read the method, including how we build a case from the guide alone</a></p>

  <h2>Cases with inputs compared with the NIST input so far ({n_cmp_rows})</h2>
  <p class="small">Each of these was built in FireTwins and compared line by line with NIST's input (cases 3.5 and later from the guide text and figures alone; the first four with the official input at hand). The numbers are real differences per file (benign ones, such as ordering or rounding, are not counted). A difference is not an error: the guide often leaves a value open. Every case page lists the causes one by one.</p>
  <div class="table-wrap"><table class="register">
    <thead><tr><th>Guide §</th><th>Case</th><th>Topic</th><th>Files</th><th>Result</th></tr></thead>
    <tbody>{cmp_rows}</tbody>
  </table></div>

  <h2>All {n_total} case sets</h2>
  <div class="filters" role="search">
    <label>Search <input type="search" id="vq" placeholder="Case name or guide section"></label>
    <label>Topic <select id="vt"><option value="">All topics</option>{topic_opts}</select></label>
    <label>Status <select id="vs"><option value="">All</option>{stage_opts}</select></label>
    <span class="small" id="vc" aria-live="polite"></span>
  </div>
  <div class="table-wrap"><table class="register" id="vreg">
    <thead><tr><th>Guide §</th><th>Case</th><th>Topic</th><th>Status</th><th>Result</th><th>NIST input files</th></tr></thead>
    <tbody>{reg_rows}</tbody>
  </table></div>
  <p class="small">Reference inputs: the Validation folder of the FDS repository (firemodels/fds). Results use FDS {FDS_VERSION}. The first four cases were built with the official input at hand. From 3.5 on, we build from the guide text alone.</p>
  <h2>What this does not claim</h2>
  <ul>
    <li>NIST develops and validates FDS. These cases test how FireTwins prepares and runs FDS. NIST does not endorse FireTwins or our services.</li>
    <li>An input that matches the official one shows that FireTwins writes correct FDS input. It does not show that FDS predicts a given fire. Only a published results comparison does that, within its stated differences.</li>
    <li>A difference from the official input is not an error in either input. The official input uses choices the guide does not state.</li>
  </ul>
</section>
""")

add("validation/method.html", "Validation method",
    "How FireTwins validation cases are built and compared: the four steps, the tag system for assumptions, and the change log.",
    f"""
<section class="wrap section page-head">
  <p class="eyebrow"><a href="{{ROOT}}validation/index.html">Validation</a></p>
  <h1>Method</h1>
  <p class="lead2">What we do for each case, what we count, and what we never claim.</p>
</section>
<section class="wrap section prose">
  <h2>Building a case from the guide alone</h2>
  <ol>
    <li>Read the guide's description of the case. List what it gives and what it leaves open.</li>
    <li>Build the case with the FireTwins programming interface. In the build script every value carries a tag: <strong>[G]</strong> given in the guide, <strong>[D]</strong> derived from what the guide gives, <strong>[A]</strong> assumed because the guide is silent.</li>
    <li>Compare the generated input with the official input after normalising order and default values. We count real differences and separate them by cause.</li>
    <li>Record anything about the official input that we saw while building, so the reader can judge how independent the build was.</li>
    <li>Only then, for chosen cases, run FDS and compare with the experiment.</li>
  </ol>
  <h2>What the comparison can and cannot show</h2>
  <ul>
    <li>The guide describes experiments, not complete inputs. A model built from it alone will differ from the official input in geometry, mesh, run time and measuring devices. That is expected.</li>
    <li>A match with the official input means FireTwins writes the same FDS input. It does not mean FDS predicts the fire.</li>
    <li>The official inputs are downloaded unchanged from the FDS repository and never edited.</li>
  </ul>
  <h2>Gaps in FireTwins that building the cases exposed</h2>
  <p>Building cases from the guide has already found gaps in the editor itself. Each was fixed and tested:</p>
  <ul>
    <li>Two-step simple chemistry and the ignition-temperature exclusion zone of a reaction.</li>
    <li>The flow ramp-up time and the default-surface flag of a surface.</li>
    <li>The radiation path length.</li>
    <li>Synthetic Eddy Method inputs on inlet vents.</li>
    <li>155 output quantities that FDS supports and its User Guide documents, among them mass flux through a plane.</li>
  </ul>
  <h2>Change log</h2>
  <table>
    <thead><tr><th>Date</th><th>Change</th></tr></thead>
    <tbody>
      <tr><td>2026-12-14</td><td>Guide sections 3.5 to 3.9 generated from the guide alone and compared: Backward Facing Step, Beyler Hood, BGC/GRI LNG Fires, Bittern Sprinkler, Bouchair Solar Chimney. None matches the official input. Register for all 111 case sets published.</td></tr>
      <tr><td>2026-12-11</td><td>Aalto Woods: 14 cone-calorimeter cases simulated and compared with the experiment.</td></tr>
      <tr><td>2026-12-01</td><td>First four case sets (Aalto Woods, ARUP Tunnel, ATF Corridors, Atmospheric Dispersion) compared with the official inputs.</td></tr>
    </tbody>
  </table>
</section>
""")

SPARSE = CASES_DATA.get("sparse", {})
_sp_rows = "".join(f'<tr id="{k.replace(".", "-")}"><td>{k}</td><td>{html.escape(v["name"])}</td><td>{"; ".join(html.escape(x) for x in v["lacks"])}</td></tr>' for k, v in sorted(SPARSE.items(), key=lambda kv: int(kv[0].split(".")[1])))
add("validation/sparse.html", "Cases the guide cannot build",
    "Validation guide sections that describe an experiment but give too little to build an input, and what each one lacks.",
    f"""
<section class="wrap section page-head">
  <p class="eyebrow"><a href="{{ROOT}}validation/index.html">Validation</a></p>
  <h1>Cases the guide cannot build</h1>
  <p class="lead2">Some sections of the validation guide describe an experiment and its results, but the parameters of the model are in the cited experiment report or in the NIST input, not in the guide. We cannot build an input for these from the guide alone, and we do not invent the missing values.</p>
</section>
<section class="wrap section">
  <div class="table-wrap"><table><thead><tr><th>Guide §</th><th>Case</th><th>What the guide section lacks</th></tr></thead><tbody>{_sp_rows}</tbody></table></div>
  <p class="small">The statement is read from the guide section itself: no parameter table, no figure, and few dimensional values. These cases can still be done by rebuilding the NIST input in FireTwins, which is a different test and is not part of this survey step.</p>
  <p><a href="{{ROOT}}validation/index.html">Back to all {n_total} case sets</a> · <a href="{{ROOT}}validation/method.html">Method</a></p>
</section>
""")

GO = CASES_DATA["guide_only"]


def manual_link(folder):
    """Download button for the step-by-step manual (written by validation/tools/make_manuals.py), if the case has one."""
    rel = f"validation/files/{folder}/FireTwins_User_Manual_{folder}.docx"
    f = HERE.parent / "site" / rel
    if not f.exists():
        return ""
    return (f'<p><a class="btn" href="{{ROOT}}{rel}">User manual: build this case step by step (Word, {round(f.stat().st_size / 1024)} KB)</a></p>'
            '<p class="small">Screenshots are from the FireTwins window; the dialogs were filled by a script. The manual does not validate the case.</p>')


def go_page(sec, g):
    c = next(x for x in ALL_CASES if x["sec"] == sec)
    li = lambda xs: "".join(f"<li>{html.escape(x)}</li>" for x in xs)
    causes = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td></tr>" for a, b in g["causes"])
    m = g.get("measured")
    sim, measured = _simtxt(c), ""
    if m:
        sim = f"We then ran our input with FDS {FDS_VERSION} and compared the output with the measured data (below)."
        th = "".join(f"<th>{html.escape(x)}</th>" for x in m["head"])
        body = "".join("<tr>" + "".join(f"<td>{html.escape(x)}</td>" for x in r) + "</tr>" for r in m["rows"])
        measured = (f'<h2>Comparison with the experiment</h2><p>{html.escape(m["verdict"])}</p>'
                    f'<figure class="plot"><img src="{{ROOT}}validation/img/{m["img"]}" loading="lazy" alt="{html.escape(m["alt"])}"></figure>'
                    f'<div class="table-wrap"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'
                    '<p class="small">Measured data: NIST experimental database (firemodels/exp).</p>')
    add(f"validation/{c['page']}", f"{c['name']} validation",
        f"{c['name']}: input built from the FDS Validation Guide alone and compared with the official NIST input.",
        f"""
<section class="wrap section page-head">
  <p class="eyebrow"><a href="{{ROOT}}validation/index.html">Validation</a></p>
  <h1>{html.escape(c['name'])} <span class="small">(guide section {sec})</span></h1>
  <p class="lead2">{html.escape(g['what'])}</p>
  <p>{_chip(c['stage'])} <span class="res warn">{html.escape(c['result'])}</span></p>
</section>
<section class="wrap section">
  <h2>Result</h2>
  <p>We built {html.escape(g['built'])} from the validation guide text and its figures alone, then compared each with the official NIST input. The inputs do <strong>not</strong> match. The table groups the differences by cause. {sim}</p>
  <div class="table-wrap"><table><thead><tr><th>Cause</th><th>What differs</th></tr></thead><tbody>{causes}</tbody></table></div>
  <div class="cards two-cards">
    <article class="card"><h3>What the guide gives</h3><ul>{li(g['given'])}</ul></article>
    <article class="card"><h3>What the guide leaves open</h3><ul>{li(g['open'])}</ul></article>
  </div>
  {measured}
  <h2>What this found in FireTwins</h2>
  <ul>{li(g['gaps'])}</ul>
  <h2>Download</h2>
  {manual_link(g['folder'])}
  <p><a class="btn" href="{{ROOT}}{g['zip']}">Generated inputs, build script and comparison report (zip, {g['zip_kb']} KB)</a></p>
  <p class="small">The build script tags every value as given in the guide [G], derived [D] or assumed [A]. The comparison report lists every difference.</p>
  <h2>Repeat it</h2>
  <p>Download the official input from the Validation folder of the FDS repository (firemodels/fds) and compare it with ours. To go further, run both with FDS {FDS_VERSION} and compare the output.</p>
  <p><a href="{{ROOT}}validation/index.html">Back to all {n_total} case sets</a> · <a href="{{ROOT}}validation/method.html">Method</a></p>
</section>
""")


for _sec, _g in GO.items():
    go_page(_sec, _g)



def case_page(key, c):
    n, k = case_counts(c["folder"])
    f = f"{{ROOT}}validation/files/{c['folder']}"
    l2 = ""
    if key == "aalto":
        l2 = f"""
<h2>Level 2: results comparison</h2>
<h3>Spruce, flaming, 25 kW/m²</h3>
<p> We ran the input built in FireTwins and the official reference input with the same FDS version ({FDS_VERSION}) and compared the heat release rate per unit area with the experiment.</p>
<figure class="plot"><img src="{{ROOT}}validation/img/aalto-hrr.png" width="1120" height="644" loading="lazy" alt="Heat release rate per unit area over 30 minutes: the experiment, the reference input run and the FireTwins-built input run. The two FDS curves lie on top of each other and stay below the experiment.">
<figcaption>The two FDS curves coincide. Both stay below the experiment in the early peak and the second maximum.</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>Measure</th><th>Value</th></tr></thead><tbody>
<tr><td>Peak, experiment</td><td>141.8 kW/m²</td></tr>
<tr><td>Peak, input built in FireTwins</td><td>51.6 kW/m²</td></tr>
<tr><td>Peak, reference input</td><td>51.8 kW/m²</td></tr>
<tr><td>Largest difference between the two FDS runs</td><td>0.44 kW/m²</td></tr>
<tr><td>RMS difference from the experiment</td><td>25.94 (FireTwins input) and 25.91 (reference input) kW/m²</td></tr>
</tbody></table></div>
<p>What this shows: an input built in FireTwins gives the same FDS result as the official input. It also shows that FDS under-predicts this experiment in both cases, which is consistent with the FDS curve published in the NIST validation guide. We report the difference as it is.</p>
<h3>Spruce, flaming, 35 kW/m²</h3>
<p>Same method: the input built in FireTwins and the official input, both run with FDS {FDS_VERSION}, compared with the experiment.</p>
<figure class="plot"><img src="{{ROOT}}validation/img/aalto-hrr-spruce-35.png" width="1690" height="600" loading="lazy" alt="Spruce flaming 35 kW/m2: heat release rate per unit area for the experiment, the official input run and the FireTwins input run, and the difference between the two runs.">
<figcaption>Left: the two FDS curves coincide and differ from the experiment in the same way. Right: difference between the two runs.</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>Measure</th><th>Value</th></tr></thead><tbody>
<tr><td>Peak, experiment</td><td>151.3 kW/m² (at 40 s)</td></tr>
<tr><td>Peak, official input run</td><td>108.0 kW/m² (at 60 s)</td></tr>
<tr><td>Peak, input built in FireTwins</td><td>109.6 kW/m² (at 60 s)</td></tr>
<tr><td>FireTwins run against official run: MAE / RMSE / largest difference</td><td>0.13 / 0.27 / 2.15 kW/m² (0.25 % of the official peak, RMS)</td></tr>
<tr><td>Official run against experiment: MAE / RMSE</td><td>18.2 / 23.6 kW/m²</td></tr>
<tr><td>FireTwins run against experiment: MAE / RMSE</td><td>18.2 / 23.6 kW/m²</td></tr>
</tbody></table></div>
<p>What this shows: the FireTwins-built input reproduces the official run to within 0.3 % RMS. FDS under-predicts the early peak and the second maximum of this experiment, for both inputs. This is a model result, not an input difference.</p>"""
        l2 += (Path(__file__).with_name("aalto_more.html").read_text(encoding="utf-8")).replace("{FDS_VERSION}", FDS_VERSION)
    elif key == "disp":
        l2 = f"""
<h2>Level 2: results comparison (three cases)</h2>
<p>A 75 m stack emits SO<sub>2</sub> with hot air into a 5 m/s wind in a stably stratified atmosphere. The plume height is the height of the peak SO<sub>2</sub> concentration far downwind (1800 m). FDS {FDS_VERSION} ran the input built in FireTwins for 900 s. The reference is the empirical plume-rise correlation of Stull, as used in the NIST validation guide (section 15.3). Each case is a single run on a 12-mesh model of about 1.5 million cells.</p>
<div class="table-wrap"><table><thead><tr><th>Case</th><th>Temperature gradient</th><th>Correlation</th><th>FDS mean, 400 to 900 s</th><th>FDS range</th><th>Difference of the mean</th></tr></thead><tbody>
<tr><td>plume_rise_1</td><td>-4.8 K/km</td><td>290 m</td><td>332 m</td><td>212 to 412 m</td><td>+15 %</td></tr>
<tr><td>plume_rise_2</td><td>-8.8 K/km</td><td>443 m</td><td>419 m</td><td>244 to 652 m</td><td>-5 %</td></tr>
<tr><td>plume_rise_3</td><td>+5.2 K/km</td><td>224 m</td><td>229 m</td><td>196 to 276 m</td><td>+2 %</td></tr>
</tbody></table></div>
<h3>Plume height over time</h3>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_1_height.png" width="1040" height="546" loading="lazy" alt="Case 1: plume height over 900 s, the FDS value fluctuates between about 210 and 410 m around a mean of 332 m, above the correlation value of 290 m."><figcaption>Case 1. The shaded part (400 to 900 s) is the averaging window. Before about 340 s the plume has not yet reached the measuring position.</figcaption></figure>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_2_height.png" width="1040" height="546" loading="lazy" alt="Case 2: plume height over 900 s, the FDS value fluctuates between about 245 and 650 m around a mean of 419 m, close to the correlation value of 443 m."><figcaption>Case 2. The measured height jumps between about 245 and 650 m.</figcaption></figure>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_3_height.png" width="1040" height="546" loading="lazy" alt="Case 3: plume height over 900 s, the FDS value fluctuates between about 196 and 276 m around a mean of 229 m, close to the correlation value of 224 m."><figcaption>Case 3. The FDS mean is within 2 % of the correlation. The height moves in steps because the peak jumps from one grid cell to the next.</figcaption></figure>
<h3>Contours on the centre plane at 900 s</h3>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_1_so2.png" width="1300" height="572" loading="lazy" alt="Case 1: SO2 mass fraction on the centre plane, the plume rises from the 75 m stack and spreads downwind between about 100 and 400 m height."><figcaption>Case 1: SO<sub>2</sub> mass fraction (logarithmic scale). The dashed line is the correlation height.</figcaption></figure>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_2_so2.png" width="1300" height="572" loading="lazy" alt="Case 2: SO2 mass fraction on the centre plane, a deeper and higher plume than case 1."><figcaption>Case 2: SO<sub>2</sub> mass fraction. The weaker stability lets the plume rise higher.</figcaption></figure>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_2_temperature.png" width="1300" height="572" loading="lazy" alt="Case 2: air temperature on the centre plane, with the hot exhaust close to the stack and a stable temperature gradient above."><figcaption>Case 2: air temperature. White areas have no mesh: the model is built from nested blocks.</figcaption></figure>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_3_so2.png" width="1300" height="572" loading="lazy" alt="Case 3: SO2 mass fraction on the centre plane, a lower plume than cases 1 and 2."><figcaption>Case 3: SO<sub>2</sub> mass fraction. The temperature rises with height here, which keeps the plume low.</figcaption></figure>
<figure class="plot"><img src="{{ROOT}}validation/img/plume_rise_3_temperature.png" width="1300" height="572" loading="lazy" alt="Case 3: air temperature on the centre plane."><figcaption>Case 3: air temperature.</figcaption></figure>
<p>What this shows: the peak position moves a lot in time, so one mean value does not describe it well. We report the mean, the range and the scatter as they are. The NIST validation guide states no tolerance for this case and shows its own FDS curves against the correlation. Those curves scatter in a similar way (case 1 above the correlation, case 2 swinging widely, case 3 close to it), so these runs behave as that guide shows. The input built in FireTwins has no real difference from the official input (Level 1 above).</p>"""
    elif key == "atf":
        l2 = f"""
<h2>Level 2: results comparison</h2>
<p>Not yet available for this case. The official input files use a bi-directional probe velocity device. FDS {FDS_VERSION}, the version we use, does not know this quantity and stops before the first time step. The official NIST input stops in the same way, so the cause is the FDS version and not the input built in FireTwins. Level 2 for this case needs a newer FDS release. Until then this page claims Level 1 only.</p>"""
    else:
        l2 = """
<h2>Level 2: results comparison</h2>
<p>Not yet published for this case. Until the run has been completed and reviewed, this page claims Level 1 only.</p>"""
    body = f"""
<section class="wrap section page-head">
  <p class="eyebrow"><a href="{{ROOT}}validation/index.html">Validation</a></p>
  <h1>{c['name']}</h1>
  <p class="lead2">{c['blurb']}</p>
</section>
<section class="wrap section prose">
  {manual_link(c['folder'])}
  <h2>Level 1: input reproduction</h2>
  <p><strong>{k} of {n} input files show no real difference</strong> between the file FireTwins generated and the official reference input. Both files are normalised first: references merged, keywords sorted, numbers written alike, and FDS default values, names and identical ramps hidden. What remains is a real difference.</p>
  <ul>
    <li><a href="{f}/diff_html/index.html">Browse the comparison, file by file</a> (each case folder also holds the generated and the merged reference input)</li>
    <li><a href="{f}/diff_report.md">Comparison report (text)</a></li>
  </ul>
  {l2}
  <h2>Repeat it</h2>
  <p>The generated and reference input files are in the comparison download above. Run both with FDS {FDS_VERSION} and compare the output. The reference data and experiment descriptions are in the NIST FDS Validation Guide.</p>
</section>"""
    add(f"validation/{c['page']}", f"{c['name']} validation", f"{c['name']}: FireTwins input reproduction against the official FDS validation inputs" + (" and results comparison." if c["hasl2"] else "."), body)


for key, c in CASES.items():
    case_page(key, c)

# ---- Software ---------------------------------------------------------------------------------------------------------
sw_ld = f"""<script type="application/ld+json">{{"@context":"https://schema.org","@type":"SoftwareApplication","name":"FireTwins","applicationCategory":"EngineeringApplication","operatingSystem":"Windows","license":"https://www.gnu.org/licenses/gpl-3.0.html","isAccessibleForFree":true,"url":"{DOMAIN}/software.html"}}</script>"""
add("software/index.html", "Software",
    "FireTwins is free, open-source software for building, running and viewing FDS fire models.",
    f"""
<section class="wrap section page-head">
  <h1>FireTwins software</h1>
  <p class="lead2">A desktop program for building, running and viewing FDS models. Free software under the GNU General Public License, with public source code.</p>
  <p class="cta"><a class="btn" href="{INSTALLER}">Download for Windows</a> <a class="btn ghost-dark" href="{REPO}">Source code</a> <span class="badge">Microsoft Store: coming soon</span></p>
</section>
<section class="wrap section">
  <h2>Download</h2>
  <p><a href="{INSTALLER}">FireTwins-Setup-{INSTALLER_VERSION}.exe</a> for Windows, {INSTALLER_SIZE}. The source code is on <a href="{REPO}">GitHub</a>.</p>
  <p>To check the download, compare its SHA-256 checksum:<br><code>{INSTALLER_SHA256}</code></p>
  <p>The file is hosted on GitHub Releases. It installs for the current user only and needs no administrator rights. It is not code-signed, so Windows may show a SmartScreen warning: choose <strong>More info</strong>, then <strong>Run anyway</strong>, after checking the checksum above (on Windows: <code>certutil -hashfile FireTwins-Setup-{INSTALLER_VERSION}.exe SHA256</code>). The checksum is also published in the <a href="{REPO}/blob/main/SHA256SUMS">repository</a>.</p>
  <p>The installer is not code-signed, so Windows may show a warning on first run. FDS and Smokeview are installed separately.</p>
</section>
<section class="wrap section two">
  <div>
    <h2>What it does</h2>
    <ul>
      <li>Builds the FDS input file from a 3D model: meshes, obstructions, vents, surfaces, materials, reactions and devices.</li>
      <li>Imports building models and converts them into FDS geometry.</li>
      <li>Checks the model, runs FDS and Smokeview, and monitors the run.</li>
      <li>Shows results in 3D with slices, smoke and plots, and exports animations.</li>
      <li>Keeps scenarios, libraries and an undo history, and can be scripted from Python.</li>
    </ul>
    <p class="small">FDS and Smokeview are developed by NIST and are installed separately. They are not part of FireTwins.</p>
  </div>
  <div><figure class="plot"><img src="{{ROOT}}software/img/app-model.webp" width="1200" height="655" loading="lazy" alt="The FireTwins window with the project tree on the left and a 3D model of a test enclosure"><figcaption>The FireTwins editor with a validation model open.</figcaption></figure></div>
</section>
<section class="band"><div class="wrap section">
  <h2>Licence</h2>
  <p>FireTwins is free software under the GNU General Public License, version 3 or later. You may use, study, change and share it under the terms in the <a href="{{ROOT}}legal.html">licence information</a>.</p>
</div></section>
""", ld=sw_ld)

# ---- Gallery ----------------------------------------------------------------------------------------------------------
add("simulation/gallery.html", "Gallery",
    "Animated FDS simulations rendered in the FireTwins results viewer.",
    f"""
<section class="wrap section page-head">
  <h1>Gallery</h1>
  <p class="lead2">Short animations of FDS simulations, rendered in the FireTwins results viewer. These are demonstration models, not project results.</p>
</section>
<section class="wrap section gallery">
  {video("hero-couch-fire", "Animated 3D view of a simulated couch fire with smoke and temperature slices", "Couch fire: heat release, smoke and temperature slices.")}
  {video("couch-plume", "Animated temperature plume rising from a burning couch", "Couch fire: temperature slice through the plume.")}
  {video("room-temperature", "Animated temperature slice through a compartment with a door opening", "Compartment with a door opening: temperature slice.")}
</section>
""")

# ---- About ------------------------------------------------------------------------------------------------------------
add("about.html", "About",
    "How FireTwins works: open tools, stated assumptions, and validation that can be repeated.",
    f"""
<section class="wrap section page-head">
  <h1>About FireTwins</h1>
  <p class="lead2">FireTwins is a fire-simulation consultancy and an open-source software project, built around one idea: a simulation result is only useful if someone else can check it.</p>
</section>
<section class="wrap section prose">
  <h2>How we work</h2>
  <ul>
    <li><strong>Open tools.</strong> We use FDS from NIST and our own free, open-source software, so clients are never locked in.</li>
    <li><strong>Stated assumptions.</strong> Every report lists the inputs, the assumptions and the version of FDS used.</li>
    <li><strong>Published validation.</strong> We test our tools against the FDS validation suite and publish the outcome, including the differences.</li>
    <li><strong>Honest limits.</strong> Results are engineering aids. They need review by a qualified engineer.</li>
  </ul>
  <h2 id="expertise">Our expertise</h2>
  <p>FireTwins is backed by a panel of senior computational fluid dynamics (CFD) engineers with more than 30 years of combined hands-on experience. They have developed and owned CFD software across many fields, not only fire.</p>
  <ul>
    <li><strong>Fire and smoke.</strong> Compartment fires, smoke movement, tunnels and ventilation.</li>
    <li><strong>Combustion.</strong> Combustors, burners and reacting flows.</li>
    <li><strong>Groundwater.</strong> Flow and transport simulation in porous media.</li>
    <li><strong>Nuclear and atomic.</strong> Simulation work for the atomic energy sector.</li>
  </ul>
  <p>This breadth lets us judge a fire model the way a CFD specialist does: meshes, numerical settings, boundary conditions and what the results can and cannot support.</p>
  <h2 id="quality">How the software is checked</h2>
  <p>The calculations in FireTwins are done by FDS and Smokeview from NIST. FireTwins is only the graphical interface around them: it builds the input, runs FDS and shows the results. Its quality is therefore shown by <a href="{{ROOT}}validation/index.html">verification and validation</a>: we build published NIST cases through FireTwins and compare the results with the NIST reference data, differences included.</p>
  <h2>Get in touch</h2>
  <p>Write to <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</section>
""")

# ---- Contact ----------------------------------------------------------------------------------------------------------
add("contact.html", "Contact",
    "Contact FireTwins about a fire-simulation study.",
    f"""
<section class="wrap section page-head">
  <h1>Contact</h1>
  <p class="lead2">Tell us about your project. We work with clients worldwide.</p>
  <p class="cta"><a class="btn" href="mailto:{EMAIL}?subject=Project%20enquiry">Email {EMAIL}</a></p>
</section>
<section class="wrap section prose">
  <h2>Helpful to include</h2>
  <ul>
    <li>What the building or space is, and where it is.</li>
    <li>The question you need answered, and any criteria or codes that apply.</li>
    <li>Drawings or models you already have, and your time frame.</li>
  </ul>
  <p class="small">We use your email only to reply to your enquiry. See the <a href="{{ROOT}}legal.html#privacy">privacy notice</a>.</p>
</section>
""")

# ---- Legal ------------------------------------------------------------------------------------------------------------
add("legal.html", "Legal and licence",
    "Software licence, third-party notices, privacy notice and disclaimer for FireTwins.",
    f"""
<section class="wrap section page-head"><h1>Legal and licence</h1></section>
<section class="wrap section prose">
  <h2 id="licence">Software licence</h2>
  <p>FireTwins is free software under the GNU General Public License, version 3 or later, with no warranty. The licence text, the third-party notices and the additional permission for plug-ins are in the <a href="{REPO}">source repository</a> and in the licenses folder installed with the program.</p>
  <h2 id="thirdparty">Third-party software</h2>
  <p>The Fire Dynamics Simulator (FDS) and Smokeview are developed by the National Institute of Standards and Technology (NIST). They are not part of FireTwins, and NIST does not endorse FireTwins or its services. Other components and their licences are listed in the third-party notices in the repository.</p>
  <h2 id="disclaimer">Disclaimer</h2>
  <p>Simulation results are engineering aids. They depend on the model and its assumptions, and must be checked by a qualified engineer before they are used for design or safety decisions. The software and the information on this site are provided without warranty.</p>
  <h2 id="privacy">Privacy</h2>
  <p>This site sets no cookies and uses no analytics. If you email us, we use your address and message only to reply to you. The hosting provider may keep standard server logs. See the full <a href="{{ROOT}}privacy.html">privacy policy</a>.</p>
  <h2 id="names">Names</h2>
  <p>FireTwins is the name of this software and service. Other product names belong to their owners.</p>
</section>
""")

# ---- Privacy ----------------------------------------------------------------------------------------------------------
add("privacy.html", "Privacy policy",
    "What the FireTwins program and this website do and do not collect.",
    f"""
<section class="wrap section page-head"><h1>Privacy policy</h1><p class="lead2">Last updated: 30 November 2026.</p></section>
<section class="wrap section prose">
  <p>FireTwins is free software that runs on your own computer. We keep this policy short because we collect almost nothing.</p>
  <h2>The FireTwins program</h2>
  <ul>
    <li>The program does not collect, send or share any data about you, your models or your results. It has no accounts, no telemetry, no analytics and no advertising.</li>
    <li>Your models, simulation input files and results are stored only on your computer, in the folders you choose.</li>
    <li>The program does not need an internet connection to work. When it starts the Fire Dynamics Simulator (FDS), the simulation also runs on your computer.</li>
    <li>If you add a third-party plug-in or a script that connects to the internet, that plug-in is responsible for what it sends. FireTwins itself sends nothing.</li>
  </ul>
  <h2>This website</h2>
  <ul>
    <li>The site sets no cookies and uses no analytics or tracking tools.</li>
    <li>The hosting provider may keep standard server logs, for example your IP address, the page requested and the time. We use them only to keep the site secure and working.</li>
    <li>If you click the download link, the file is served by GitHub. GitHub has its own privacy policy and may log your request.</li>
  </ul>
  <h2>If you write to us</h2>
  <p>If you email <a href="mailto:{EMAIL}">{EMAIL}</a>, we use your address and your message only to reply to you and to handle your enquiry. We do not sell or share them, and we do not add you to a mailing list. We keep the correspondence for as long as it is needed for the enquiry, and delete it on request.</p>
  <h2>Your rights</h2>
  <p>You can ask us what we hold about you, ask us to correct or delete it, or ask us to stop using it, by writing to the address above. We will reply within a reasonable time.</p>
  <h2>Changes</h2>
  <p>If we change how the program or the site handles data, we will update this page and its date.</p>
  <h2>Contact</h2>
  <p><a href="mailto:{EMAIL}">{EMAIL}</a></p>
</section>
""")

PAGES["404.html"] = frame("404.html", "Page not found", "Page not found.",
    '<section class="wrap section page-head"><h1>Page not found</h1><p class="lead2">The page you asked for does not exist. <a href="{ROOT}index.html">Go to the home page</a>.</p></section>')

# ---- CSS / JS / images / SEO files ----------------------------------------------------------------------------------------
CSS = r""":root{--navy:#0f2742;--navy2:#16365c;--accent:#e8590c;--accent-d:#c24a08;--bg:#fff;--bg2:#f2f5f9;--text:#1b2733;--muted:#566574;--line:#d9e0e8;--max:1100px}
@media (prefers-color-scheme:dark){:root{--bg:#10171f;--bg2:#17212c;--text:#e6ebf0;--muted:#a3b1bf;--line:#2a3846}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;font:1rem/1.6 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--text);background:var(--bg)}
img,video{max-width:100%;height:auto;display:block}
a{color:var(--accent-d)}
@media (prefers-color-scheme:dark){a{color:#ff9a5c}}
.wrap{max-width:var(--max);margin:0 auto;padding:0 16px}
.skip{position:absolute;left:-999px;top:0;background:#fff;color:#000;padding:8px 12px;z-index:100}
.skip:focus{left:8px;top:8px}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.site-header{background:var(--navy);color:#fff;position:sticky;top:0;z-index:50}
.bar{display:flex;align-items:center;justify-content:space-between;min-height:60px}
.brand{display:flex;align-items:center;gap:10px;color:#fff;text-decoration:none;font-weight:700;font-size:1.2rem}
nav ul{list-style:none;margin:0;padding:0;display:flex;gap:4px}
nav a{display:block;padding:10px 12px;color:#dbe6f3;text-decoration:none;border-radius:6px}
nav a:hover,nav a[aria-current]{background:var(--navy2);color:#fff}
.nav-toggle{display:none;background:none;border:0;padding:10px;cursor:pointer}
.nav-toggle span{display:block;width:24px;height:2px;background:#fff;margin:5px 0}
@media (max-width:760px){
  .nav-toggle{display:block}
  nav{position:absolute;left:0;right:0;top:100%;background:var(--navy);display:none;border-top:1px solid var(--navy2)}
  nav.open{display:block}
  nav ul{flex-direction:column;padding:8px 16px}
}
h1{font-size:clamp(1.9rem,5vw,3rem);line-height:1.15;margin:.2em 0 .4em}
h2{font-size:clamp(1.4rem,3.2vw,1.9rem);margin:1.6em 0 .5em;line-height:1.25}
h3{margin:.2em 0 .3em}
.section{padding-top:24px;padding-bottom:24px}
.page-head{padding-top:40px}
.eyebrow{text-transform:uppercase;letter-spacing:.08em;font-size:.8rem;color:var(--accent-d);font-weight:700;margin:0}
.lead{font-size:1.2rem;max-width:40em}
.lead2{font-size:1.1rem;color:var(--muted);max-width:46em}
.small{font-size:.88rem;color:var(--muted)}
.btn{display:inline-block;background:var(--accent);color:#fff!important;text-decoration:none;padding:12px 20px;border-radius:8px;font-weight:600;margin:4px 8px 4px 0}
.btn:hover{background:var(--accent-d)}
.btn.ghost{background:transparent;border:2px solid #fff}
.btn.ghost-dark{background:transparent;border:2px solid var(--accent);color:var(--accent-d)!important}
.badge{display:inline-block;border:1px dashed var(--line);padding:8px 12px;border-radius:8px;color:var(--muted);font-size:.9rem}
.hero{position:relative;background:#14171c;color:#fff;overflow:hidden}
.hero-bg{position:absolute;inset:0;opacity:.55}
.hero-bg .media{margin:0;height:100%}
.hero-bg video{width:100%;height:100%;object-fit:cover}
.hero-bg figcaption{display:none}
.hero-bg .vbtn{display:none}
.hero-text{position:relative;padding-top:72px;padding-bottom:84px}
.hero-text h1{max-width:14em}
/* --- engineering theme --- */
:root{--navy:#0a1c2e;--navy2:#12304a;--accent:#f26b1d;--accent-d:#c24a08;--cyan:#3fb8d6}
.site-header{border-bottom:3px solid var(--accent)}
.hero-single{background:linear-gradient(135deg,#071524,#0f2d4a);min-height:500px;display:flex;align-items:center}
.hero-single::after{display:none}
.hero-single::before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(63,184,214,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(63,184,214,.07) 1px,transparent 1px);background-size:48px 48px;pointer-events:none;z-index:1}
.slide-bg{position:absolute;inset:0}
.slide-bg::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(7,21,36,.95) 0%,rgba(7,21,36,.82) 50%,rgba(7,21,36,.45) 100%)}
.slide-bg video{width:100%;height:100%;object-fit:cover;opacity:.9}
.hero-inner{width:100%;box-sizing:border-box;position:relative;z-index:2;padding-top:64px;padding-bottom:64px}
.hero-inner .eyebrow{color:var(--cyan)}
.hero-inner h1{font-size:clamp(2.4rem,6vw,3.8rem);color:#fff;margin:.15em 0 .3em}
.hero-points{list-style:none;margin:6px 0 0;padding:0}
.hero-points li{position:relative;padding:10px 0 10px 38px;font-size:clamp(1.3rem,3.4vw,2.15rem);font-weight:700;line-height:1.25}
.hero-points li::before{content:"";position:absolute;left:5px;top:1.05em;width:15px;height:15px;border-radius:3px;background:var(--accent);transform:rotate(45deg)}
.hero-points a{color:#fff;text-decoration:none;border-bottom:2px solid transparent;transition:border-color .15s,color .15s}
.hero-points a::after{content:" 92";color:var(--accent);opacity:.0;transition:opacity .15s}
.hero-points a:hover,.hero-points a:focus-visible{color:#ffd2b8;border-bottom-color:var(--accent)}
.hero-points a:hover::after,.hero-points a:focus-visible::after{opacity:1}
@media (min-width:1000px){.hero-points li{white-space:nowrap}}
@media (max-width:820px){.hero-single{min-height:460px}}
.card{border-top:3px solid var(--accent);transition:transform .15s,box-shadow .15s}
.card:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(10,28,46,.15)}
.band{background:linear-gradient(135deg,#0a1c2e,#12304a);color:#e6ebf0}
.band h2,.band .lead2{color:#fff}
.band a:not(.btn){color:#8fd8ec}
.page-head{border-bottom:1px solid var(--line);background-image:linear-gradient(rgba(10,28,46,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(10,28,46,.04) 1px,transparent 1px);background-size:32px 32px}
h2{border-left:4px solid var(--accent);padding-left:12px}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,39,66,.92),rgba(15,39,66,.35));pointer-events:none}
.hero-text{z-index:2}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}
.two-cards{grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.card{border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:10px;padding:16px 18px;background:var(--bg)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center}
@media (max-width:760px){.two{grid-template-columns:1fr}}
.gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px}
.media{margin:0;position:relative}
.media video{width:100%;border-radius:10px;background:#1d1f23}
.media figcaption,.plot figcaption{font-size:.88rem;color:var(--muted);margin-top:6px}
.vbtn{position:absolute;right:10px;top:10px;background:rgba(0,0,0,.6);color:#fff;border:0;border-radius:6px;padding:6px 10px;cursor:pointer;font-size:.8rem}
.plot{margin:0}
.plot img{width:100%;border:1px solid var(--line);border-radius:8px}
.table-wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;min-width:480px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:var(--bg2)}
.steps{padding-left:1.2em}.steps li{margin:.5em 0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:8px 0}
.stats .stat{border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:10px;padding:12px 14px;background:var(--bg2)}
.ladder{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;list-style:none;padding:0;counter-reset:l}
.ladder li{counter-increment:l;border:1px solid var(--line);border-radius:10px;padding:12px 14px;position:relative;background:var(--bg)}
.ladder li::before{content:counter(l);display:inline-block;width:1.6em;height:1.6em;line-height:1.6em;text-align:center;border-radius:50%;background:var(--navy);color:#fff;font-weight:700;margin-right:.5em}
.filters{display:flex;flex-wrap:wrap;gap:12px 18px;align-items:end;margin:8px 0 12px}
.filters label{display:flex;flex-direction:column;font-size:.85rem;color:var(--muted);gap:3px}
.filters input,.filters select{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--text);min-width:12em}
table.register{min-width:760px}
table.register td:first-child{white-space:nowrap}
.chip{display:inline-block;padding:2px 9px;border-radius:999px;font-size:.8rem;font-weight:600;border:1px solid var(--line);white-space:nowrap}
.chip.sp{background:#eceff3;color:#4b5967;border:1px dashed #9aa7b4}
.chip.st0{color:var(--muted);background:var(--bg2)}
.chip.st1{background:#e6eefb;color:#1d4a8a;border-color:#b9cdee}
.chip.st2{background:#fdf0d8;color:#7a4b00;border-color:#ebc980}
.chip.st3{background:#e1f2ee;color:#0b5d4b;border-color:#9fd3c7}
.chip.st4{background:#dff3e3;color:#17612d;border-color:#9ccfa8}
@media (prefers-color-scheme:dark){.chip.st1{background:#17284a;color:#a9c6f5}.chip.st2{background:#3a2a0b;color:#f2cf8a}.chip.st3{background:#0f3a32;color:#8fd6c4}.chip.st4{background:#10381c;color:#98d8a8}}
.res.ok{color:#17612d}.res.warn{color:#7a4b00}
@media (prefers-color-scheme:dark){.res.ok{color:#98d8a8}.res.warn{color:#f2cf8a}}
.muted{color:var(--muted)}
.prose{max-width:46em}
.site-footer{background:var(--navy);color:#cfdbe9;padding:28px 0;margin-top:40px}
.site-footer a{color:#fff}
.foot{display:grid;grid-template-columns:2fr 1fr;gap:20px}
.foot .small{grid-column:1/-1;color:#a9bbd0}
.foot-links{list-style:none;margin:0;padding:0}
@media (max-width:760px){.foot{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

JS = r"""(function(){
  var t=document.querySelector('.nav-toggle'),n=document.getElementById('site-nav');
  if(t&&n){t.addEventListener('click',function(){var o=n.classList.toggle('open');t.setAttribute('aria-expanded',o);});}
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  var c=navigator.connection||{};var save=c.saveData||/(^|-)2g$/.test(c.effectiveType||'');
  document.querySelectorAll('.media').forEach(function(fig){
    var v=fig.querySelector('video'),b=fig.querySelector('.vbtn');if(!v)return;
    function load(){v.querySelectorAll('source[data-src]').forEach(function(s){s.src=s.dataset.src;s.removeAttribute('data-src');});v.load();}
    function setBtn(){if(b){b.textContent=v.paused?'Play':'Pause';b.setAttribute('aria-label',v.paused?'Play animation':'Pause animation');}}
    if(b){b.hidden=false;v.removeAttribute('controls');
      b.addEventListener('click',function(){if(!v.querySelector('source').src){load();}if(v.paused){v.play();}else{v.pause();}});
      v.addEventListener('play',setBtn);v.addEventListener('pause',setBtn);}
    if(reduce||save){setBtn();if(b)b.textContent='Play';return;}
    if(!('IntersectionObserver' in window)){return;}
    var io=new IntersectionObserver(function(es){es.forEach(function(e){
      if(e.isIntersecting){if(!v.querySelector('source').src){load();}var p=v.play();if(p&&p.catch){p.catch(function(){});}}
      else{v.pause();}});},{threshold:0.25});
    io.observe(v);
  });
  var vr=document.getElementById('vreg');
  if(vr){var q=document.getElementById('vq'),tp=document.getElementById('vt'),sg=document.getElementById('vs'),ct=document.getElementById('vc');
    var rows=[].slice.call(vr.tBodies[0].rows);
    function f(){var a=(q.value||'').toLowerCase().trim(),b=tp.value,c=sg.value,n=0;
      rows.forEach(function(r){var ok=(!a||r.dataset.text.indexOf(a)>-1)&&(!b||r.dataset.topic===b)&&(c===''||r.dataset.stage===c);r.hidden=!ok;if(ok)n++;});
      ct.textContent='Showing '+n+' of '+rows.length;}
    q.addEventListener('input',f);tp.addEventListener('change',f);sg.addEventListener('change',f);f();}
  var hv=document.querySelector('video.hero-video');
  if(hv&&!reduce&&!save){hv.querySelectorAll('source[data-src]').forEach(function(x){x.src=x.dataset.src;x.removeAttribute('data-src');});hv.load();var hp=hv.play();if(hp&&hp.catch){hp.catch(function(){});}}
})();
"""

LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="FireTwins"><path d="M24 6c2 9 12 13 12 25 0 8-5 13-12 13S12 39 12 31c0-6 3-9 5-12 1 4 3 5 4 5-1-7 0-13 3-18z" fill="#e8590c"/><path d="M40 20c2 8 11 12 11 23 0 8-5 15-14 15-6 0-10-3-12-8 9 1 15-4 15-13 0-6-3-10-5-14 2 0 4-1 5-3z" fill="#ffb27a"/></svg>"""
FAVICON = LOGO

SITEMAP_PAGES = [r for r in PAGES if r != "404.html"]


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# ---- colour themes: "navy" is the default; try others with  python tools/build_site.py --theme forest  (or THEME=forest) ------
THEMES = {
    "navy": None,
    "forest": dict(n0="#06201d", n1="#0a2e2a", n2="#12423c", n0rgb="6,32,29", acc="#f5a300", accd="#b87800", cy="#5fd3a8", cyrgb="95,211,168", cyl="#9be8cb"),
    "charcoal": dict(n0="#101215", n1="#171a1f", n2="#242a31", n0rgb="16,18,21", acc="#e63b2e", accd="#b32a1f", cy="#ffb347", cyrgb="255,179,71", cyl="#ffd08a"),
    "indigo": dict(n0="#0f0c2b", n1="#17133f", n2="#272060", n0rgb="15,12,43", acc="#ff6b5a", accd="#d0422f", cy="#8ea2ff", cyrgb="142,162,255", cyl="#bcc8ff"),
}


def themed_css(css, name):
    p = THEMES.get(name)
    if not p:
        return css
    css = css.replace("#0f2d4a", p["n2"])
    for k, rep in [("#071524", p["n0"]), ("#0a1c2e", p["n1"]), ("#12304a", p["n2"]), ("#f26b1d", p["acc"]), ("#c24a08", p["accd"]),
                   ("#3fb8d6", p["cy"]), ("#8fd8ec", p["cyl"]), ("rgba(7,21,36", "rgba(" + p["n0rgb"]),
                   ("rgba(63,184,214", "rgba(" + p["cyrgb"]), ("rgba(10,28,46", "rgba(" + p["n0rgb"])]:
        css = css.replace(k, rep)
    return css


THEME = os.environ.get("THEME", "indigo")
if "--theme" in sys.argv:
    THEME = sys.argv[sys.argv.index("--theme") + 1]
if THEME not in THEMES:
    sys.exit("unknown theme %r; choose from %s" % (THEME, ", ".join(THEMES)))



# ---- review build: python tools/build_site.py --new   writes ../site_new (a copy of site/ plus the improvements below); site/ is untouched
NEW = True   # the review additions are now part of the normal build (confirmed by owner 2026-12-02)
if "--new" in sys.argv:
    SITE = HERE.parent / "site_new"   # optional: build into a scratch copy instead of site/

NEW_CSS = """
/* --- review build additions --- */
.hide-s{display:inline}
@media (max-width:480px){.hide-s{display:none}}
.hdr-cta{margin:0 0 0 12px;padding:8px 14px;font-size:.92rem;white-space:nowrap}
.bar nav{margin-left:auto}
@media (max-width:760px){.hdr-cta{margin-left:auto;padding:7px 10px;font-size:.85rem}.nav-toggle{margin-left:8px}.bar nav{margin-left:0}}
.stats{background:var(--bg2);border-bottom:1px solid var(--line)}
.stats .wrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;padding-top:18px;padding-bottom:18px}
.stat{text-align:center;padding:6px 8px}
.stat b{display:block;font-size:1.9rem;line-height:1.1;color:var(--accent-d)}
.stat span{font-size:.92rem;color:var(--muted)}
.steps{list-style:none;counter-reset:st;margin:16px 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.steps li{counter-increment:st;border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:10px;padding:14px 16px;background:var(--bg)}
.steps li::before{content:counter(st);display:inline-flex;width:28px;height:28px;border-radius:50%;background:var(--navy);color:#fff;font-weight:700;align-items:center;justify-content:center;margin-bottom:6px}
.steps strong{display:block}
.steps span{font-size:.92rem;color:var(--muted)}
.band .steps li{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.25);border-top-color:var(--accent);color:#e6ebf0}
.band .steps span,.band .small{color:#b9c7d6}
.who{background:var(--bg2)}
.quick{margin:14px 0 4px;padding-left:1.2em}
@media (prefers-color-scheme:dark){.stat b{color:#ff9a8c}}
"""

HOME_EXTRA_BEFORE_VALIDATION = """
<section class="wrap section">
  <h2>How a project works</h2>
  <ol class="steps">
    <li><strong>Brief</strong><span>You share the drawings, the fire-safety question and the criteria that apply.</span></li>
    <li><strong>Expert modelling</strong><span>Our CFD engineers build the FDS model and record every assumption.</span></li>
    <li><strong>Simulation and checks</strong><span>We run FDS, check the mesh and numerics, and test sensitivity.</span></li>
    <li><strong>Report</strong><span>Results, inputs and assumptions delivered, open to independent review.</span></li>
  </ol>
</section>
<section class="who"><div class="wrap section">
  <h2>Who is behind it</h2>
  <p class="lead2">A panel of senior CFD engineers with more than 30 years of combined experience in fire, combustion, groundwater and nuclear simulation. <a href="{ROOT}about.html#expertise">About our expertise</a></p>
</div></section>
"""

SOFTWARE_EXTRA = """
<section class="wrap section">
  <h2>Getting started</h2>
  <ol class="quick">
    <li>Download and run the installer. It installs for your user account only and needs no administrator rights.</li>
    <li>Install FDS and Smokeview from NIST. In FireTwins, use <strong>Analysis &rarr; Run Simulation &rarr; Locate FDS...</strong> if it does not find them.</li>
    <li>Build or import a model, check it, and choose <strong>Analysis &rarr; Run Simulation</strong>.</li>
    <li>Open the results in the built-in viewer (<strong>FireTwins Results</strong>).</li>
  </ol>
  <p class="small"><strong>System:</strong> 64-bit Windows. A recent graphics driver is recommended for the 3D views. FDS needs enough memory for your mesh.</p>
</section>
"""


def apply_new_build(pages):
    cta = f'<a class="btn hdr-cta" href="mailto:{EMAIL}?subject=Project%20enquiry">Consult<span class="hide-s">ation request</span></a>'
    for rel in list(pages):
        h = pages[rel]
        h = h.replace("</nav>\n  </div>\n</header>", "</nav>\n    " + cta + "\n  </div>\n</header>", 1)
        if rel == "index.html":
            root = ""
            extra2 = HOME_EXTRA_BEFORE_VALIDATION.replace("{ROOT}", root)
            h = h.replace('<section class="band">', extra2 + '\n<section class="band">', 1)
        if rel == "software/index.html":
            h = h.replace('<section class="wrap section two">', SOFTWARE_EXTRA + '\n<section class="wrap section two">', 1)
        pages[rel] = h




def main():
    if NEW:
        apply_new_build(PAGES)
    for rel, text in PAGES.items():
        write(SITE / rel, text)
    write(SITE / "css" / "style.css", themed_css(CSS + (NEW_CSS if NEW else ""), THEME))
    write(SITE / "js" / "main.js", JS)
    write(SITE / "assets" / "img" / "logo.svg", LOGO)
    write(SITE / "assets" / "img" / "favicon.svg", FAVICON)
    urls = "".join(f"  <url><loc>{DOMAIN}/{'' if r == 'index.html' else r}</loc></url>\n" for r in sorted(SITEMAP_PAGES))
    write(SITE / "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    write(SITE / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
    print(f"wrote {len(PAGES)} pages to {SITE}")


if __name__ == "__main__":
    main()
