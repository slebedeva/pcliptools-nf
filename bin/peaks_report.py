#!/usr/bin/env python3
"""Build the PAR-CLIP peak-calling report: parameters used + results table.

Reads *.resulting-metrics.tsv and *.confident-filtered-clusters.bed
(produced by run_cluster.sh / pcliptools-cluster) and writes
peak_calling_report.html.
"""
import glob
import json
import os
import sys

# argv[1]: directory holding the pipeline outputs (default: current dir)
HERE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
OUT_HTML = os.path.join(HERE, "peak_calling_report.html")


def load_samples():
    samples = []
    for f in sorted(glob.glob(os.path.join(HERE, "*.resulting-metrics.tsv"))):
        sample = os.path.basename(f).replace(".resulting-metrics.tsv", "")
        with open(f) as fh:
            candidate_clusters = sum(1 for _ in fh) - 1  # minus header

        bed_path = os.path.join(HERE, f"{sample}.confident-filtered-clusters.bed")
        with open(bed_path) as fh:
            confident_peaks = sum(1 for _ in fh)

        samples.append({
            "sample": sample,
            "candidate_clusters": candidate_clusters,
            "confident_peaks": confident_peaks,
            "pass_pct": round(100 * confident_peaks / candidate_clusters, 1) if candidate_clusters else 0.0,
        })
    return samples


PARAMETERS = [
    {
        "flag": "-d",
        "name": "MIN_READ_DEPTH",
        "value": "3",
        "default": True,
        "why": "A candidate cluster needs at least 3 overlapping reads before it's considered at all. Below that, a pileup is indistinguishable from a single stray read or PCR duplicate that survived deduplication &mdash; there isn't enough evidence to test it statistically in the next step.",
    },
    {
        "flag": "-w",
        "name": "MIN_CLUSTER_WIDTH",
        "value": "11 bp",
        "default": True,
        "why": "Clusters narrower than 11&nbsp;bp are discarded as noise. A real protein&ndash;RNA crosslink footprint spans more than a couple of nucleotides; anything shorter is more likely a single misaligned base or an isolated mismatch than a genuine binding site.",
    },
    {
        "flag": "-W",
        "name": "MAX_CLUSTER_WIDTH",
        "value": "50 bp",
        "default": True,
        "why": "Contiguous covered regions are chopped into non-overlapping windows of at most 50&nbsp;bp before testing. This keeps each tested unit close to the size of one RBP footprint, instead of one diffuse, high-coverage region (e.g. an abundant transcript) being scored as a single giant \"peak\".",
    },
    {
        "flag": "-q",
        "name": "MINMAPQ",
        "value": "55",
        "default": True,
        "why": "Only alignments above MAPQ&nbsp;55 contribute to the pileup, which excludes multi-mapping/ambiguous reads. STAR marks uniquely-mapped reads with MAPQ&nbsp;255 by default, so every read in these <code>genomeUnique.dedup.bam</code> files clears this easily &mdash; it's a safety filter, not something that thins out the data here.",
    },
    {
        "flag": "-Q",
        "name": "MINBASEQ",
        "value": "20",
        "default": True,
        "why": "Bases with Phred quality below 20 (&gt;1% error probability) are excluded from the mpileup before mismatches are tallied, so sequencing errors aren't miscounted as T&gt;C conversions. This threshold is inherited from the iCLIP QC conventions pcliptools cites internally (Genome Biology 2019, 10.1186/s13059-019-1659-6).",
    },
    {
        "flag": "(fixed)",
        "name": "FDR threshold",
        "value": "&le; 0.05",
        "default": True,
        "why": "Hardcoded inside <code>pcliptools-cluster</code>, not exposed as a flag. Each candidate cluster's T&gt;C count is tested against the library's background non-T&gt;C mismatch rate with a Poisson test; only clusters surviving BH-FDR correction at 5% become \"confident\" peaks. This is the line between the \"candidate clusters\" and \"confident peaks\" columns in the table below.",
    },
    {
        "flag": "-t",
        "name": "USE_THREADS",
        "value": "3",
        "default": False,
        "why": "Deliberately lowered from the tool's default of 16. This only affects wall-clock time (parallel sort/samtools threads), not which peaks get called &mdash; kept low, together with a docker <code>--cpus=3 --memory=6g</code> cap, so peak calling never competes for the whole machine when run locally (see <code>run_cluster.sh</code>).",
    },
]

TEMPLATE = r"""<title>PAR-CLIP Peak Calling</title>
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

  .table-wrap {
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--surface);
  }

  table { border-collapse: collapse; width: 100%; min-width: 640px; }

  th, td {
    padding: 0.65rem 0.9rem;
    text-align: left;
    border-bottom: 1px solid var(--border);
    font-size: 0.86rem;
    vertical-align: top;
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

  .param-flag {
    font-family: var(--font-mono);
    font-weight: 700;
    color: var(--accent);
    white-space: nowrap;
  }

  .param-name {
    font-family: var(--font-mono);
    font-size: 0.78rem;
    color: var(--text-dim);
    white-space: nowrap;
  }

  .param-value {
    font-family: var(--font-mono);
    font-weight: 600;
    white-space: nowrap;
  }

  .default-badge {
    display: inline-block;
    font-family: var(--font-mono);
    font-size: 0.62rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 0.1em 0.4em;
    border-radius: 4px;
    background: var(--accent-soft);
    color: var(--accent);
    margin-left: 0.4rem;
    white-space: nowrap;
  }

  .param-why { color: var(--text-dim); max-width: 44ch; }
  .param-why code {
    font-family: var(--font-mono);
    font-size: 0.82em;
    background: var(--surface-2);
    padding: 0.05em 0.35em;
    border-radius: 4px;
  }

  td.sample { font-weight: 600; }
  td.num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; text-align: right; }

  .bar-cell { display: flex; align-items: center; gap: 0.6rem; min-width: 180px; }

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

  .pct-label {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-size: 0.82rem;
    width: 3.6em;
    text-align: right;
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
    <span class="eyebrow">CLIPseq &middot; Peak Calling</span>
    <h1>PAR-CLIP Peak Calling</h1>
    <p class="subtitle"><code>pcliptools-cluster</code> calls peaks directly from the T&gt;C crosslink signature: it groups contiguous read pileups into candidate clusters, then tests each cluster's T&gt;C count against the library's own background non-T&gt;C mismatch rate (Poisson test, BH-FDR &le;&nbsp;0.05) to decide which are real binding sites.</p>
    <div class="meta-row" id="meta-row"></div>
  </header>

  <section id="params-section">
    <h2><span class="num">01</span> Parameters used</h2>
    <p class="lede">Every threshold below is the tool's built-in default except thread count. No sample- or organism-specific tuning was applied &mdash; these values come from the CLIP-seq QC conventions <code>pcliptools</code> cites internally, and there was no yeast-specific reason to deviate from them.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Flag</th>
            <th>Parameter</th>
            <th>Value</th>
            <th>Why</th>
          </tr>
        </thead>
        <tbody id="params-body"></tbody>
      </table>
    </div>
  </section>

  <section id="results-section">
    <h2><span class="num">02</span> Results</h2>
    <p class="lede">Candidate clusters are every contiguous, depth/width-filtered region tested; confident peaks are the subset surviving the FDR&nbsp;&le;&nbsp;0.05 cutoff. Both scale with library depth &mdash; consistent with the substitution QC, where <code>PARCLIP_Pierce_WT_9</code> also had the weakest T&gt;C signal.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Library</th>
            <th style="text-align:right">Candidate clusters</th>
            <th style="text-align:right">Confident peaks (FDR&nbsp;&le;&nbsp;0.05)</th>
            <th>Pass rate</th>
          </tr>
        </thead>
        <tbody id="results-body"></tbody>
      </table>
    </div>
  </section>

  <footer>
    generated by Claude Sonnet 5 &middot; __GENDATE__ &middot; pcliptools v0.7.3 (paulahsan/pcliptools) &middot; genome: S288C_reference_sequence_R64-5-1_20240529 &middot; annotation: saccharomyces_cerevisiae_R64-5-1_20240529.gtf
  </footer>

</div>

<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script id="params-data" type="application/json">__PARAMS_DATA__</script>
<script>
  const samples = JSON.parse(document.getElementById('report-data').textContent)
    .sort((a, b) => b.confident_peaks - a.confident_peaks);
  const params = JSON.parse(document.getElementById('params-data').textContent);

  document.getElementById('meta-row').innerHTML =
    `<span><strong>${samples.length}</strong> PAR-CLIP libraries</span>` +
    `<span>input: genomeUnique.dedup.bam</span>` +
    `<span>caller: pcliptools-cluster</span>`;

  document.getElementById('params-body').innerHTML = params.map(p => `
    <tr>
      <td class="param-flag">${p.flag}</td>
      <td class="param-name">${p.name}</td>
      <td class="param-value">${p.value}${p.default ? '<span class="default-badge">default</span>' : '<span class="default-badge" style="background:var(--signal-soft);color:var(--signal)">overridden</span>'}</td>
      <td class="param-why">${p.why}</td>
    </tr>
  `).join('');

  document.getElementById('results-body').innerHTML = samples.map(s => `
    <tr>
      <td class="sample">${s.sample}</td>
      <td class="num">${s.candidate_clusters.toLocaleString()}</td>
      <td class="num">${s.confident_peaks.toLocaleString()}</td>
      <td>
        <div class="bar-cell">
          <div class="bar-track"><div class="bar-fill" style="width:${s.pass_pct}%"></div></div>
          <span class="pct-label">${s.pass_pct}%</span>
        </div>
      </td>
    </tr>
  `).join('');
</script>
"""


def main():
    samples = load_samples()
    html = (
        TEMPLATE
        .replace("__REPORT_DATA__", json.dumps(samples))
        .replace("__PARAMS_DATA__", json.dumps(PARAMETERS))
        .replace("__GENDATE__", "2026-08-21")
    )
    with open(OUT_HTML, "w") as fh:
        fh.write(html)
    print(f"wrote {OUT_HTML} ({len(html)} bytes, {len(samples)} samples)")


if __name__ == "__main__":
    main()
