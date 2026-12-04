#!/usr/bin/env python3
"""Build the PAR-CLIP T>C substitution QC report from pcliptools output.

Reads samples_manifest.tsv (sample<TAB>group) plus, for each sample,
<sample>.substitution_counts.tsv and <sample>.substitution.png (produced by
run_substitution.sh), and writes parclip_substitution_report.html.
"""
import base64
import csv
import json
import os
import sys

# argv[1]: directory holding the pipeline outputs (default: current dir)
HERE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
MANIFEST = os.path.join(HERE, "samples_manifest.tsv")
OUT_HTML = os.path.join(HERE, "parclip_substitution_report.html")

# Below this T>C share, the signal is not clearly dominant over background.
FLAG_THRESHOLD = 25


def load_samples():
    samples = []
    with open(MANIFEST) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            sample, group = line.split("\t")
            samples.append(load_one(sample, group))
    return samples


def load_one(sample, group):
    tsv_path = os.path.join(HERE, f"{sample}.substitution_counts.tsv")
    png_path = os.path.join(HERE, f"{sample}.substitution.png")
    bw_path = os.path.join(HERE, f"{sample}-T2C-bs-1.CPM.bw")

    counts = {}
    with open(tsv_path) as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            counts[row["substitution"]] = int(row["occurances"])
    total = sum(counts.values())
    tc = counts.get("T>C", 0)

    with open(png_path, "rb") as fh:
        img_b64 = base64.b64encode(fh.read()).decode()

    bigwig = None
    if os.path.exists(bw_path):
        bigwig = {
            "name": os.path.basename(bw_path),
            "size_kb": round(os.path.getsize(bw_path) / 1024, 1),
        }

    return {
        "sample": sample,
        "group": group,
        "counts": counts,
        "total": total,
        "tc": tc,
        "tc_pct": round(100 * tc / total, 1) if total else 0.0,
        "img_b64": img_b64,
        "bigwig": bigwig,
    }


TEMPLATE = r"""<title>PAR-CLIP T&gt;C Substitution QC</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap">
<style>
  :root {
    --bg: #f6f7f8;
    --surface: #ffffff;
    --surface-2: #eef1f3;
    --border: #dde1e5;
    --text: #1c2226;
    --text-dim: #5b6570;
    --accent: #2f6f6a;
    --accent-soft: #dcece9;
    --signal: #b23a2f;
    --signal-soft: #f6ded9;
    --signal-track: #e7e2d8;
    --bg-track: #e3e6e9;
    --font-body: "Public Sans", system-ui, sans-serif;
    --font-mono: "JetBrains Mono", ui-monospace, monospace;
  }

  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --bg: #14171a;
      --surface: #1b1f23;
      --surface-2: #22262b;
      --border: #33383e;
      --text: #e7eaec;
      --text-dim: #9aa4ac;
      --accent: #5fb3ab;
      --accent-soft: #1e3230;
      --signal: #e2685a;
      --signal-soft: #3a221f;
      --signal-track: #33302a;
      --bg-track: #2a2e33;
    }
  }

  :root[data-theme="dark"] {
    --bg: #14171a;
    --surface: #1b1f23;
    --surface-2: #22262b;
    --border: #33383e;
    --text: #e7eaec;
    --text-dim: #9aa4ac;
    --accent: #5fb3ab;
    --accent-soft: #1e3230;
    --signal: #e2685a;
    --signal-soft: #3a221f;
    --signal-track: #33302a;
    --bg-track: #2a2e33;
  }

  * { box-sizing: border-box; }

  body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-body);
    line-height: 1.5;
  }

  .page {
    max-width: 980px;
    margin: 0 auto;
    padding: 3rem 1.5rem 5rem;
  }

  header.masthead {
    border-bottom: 1px solid var(--border);
    padding-bottom: 1.75rem;
    margin-bottom: 2.25rem;
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }

  .eyebrow {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--accent);
  }

  h1 {
    font-size: clamp(1.7rem, 3vw, 2.3rem);
    margin: 0;
    font-weight: 700;
    text-wrap: balance;
    letter-spacing: -0.01em;
  }

  .subtitle {
    color: var(--text-dim);
    font-size: 0.98rem;
    max-width: 66ch;
  }

  .meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem 1.4rem;
    font-family: var(--font-mono);
    font-size: 0.78rem;
    color: var(--text-dim);
    margin-top: 0.4rem;
  }

  .meta-row strong { color: var(--text); font-weight: 500; }

  section { margin-bottom: 2.75rem; }

  h2 {
    font-size: 1.05rem;
    font-weight: 600;
    margin: 0 0 0.9rem;
    display: flex;
    align-items: baseline;
    gap: 0.6rem;
  }

  h2 .num {
    font-family: var(--font-mono);
    color: var(--accent);
    font-size: 0.85rem;
  }

  p.lede {
    color: var(--text-dim);
    font-size: 0.92rem;
    max-width: 68ch;
    margin: -0.4rem 0 1.1rem;
  }

  .stat-cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 0.9rem;
  }

  .stat-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.1rem;
  }

  .stat-card .label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-dim);
    margin-bottom: 0.35rem;
  }

  .stat-card .value {
    font-family: var(--font-mono);
    font-size: 1.55rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }

  .stat-card .value.flag { color: var(--signal); }
  .stat-card .sub { font-size: 0.78rem; color: var(--text-dim); margin-top: 0.15rem; }

  .table-wrap {
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--surface);
    margin-bottom: 1.4rem;
  }

  table { border-collapse: collapse; width: 100%; min-width: 640px; }

  th, td {
    padding: 0.65rem 0.9rem;
    text-align: left;
    border-bottom: 1px solid var(--border);
    font-size: 0.86rem;
  }

  thead th {
    font-family: var(--font-mono);
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-dim);
    background: var(--surface-2);
  }

  tbody tr:last-child td { border-bottom: none; }

  td.sample { font-weight: 600; }
  td.num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; text-align: right; }

  .group-badge {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 0.66rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 0.15em 0.5em;
    border-radius: 4px;
    background: var(--surface-2);
    color: var(--text-dim);
  }

  .bar-cell { display: flex; align-items: center; gap: 0.6rem; min-width: 200px; }

  .bar-track {
    position: relative;
    flex: 1;
    height: 9px;
    background: var(--bg-track);
    border-radius: 5px;
    overflow: hidden;
  }

  .bar-fill {
    position: absolute;
    inset: 0 auto 0 0;
    background: var(--accent);
    border-radius: 5px;
  }

  .bar-fill.flagged { background: var(--signal); }
  .bar-fill.background { background: var(--text-dim); opacity: 0.6; }

  .pct-label {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-size: 0.82rem;
    width: 3.6em;
    text-align: right;
  }

  .flag-badge {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 0.66rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 0.15em 0.5em;
    border-radius: 4px;
    background: var(--signal-soft);
    color: var(--signal);
    margin-left: 0.5rem;
  }

  .sample-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
    gap: 1.1rem;
  }

  .sample-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.1rem 1.2rem 1.3rem;
  }

  .sample-card.background { border-style: dashed; }

  .sample-card .card-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 0.7rem;
    gap: 0.6rem;
  }

  .sample-card .card-head h3 {
    font-size: 0.98rem;
    margin: 0;
    font-weight: 600;
  }

  .sample-card .card-head .pct {
    font-family: var(--font-mono);
    font-weight: 700;
    font-size: 1.05rem;
    white-space: nowrap;
  }

  .sample-card img {
    width: 100%;
    height: auto;
    border-radius: 6px;
    display: block;
    background: #fff;
    border: 1px solid var(--border);
  }

  .subsection-label {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-dim);
    margin: 1.4rem 0 0.6rem;
  }

  footer {
    margin-top: 3rem;
    padding-top: 1.25rem;
    border-top: 1px solid var(--border);
    font-family: var(--font-mono);
    font-size: 0.72rem;
    color: var(--text-dim);
  }

  a { color: var(--accent); }
</style>

<div class="page">

  <header class="masthead">
    <span class="eyebrow">CLIPseq &middot; QC Report</span>
    <h1>PAR-CLIP T&gt;C Substitution QC</h1>
    <p class="subtitle">4-thiouridine crosslinking leaves a T&rarr;C signature at RNA&ndash;protein contact sites. This report quantifies that signature across every PAR-CLIP library, using <code>pcliptools-compute-substitution</code> on uniquely-mapped, deduplicated genomic alignments (MAPQ&nbsp;&ge;&nbsp;55, base quality&nbsp;&ge;&nbsp;20). Two deep eCLIP libraries are included as a negative-control background: eCLIP has no 4sU crosslinking step, so any T&gt;C bias there reflects baseline sequencing/mapping noise rather than signal.</p>
    <div class="meta-row" id="meta-row"></div>
  </header>

  <section id="summary-section">
    <h2><span class="num">01</span> Summary</h2>
    <p class="lede">T&gt;C share of all observed mismatches, pooled across every covered position genome-wide.</p>
    <div class="stat-cards" id="stat-cards"></div>
  </section>

  <section id="table-section">
    <h2><span class="num">02</span> Per-library T&gt;C signal</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Library</th>
            <th>Group</th>
            <th style="text-align:right">Total mismatches</th>
            <th style="text-align:right">T&gt;C count</th>
            <th>T&gt;C share</th>
          </tr>
        </thead>
        <tbody id="table-body"></tbody>
      </table>
    </div>
  </section>

  <section id="detail-section">
    <h2><span class="num">03</span> Substitution profiles</h2>
    <p class="lede">Full 12-category mismatch barplot per library, rendered by <code>pcliptools-plot-substitution.R</code> (T&gt;C highlighted in red). Dashed cards are eCLIP background.</p>
    <div id="detail-groups"></div>
  </section>

  <section id="bigwig-section">
    <h2><span class="num">04</span> T&gt;C bigwig tracks</h2>
    <p class="lede">CPM-normalized, single-nucleotide T&gt;C conversion tracks, via <code>pcliptools-compute-bigwig</code> (kentutils <code>bedGraphToBigWig</code>). Load these in IGV/UCSC alongside the genome alignments to inspect crosslink positions directly.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Library</th>
            <th>Group</th>
            <th>File</th>
            <th style="text-align:right">Size</th>
          </tr>
        </thead>
        <tbody id="bigwig-body"></tbody>
      </table>
    </div>
  </section>

  <footer>
    generated by Claude Sonnet 5 &middot; __GENDATE__ &middot; pcliptools v0.7.3 (paulahsan/pcliptools) &middot; genome: S288C_reference_sequence_R64-5-1_20240529
  </footer>

</div>

<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script>
  const samples = JSON.parse(document.getElementById('report-data').textContent);
  const isBg = s => s.group.toLowerCase().includes('eclip');

  const parclip = samples.filter(s => !isBg(s)).sort((a, b) => b.tc_pct - a.tc_pct);
  const background = samples.filter(isBg).sort((a, b) => b.tc_pct - a.tc_pct);
  const ordered = [...parclip, ...background];

  const bgMean = background.length
    ? background.reduce((a, s) => a + s.tc_pct, 0) / background.length
    : null;
  const parMean = parclip.length
    ? parclip.reduce((a, s) => a + s.tc_pct, 0) / parclip.length
    : null;

  // A PAR-CLIP library is flagged if its T>C share doesn't clearly clear the
  // eCLIP background level (or the fixed floor, if no background is given).
  const flagFloor = bgMean !== null ? Math.max(bgMean * 1.5, 25) : 25;
  const flagged = s => !isBg(s) && s.tc_pct < flagFloor;

  document.getElementById('meta-row').innerHTML =
    `<span><strong>${parclip.length}</strong> PAR-CLIP libraries</span>` +
    `<span><strong>${background.length}</strong> eCLIP background</span>` +
    `<span>input: genomeUnique.dedup.bam</span>` +
    `<span>min depth: 1</span>`;

  const worst = parclip[parclip.length - 1];
  const cards = [
    { label: 'Mean T&gt;C, PAR-CLIP', value: parMean !== null ? parMean.toFixed(1) + '%' : '&ndash;', sub: `${parclip.length} libraries` },
    { label: 'Mean T&gt;C, eCLIP background', value: bgMean !== null ? bgMean.toFixed(1) + '%' : '&ndash;', sub: `${background.length} libraries` },
    { label: 'Signal over background', value: (bgMean !== null && parMean !== null) ? (parMean - bgMean).toFixed(1) + ' pts' : '&ndash;', sub: 'mean PAR-CLIP &minus; mean eCLIP' },
    { label: 'Lowest PAR-CLIP', value: worst ? worst.tc_pct + '%' : '&ndash;', sub: worst ? worst.sample : '', flag: worst ? flagged(worst) : false },
  ];
  document.getElementById('stat-cards').innerHTML = cards.map(c => `
    <div class="stat-card">
      <div class="label">${c.label}</div>
      <div class="value${c.flag ? ' flag' : ''}">${c.value}</div>
      <div class="sub">${c.sub}</div>
    </div>
  `).join('');

  document.getElementById('table-body').innerHTML = ordered.map(s => `
    <tr>
      <td class="sample">${s.sample}${flagged(s) ? '<span class="flag-badge">low signal</span>' : ''}</td>
      <td><span class="group-badge">${s.group}</span></td>
      <td class="num">${s.total.toLocaleString()}</td>
      <td class="num">${s.tc.toLocaleString()}</td>
      <td>
        <div class="bar-cell">
          <div class="bar-track"><div class="bar-fill${flagged(s) ? ' flagged' : isBg(s) ? ' background' : ''}" style="width:${s.tc_pct}%"></div></div>
          <span class="pct-label">${s.tc_pct}%</span>
        </div>
      </td>
    </tr>
  `).join('');

  function card(s) {
    return `
    <div class="sample-card${isBg(s) ? ' background' : ''}">
      <div class="card-head">
        <h3>${s.sample}</h3>
        <span class="pct" style="color:${flagged(s) ? 'var(--signal)' : isBg(s) ? 'var(--text-dim)' : 'var(--accent)'}">${s.tc_pct}% T&gt;C</span>
      </div>
      <img src="data:image/png;base64,${s.img_b64}" alt="Substitution barplot for ${s.sample}">
    </div>`;
  }

  document.getElementById('detail-groups').innerHTML =
    `<div class="subsection-label">PAR-CLIP</div>
     <div class="sample-grid">${parclip.map(card).join('')}</div>` +
    (background.length ? `
     <div class="subsection-label">eCLIP background (no 4sU crosslinking)</div>
     <div class="sample-grid">${background.map(card).join('')}</div>` : '');

  document.getElementById('bigwig-body').innerHTML = ordered
    .filter(s => s.bigwig)
    .map(s => `
    <tr>
      <td class="sample">${s.sample}</td>
      <td><span class="group-badge">${s.group}</span></td>
      <td class="num" style="text-align:left">${s.bigwig.name}</td>
      <td class="num">${s.bigwig.size_kb.toLocaleString()} KB</td>
    </tr>
  `).join('');
</script>
"""


def main():
    samples = load_samples()
    data_json = json.dumps(samples)
    html = TEMPLATE.replace("__REPORT_DATA__", data_json).replace("__GENDATE__", "2026-08-21")
    with open(OUT_HTML, "w") as fh:
        fh.write(html)
    print(f"wrote {OUT_HTML} ({len(html)} bytes, {len(samples)} samples)")


if __name__ == "__main__":
    main()
