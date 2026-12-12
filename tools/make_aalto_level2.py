"""Builds tools/aalto_more.html (Level 2 section for the 12 further Aalto cone cases) from validation/aalto/compare/*_metrics.txt
and copies the comparison plots into site/validation/img.   Run: python tools/make_aalto_level2.py"""
import re, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CMP = ROOT / "validation/aalto/compare"
IMG = ROOT / "webpage/site/validation/img"
GROUPS = [
 ("Flaming combustion", "kW/m²", "heat release rate per unit area (HRRPUA)",
  ["spruce_flaming_50", "pine_flaming_25", "pine_flaming_35", "pine_flaming_50"]),
 ("Smouldering (no flame)", "g/m²/s", "mass loss rate per unit area (MLRPUA)",
  ["spruce_smolder_25", "spruce_smolder_35", "pine_smolder_20", "pine_smolder_30"]),
 ("Nitrogen atmosphere (pyrolysis only)", "g/m²/s", "mass loss rate per unit area (MLRPUA)",
  ["spruce_N2_35", "spruce_N2_50", "pine_N2_35", "pine_N2_50"]),
]
def label(c):
    m = re.match(r"(spruce|pine)_(flaming|smolder|N2)_(\d+)$", c)
    return f"{m[1].capitalize()}, {dict(flaming='flaming', smolder='smouldering', N2='nitrogen')[m[2]]}, {m[3]} kW/m²"
def parse(c):
    t = (CMP / f"{c}_metrics.txt").read_text(encoding="utf-8").splitlines()
    pk = re.search(r"experiment ([\d.]+) at (\d+) s \| NIST input ([\d.]+) at (\d+) s \| FireTwins input ([\d.]+) at (\d+) s", t[1])
    rm = lambda key: [float(x) for x in re.search(key + r".*?MAE\s+([\d.]+)\s+RMSE\s+([\d.]+)", " ".join(t)).groups()]
    def line(prefix):
        l = [x for x in t if x.startswith(prefix)][0]
        a = re.search(r"RMSE\s+([\d.]+)", l); n = re.search(r"NRMSE\s+([\d.]+)", l)
        return float(a[1]), float(n[1])
    d = {"exp": float(pk[1]), "nist": float(pk[3]), "ft": float(pk[5])}
    if c.split("_")[1] == "flaming":
        d["r_ft_nist"] = line("HRRPUA FireTwins vs NIST")[0]; d["r_nist_exp"] = line("HRRPUA NIST run vs")[0]; d["r_ft_exp"] = line("HRRPUA FireTwins run vs")[0]
    else:
        d["r_ft_nist"] = line("FireTwins vs NIST")[0]; d["r_nist_exp"] = line("NIST run vs")[0]; d["r_ft_exp"] = line("FireTwins run vs")[0]
    return d
out = ['<h3>The other twelve cone-calorimeter cases</h3>',
       f'<p>The same method for all remaining cone-calorimeter cases: the input built in FireTwins and the official input, both run with FDS {{FDS_VERSION}}, compared with the experiment. Spruce flaming 25 and 35 kW/m² are shown above. In every case the two FDS runs agree closely. Where FDS differs from the experiment, it differs in the same way for both inputs, so these differences are model results, not input differences. The two room-corner cases have not been run.</p>']
for title, unit, qty, cases in GROUPS:
    out.append(f"<h4>{title}</h4>")
    out.append(f'<div class="table-wrap"><table><thead><tr><th>Case</th><th>Peak, experiment ({unit})</th><th>Peak, official input ({unit})</th><th>Peak, FireTwins input ({unit})</th><th>FireTwins input vs experiment (peak)</th><th>RMS difference, FireTwins vs official run ({unit})</th><th>RMS difference, FireTwins run vs experiment ({unit})</th></tr></thead><tbody>')
    for c in cases:
        d = parse(c); sc = 1 if "flaming" in c else 1  # smolder/N2 metrics file already in g/m2/s
        dp = 100 * (d["ft"] - d["exp"]) / d["exp"]
        out.append(f'<tr><td>{label(c)}</td><td>{d["exp"]:.1f}</td><td>{d["nist"]:.1f}</td><td>{d["ft"]:.1f}</td><td>{dp:+.0f} %</td><td>{d["r_ft_nist"]:.2f}</td><td>{d["r_ft_exp"]:.1f}</td></tr>')
        shutil.copy(CMP / f"{c}_comparison.png", IMG / f"aalto-{c}.png")
    out.append("</tbody></table></div>")
    out.append(f"<p>Quantity compared: {qty}.</p>")
    for c in cases:
        out.append(f'<figure class="plot"><img src="{{ROOT}}validation/img/aalto-{c}.png" width="1690" height="600" loading="lazy" alt="{label(c)}: {qty} for the experiment, the official input run and the FireTwins input run, and the difference between the two runs."><figcaption>{label(c)}. Left: experiment and the two FDS runs (the two FDS curves coincide). Right: difference between the two runs.</figcaption></figure>')
out.append("<p>What this shows: for all twelve cases, an input built in FireTwins gives the same FDS result as the official input. FDS itself over- or under-predicts several of these experiments (peak differences from about 1 % to 45 %), for both inputs. In the flaming cases it also misses the late rate of burning after the flame goes out. We report these differences as they are.</p>")
(ROOT / "webpage/tools/aalto_more.html").write_text("\n".join(out), encoding="utf-8")
print("ok")
