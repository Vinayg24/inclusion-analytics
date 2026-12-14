"""
Report Chart Rendering Service — generates accessible matplotlib figures using
the platform's Okabe-Ito color-blind-safe palette, dark outlines, hatch patterns,
direct value labels, and detailed screen-reader alt text.
"""
from __future__ import annotations

import io
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.services.report_data_service import ReportChartAsset, ReportDataBundle

# Platform design system palette (tokens.ts)
COLOR_TEXT = "#1B2A3A"
COLOR_MUTED = "#4A5A6A"
COLOR_SURFACE = "#FFFBF2"
COLOR_GRID = "#E3D3B5"
OKABE_ITO_COLORS = [
    "#07518A",  # Deep Blue
    "#E69F00",  # Orange
    "#009E73",  # Bluish Green
    "#CC79A7",  # Reddish Purple
    "#56B4E9",  # Sky Blue
    "#D55E00",  # Vermilion
]
HATCH_PATTERNS = ["", "///", "...", "xxx", "\\\\\\", "+++"]


def _render_composition_chart(bundle: ReportDataBundle) -> ReportChartAsset | None:
    """
    Renders horizontal bar chart of non-suppressed workforce composition (%)
    using color-blind-safe fills, hatch patterns, dark outlines, and direct labels.
    """
    rows = bundle.composition_rows
    if not rows:
        return None

    # Sort descending by share within dimension, up to 10 non-suppressed cohorts
    display_rows = sorted(rows, key=lambda r: (r["dimension"], -r["share_pct"]))[:10]
    labels = [f"{r['group']} ({r['dimension']})" for r in display_rows]
    values = [float(r["share_pct"]) for r in display_rows]

    fig, ax = plt.subplots(figsize=(7.2, max(2.8, 0.45 * len(labels) + 1.0)), dpi=180)
    fig.patch.set_facecolor(COLOR_SURFACE)
    ax.set_facecolor("#FFFFFF")

    y_pos = list(range(len(labels)))
    bars = []
    for idx, (lbl, val) in enumerate(zip(labels, values)):
        color = OKABE_ITO_COLORS[idx % len(OKABE_ITO_COLORS)]
        hatch = HATCH_PATTERNS[idx % len(HATCH_PATTERNS)]
        bar = ax.barh(
            idx,
            val,
            height=0.62,
            color=color,
            edgecolor=COLOR_TEXT,
            linewidth=1.1,
            hatch=hatch,
        )
        bars.append(bar)
        # Direct value label with sufficient contrast
        ax.text(
            val + 1.2,
            idx,
            f"{val:.1f}%",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color=COLOR_TEXT,
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.5, color=COLOR_TEXT, fontweight="medium")
    ax.invert_yaxis()
    max_val = max(values) if values else 50.0
    ax.set_xlim(0, min(105.0, max_val + 16.0))
    ax.set_xlabel("Share of Analysed Workforce (%)", fontsize=9, fontweight="bold", color=COLOR_TEXT)
    ax.set_title(
        "Workforce Demographic Share (Aggregated, Non-Suppressed Cohorts)",
        fontsize=10.5,
        fontweight="bold",
        color=COLOR_TEXT,
        pad=10,
    )
    ax.grid(axis="x", linestyle="--", color=COLOR_GRID, alpha=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(COLOR_TEXT)
    ax.spines["bottom"].set_color(COLOR_TEXT)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    summary_parts = [f"{r['group']} ({r['dimension']}): {r['share_pct']}%" for r in display_rows]
    alt_text = (
        "Horizontal bar chart with patterned bars showing aggregate workforce representation percentages "
        "for groups meeting the k >= 5 privacy threshold: " + "; ".join(summary_parts) + "."
    )

    return ReportChartAsset(
        id="workforce_composition",
        title="Workforce Demographic Share (Non-Suppressed Cohorts)",
        png_bytes=buf.getvalue(),
        alt_text=alt_text,
        caption=f"Figure 1: Aggregate demographic shares for cohorts with at least {bundle.privacy_threshold} individuals.",
    )


def _render_decomposition_chart(bundle: ReportDataBundle) -> ReportChartAsset | None:
    """Renders Oaxaca-Blinder pay gap decomposition components when available."""
    decomp = bundle.decomposition
    if not decomp:
        return None

    labels = ["Total Observed Gap", "Explained (Endowments)", "Unexplained Remainder"]
    values = [
        float(decomp["total_gap_percent"]),
        float(decomp["explained_pct"]),
        float(decomp["unexplained_pct"]),
    ]

    fig, ax = plt.subplots(figsize=(7.0, 2.9), dpi=180)
    fig.patch.set_facecolor(COLOR_SURFACE)
    ax.set_facecolor("#FFFFFF")

    colors = [OKABE_ITO_COLORS[0], OKABE_ITO_COLORS[2], OKABE_ITO_COLORS[1]]
    hatches = ["", "///", "..."]

    for idx, (lbl, val, c, h) in enumerate(zip(labels, values, colors, hatches)):
        ax.barh(idx, val, height=0.55, color=c, edgecolor=COLOR_TEXT, linewidth=1.1, hatch=h)
        offset = 0.6 if val >= 0 else -0.6
        ha = "left" if val >= 0 else "right"
        ax.text(
            val + offset,
            idx,
            f"{val:+.1f}%",
            va="center",
            ha=ha,
            fontsize=8.5,
            fontweight="bold",
            color=COLOR_TEXT,
        )

    ax.axvline(0.0, color=COLOR_TEXT, linewidth=1.0, linestyle="-")
    ax.set_yticks(list(range(len(labels))))
    ax.set_yticklabels(labels, fontsize=8.5, color=COLOR_TEXT, fontweight="medium")
    ax.invert_yaxis()
    min_v = min(min(values), 0.0)
    max_v = max(max(values), 5.0)
    ax.set_xlim(min_v - 4.0, max_v + 6.0)
    ax.set_xlabel("Contribution to Log Compensation Gap (%)", fontsize=9, fontweight="bold", color=COLOR_TEXT)
    ax.set_title(
        f"Pay-Gap Decomposition: {decomp['dimension']}",
        fontsize=10.5,
        fontweight="bold",
        color=COLOR_TEXT,
        pad=10,
    )
    ax.grid(axis="x", linestyle="--", color=COLOR_GRID, alpha=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    alt_text = (
        f"Horizontal bar chart displaying Oaxaca-Blinder pay gap decomposition for {decomp['dimension']}: "
        f"Total gap {values[0]:+.1f}%, explained by measurable role/experience factors {values[1]:+.1f}%, "
        f"unexplained remainder {values[2]:+.1f}%."
    )

    return ReportChartAsset(
        id="pay_gap_decomposition",
        title="Oaxaca-Blinder Pay-Gap Decomposition",
        png_bytes=buf.getvalue(),
        alt_text=alt_text,
        caption="Figure 2: Twofold Oaxaca-Blinder decomposition using reference cohort coefficients.",
    )


def _render_benchmark_chart(bundle: ReportDataBundle) -> ReportChartAsset | None:
    """Renders UK GPG benchmark percentile ladder against tenant pay gap when available."""
    bench = bundle.benchmark
    if not bench or not bench.get("percentiles"):
        return None

    pts = bench["percentiles"]
    pct_labels = ["p10 (Low)", "p25", "p50 (Median)", "p75", "p90 (High)"]
    pct_vals = [float(pts["p10"]), float(pts["p25"]), float(pts["p50"]), float(pts["p75"]), float(pts["p90"])]

    fig, ax = plt.subplots(figsize=(7.0, 2.9), dpi=180)
    fig.patch.set_facecolor(COLOR_SURFACE)
    ax.set_facecolor("#FFFFFF")

    bars = ax.bar(
        pct_labels,
        pct_vals,
        width=0.52,
        color=OKABE_ITO_COLORS[4],
        edgecolor=COLOR_TEXT,
        linewidth=1.1,
        hatch="///",
        label="UK Reference Distribution",
    )
    for bar, val in zip(bars, pct_vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            val + 0.6,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color=COLOR_TEXT,
        )

    tenant_gap = bench.get("tenant_pay_gap")
    if tenant_gap is not None:
        ax.axhline(
            float(tenant_gap),
            color=OKABE_ITO_COLORS[5],
            linewidth=2.2,
            linestyle="--",
            label=f"{bundle.institution_name} ({tenant_gap:.1f}%)",
        )

    ax.set_ylabel("Hourly / Salary Gap (%)", fontsize=9, fontweight="bold", color=COLOR_TEXT)
    ax.set_title(
        f"UK Statutory Gender Pay Gap Distribution (N={bench['benchmark_n_employers']:,} employers)",
        fontsize=10.5,
        fontweight="bold",
        color=COLOR_TEXT,
        pad=10,
    )
    ax.grid(axis="y", linestyle="--", color=COLOR_GRID, alpha=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor="#FFFFFF", edgecolor=COLOR_GRID)

    max_y = max(pct_vals + ([float(tenant_gap)] if tenant_gap is not None else [0.0]))
    ax.set_ylim(min(0.0, min(pct_vals) - 2.0), max_y + 5.5)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    tenant_txt = (
        f"Institution pay gap of {tenant_gap:.1f}% falls in band {bench['percentile_band']}."
        if tenant_gap is not None
        else "Institution pay gap comparison suppressed/unavailable."
    )
    alt_text = (
        f"Column chart comparing UK statutory Gender Pay Gap percentiles across {bench['benchmark_n_employers']} "
        f"employers (p10={pts['p10']}%, p25={pts['p25']}%, p50={pts['p50']}%, p75={pts['p75']}%, p90={pts['p90']}%). "
        + tenant_txt
    )

    return ReportChartAsset(
        id="uk_gpg_benchmark",
        title="UK Gender Pay Gap Reference Distribution",
        png_bytes=buf.getvalue(),
        alt_text=alt_text,
        caption="Figure 3: UK Equality Act statutory gender pay gap reference percentiles (macro context only).",
    )


def generate_report_charts(bundle: ReportDataBundle) -> List[ReportChartAsset]:
    """Generate all applicable charts for the report sections."""
    assets: List[ReportChartAsset] = []
    if "charts" in bundle.sections_included:
        comp_chart = _render_composition_chart(bundle)
        if comp_chart:
            assets.append(comp_chart)
        decomp_chart = _render_decomposition_chart(bundle)
        if decomp_chart:
            assets.append(decomp_chart)
        bench_chart = _render_benchmark_chart(bundle)
        if bench_chart:
            assets.append(bench_chart)
    bundle.charts = assets
    return assets
