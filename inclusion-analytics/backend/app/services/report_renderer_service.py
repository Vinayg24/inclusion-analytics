"""
Accessible Report Renderer Service — produces PDF (PyMuPDF Story) and DOCX (python-docx)
documents from a sanitized ReportDataBundle.

Accessibility Invariants:
- Document Title, Author, Subject, and Language metadata (en-US) on both PDF and DOCX.
- Proper Heading hierarchy (H1/H2/H3) + PDF Bookmarks (TOC outline).
- Repeat table header markup (thead/th in PDF; w:tblHeader in DOCX).
- High-contrast design-system typography (#1B2A3A on #FFFBF2/#FFFFFF; #FFF0D5 on #07518A).
- Descriptive Alt Text embedded in both HTML/PDF image markup & DOCX wp:docPr[@descr].
"""
from __future__ import annotations

import base64
import html
import io
from typing import List, Tuple

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
import pymupdf

from app.services.report_data_service import ReportDataBundle


def _esc(val: object) -> str:
    return html.escape("" if val is None else str(val), quote=True)


# ─────────────────────────────────────────────────────────────────────────────
# 1. PDF Renderer (PyMuPDF Story + Outline/TOC + Language/Title Metadata)
# ─────────────────────────────────────────────────────────────────────────────

def render_pdf_report(bundle: ReportDataBundle) -> bytes:
    """Render ReportDataBundle into an accessible, paginated PDF byte stream."""
    sections = set(bundle.sections_included)
    section_headings: List[str] = []

    parts: List[str] = [
        f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="utf-8" />
          <title>{_esc(bundle.report_title)}</title>
          <style>
            body {{
              font-family: Helvetica, Arial, sans-serif;
              font-size: 10pt;
              line-height: 1.45;
              color: #1B2A3A;
              background-color: #FFFFFF;
            }}
            .cover-box {{
              background-color: #07518A;
              color: #FFF0D5;
              padding: 16pt 18pt;
              border-radius: 6pt;
              margin-bottom: 14pt;
            }}
            .cover-box h1 {{
              color: #FFF0D5;
              font-size: 18pt;
              margin: 0 0 6pt 0;
            }}
            .cover-meta {{
              color: #FFF0D5;
              font-size: 9.5pt;
              margin: 2pt 0;
            }}
            .badge {{
              background-color: #F5E500;
              color: #07518A;
              font-weight: bold;
              padding: 2pt 6pt;
              font-size: 8.5pt;
            }}
            h2 {{
              color: #07518A;
              font-size: 13pt;
              border-bottom: 1.5pt solid #E3D3B5;
              padding-bottom: 3pt;
              margin-top: 14pt;
              margin-bottom: 6pt;
            }}
            h3 {{
              color: #1B2A3A;
              font-size: 10.5pt;
              margin-top: 10pt;
              margin-bottom: 4pt;
            }}
            p {{
              margin: 0 0 6pt 0;
            }}
            table {{
              width: 100%;
              border-collapse: collapse;
              margin: 8pt 0 10pt 0;
              font-size: 9pt;
            }}
            th {{
              background-color: #07518A;
              color: #FFF0D5;
              text-align: left;
              padding: 5pt 6pt;
              border: 0.75pt solid #1B2A3A;
            }}
            td {{
              padding: 5pt 6pt;
              border: 0.5pt solid #E3D3B5;
              background-color: #FFFBF2;
              color: #1B2A3A;
              vertical-align: top;
            }}
            .callout {{
              background-color: #FFFBF2;
              border-left: 3pt solid #07518A;
              padding: 8pt 10pt;
              margin: 8pt 0;
            }}
            .warning-box {{
              background-color: #FCEBD3;
              border-left: 3pt solid #A14607;
              padding: 8pt 10pt;
              margin: 8pt 0;
              color: #1B2A3A;
            }}
            .chart-block {{
              margin: 10pt 0 12pt 0;
              padding: 8pt;
              border: 0.75pt solid #E3D3B5;
              background-color: #FFFBF2;
            }}
            .caption {{
              font-size: 8.5pt;
              color: #1B2A3A;
              margin-top: 4pt;
            }}
            ul {{
              margin: 4pt 0 8pt 16pt;
              padding: 0;
            }}
            li {{
              margin-bottom: 3pt;
            }}
          </style>
        </head>
        <body>
          <div class="cover-box">
            <h1>{_esc(bundle.report_title)}</h1>
            <p class="cover-meta"><strong>Institution:</strong> {_esc(bundle.institution_name)} | <strong>Reporting Period:</strong> {_esc(bundle.period_label)}</p>
            <p class="cover-meta"><strong>Dataset Snapshot Date:</strong> {_esc(bundle.as_of_date)} | <strong>Generated:</strong> {_esc(bundle.generated_at_display)}</p>
            <p class="cover-meta"><strong>Total Analysed Headcount:</strong> {bundle.total_headcount:,} | <strong>Data Provenance:</strong> {_esc(bundle.data_provenance)}</p>
            <p class="cover-meta"><span class="badge">AGGREGATE DATA ONLY — DECISION SUPPORT TOOL</span></p>
          </div>
        """
    ]

    if bundle.provenance_details:
        parts.append(
            f"""
            <div class="callout">
              <strong>Data Source Attribution:</strong> {_esc(bundle.provenance_details.get('source_name'))}
              (v{_esc(bundle.provenance_details.get('source_version'))}) —
              Licence: {_esc(bundle.provenance_details.get('licence'))}.
              {_esc(bundle.provenance_details.get('attribution_text'))}
            </div>
            """
        )

    # 1. Executive Summary
    if "executive_summary" in sections:
        heading = "1. Executive Summary"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        for para in bundle.executive_summary_paragraphs:
            parts.append(f"<p>{_esc(para)}</p>")

    # 2. Core Equity KPIs
    if "kpis" in sections:
        heading = "2. Core Inclusion & Equity KPIs"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        parts.append(
            "<p>Each key metric is reported alongside its 95% bootstrap confidence interval and statistical distinction assessment.</p>"
        )
        parts.append(
            """
            <table>
              <thead>
                <tr>
                  <th scope="col">Indicator</th>
                  <th scope="col">Value</th>
                  <th scope="col">Status</th>
                  <th scope="col">Uncertainty &amp; Statistical Distinction</th>
                </tr>
              </thead>
              <tbody>
            """
        )
        for kpi in bundle.kpis:
            parts.append(
                f"""
                <tr>
                  <td><strong>{_esc(kpi.title)}</strong></td>
                  <td><strong>{_esc(kpi.value)}</strong></td>
                  <td>{_esc(kpi.status_label)}</td>
                  <td>{_esc(kpi.distinction_statement)}<br/><em>{_esc(kpi.ci_statement)}</em><br/>{_esc(kpi.adjusted_note)}</td>
                </tr>
                """
            )
        parts.append("</tbody></table>")

    # 3. Accessible Visual Charts
    if "charts" in sections and bundle.charts:
        heading = "3. Equity & Workforce Charts"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        for ch in bundle.charts:
            b64 = base64.b64encode(ch.png_bytes).decode("ascii")
            parts.append(
                f"""
                <div class="chart-block">
                  <h3>{_esc(ch.title)}</h3>
                  <img src="data:image/png;base64,{b64}" width="490" alt="{_esc(ch.alt_text)}" />
                  <p class="caption"><strong>{_esc(ch.caption)}</strong></p>
                  <p class="caption"><strong>Accessible Description:</strong> {_esc(ch.alt_text)}</p>
                </div>
                """
            )

    # 4. Pay-Gap Decomposition
    if "decomposition" in sections:
        heading = "4. Pay-Gap Decomposition (Oaxaca-Blinder)"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        if bundle.decomposition:
            d = bundle.decomposition
            parts.append(f"<p><strong>Comparison:</strong> {_esc(d['dimension'])} | <strong>Covariates:</strong> {_esc(', '.join(d['covariates_used']))}</p>")
            parts.append(f"<p>{_esc(d['summary_sentence'])}</p>")
            parts.append(
                f"""
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Component</th>
                      <th scope="col">Estimate (% of Log Gap)</th>
                      <th scope="col">95% Bootstrap CI</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Total Observed Pay Gap</td>
                      <td>{d['total_gap_percent']:.1f}%</td>
                      <td>[{d['ci_low']}%, {d['ci_high']}%]</td>
                    </tr>
                    <tr>
                      <td>Explained by Observable Factors</td>
                      <td>{d['explained_pct']:.1f}%</td>
                      <td>[{d['explained_ci'][0]}%, {d['explained_ci'][1]}%]</td>
                    </tr>
                    <tr>
                      <td>Unexplained Remainder</td>
                      <td>{d['unexplained_pct']:.1f}%</td>
                      <td>[{d['unexplained_ci'][0]}%, {d['unexplained_ci'][1]}%]</td>
                    </tr>
                  </tbody>
                </table>
                <div class="warning-box"><strong>Important Boundary:</strong> {_esc(d['limitation_disclaimer'])}</div>
                """
            )
        else:
            parts.append(
                "<p>Pay-gap decomposition is unavailable for this dataset snapshot (insufficient sample size n &lt; 30 per cohort or missing salary/covariate fields).</p>"
            )

    # 5. UK Benchmark Comparison
    if "benchmarks" in sections:
        heading = "5. External Reference Benchmark (UK Gender Pay Gap)"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        if bundle.benchmark:
            b = bundle.benchmark
            pts = b["percentiles"]
            tenant_gap_str = f"{b['tenant_pay_gap']:.1f}%" if b["tenant_pay_gap"] is not None else "Suppressed / Unavailable"
            parts.append(
                f"<p><strong>Institution Gap ({_esc(b['measure'])}):</strong> {tenant_gap_str} | "
                f"<strong>Percentile Band:</strong> {_esc(b['percentile_band'])} | "
                f"<strong>Reference Employers:</strong> {b['benchmark_n_employers']:,}</p>"
            )
            parts.append(
                f"""
                <table>
                  <thead>
                    <tr>
                      <th scope="col">p10</th>
                      <th scope="col">p25</th>
                      <th scope="col">p50 (Median)</th>
                      <th scope="col">p75</th>
                      <th scope="col">p90</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>{pts['p10']:.1f}%</td>
                      <td>{pts['p25']:.1f}%</td>
                      <td>{pts['p50']:.1f}%</td>
                      <td>{pts['p75']:.1f}%</td>
                      <td>{pts['p90']:.1f}%</td>
                    </tr>
                  </tbody>
                </table>
                <p><strong>Attribution:</strong> {_esc(b['source_attribution'])} ({_esc(b['source_licence'])})</p>
                """
            )
        else:
            parts.append("<p>External UK Gender Pay Gap benchmark distribution data is not available for this report configuration.</p>")

    # 6. Alert Summary
    if "alerts" in sections:
        heading = "6. Disparity & Quality Alert Summary"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        al = bundle.alerts_summary
        parts.append(
            f"<p>Total active non-suppressed alerts recorded for snapshot: <strong>{al['total_alerts']}</strong> "
            f"(Open: {al['by_status']['open']}, Acknowledged: {al['by_status']['acknowledged']}, Resolved: {al['by_status']['resolved']} | "
            f"Action: {al['by_severity']['action']}, Watch: {al['by_severity']['watch']}, Info: {al['by_severity']['info']}).</p>"
        )
        if al["highlights"]:
            parts.append(
                """
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Severity</th>
                      <th scope="col">Status</th>
                      <th scope="col">Department</th>
                      <th scope="col">Summary</th>
                    </tr>
                  </thead>
                  <tbody>
                """
            )
            for item in al["highlights"]:
                parts.append(
                    f"<tr><td>{_esc(item['severity'].upper())}</td><td>{_esc(item['status'])}</td>"
                    f"<td>{_esc(item['department'])}</td><td>{_esc(item['title'])}</td></tr>"
                )
            parts.append("</tbody></table>")

    # 7. Data Protection Section (HOW MANY hidden, NEVER WHICH)
    if "data_protection" in sections:
        heading = "7. Data Protection & Statistical Privacy"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        parts.append(
            f"""
            <div class="callout">
              <p><strong>Minimum Cell Threshold:</strong> k = {bundle.privacy_threshold} individuals per subgroup.</p>
              <p><strong>Hidden Subgroups Count:</strong> Exact metrics and headcounts for
              <strong>{bundle.suppressed_groups_count}</strong> small demographic cells/subgroups were suppressed
              (including complementary secondary suppression) to prevent re-identification. In accordance with
              institutional confidentiality safeguards, the specific identities and counts of suppressed groups are never disclosed.</p>
              <p><strong>Zero Individual Records:</strong> This report contains aggregate statistical summaries only.
              Individual employee names, identifiers, salaries, and personal risk scores are strictly excluded.</p>
            </div>
            """
        )

    # 8. Methodology Appendix
    if "methodology" in sections:
        heading = "8. Methodology Appendix"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2>")
        parts.append(
            """
            <table>
              <thead>
                <tr>
                  <th scope="col">Method / Metric</th>
                  <th scope="col">Statistical Specification</th>
                </tr>
              </thead>
              <tbody>
            """
        )
        for m in bundle.methodology_notes:
            parts.append(f"<tr><td><strong>{_esc(m['topic'])}</strong></td><td>{_esc(m['detail'])}</td></tr>")
        parts.append("</tbody></table>")
        if bundle.ml_fairness_notes:
            parts.append("<h3>Algorithmic Fairness &amp; Screening Notes</h3><ul>")
            for note in bundle.ml_fairness_notes:
                parts.append(f"<li>{_esc(note)}</li>")
            parts.append("</ul>")

    # 9. Limitations & Decision-Support Disclaimer
    if "limitations" in sections:
        heading = "9. Limitations & Decision-Support Disclaimer"
        section_headings.append(heading)
        parts.append(f"<h2>{_esc(heading)}</h2><ul>")
        for lim in bundle.limitations:
            parts.append(f"<li>{_esc(lim)}</li>")
        parts.append("</ul>")
        parts.append(f"<div class='warning-box'><strong>{_esc(bundle.disclaimer)}</strong></div>")

    parts.append("</body></html>")
    full_html = "\n".join(parts)

    buf = io.BytesIO()
    story = pymupdf.Story(full_html)
    writer = pymupdf.DocumentWriter(buf)
    mediabox = pymupdf.paper_rect("letter")
    where = mediabox + (40, 42, -40, -42)

    more = True
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()

    doc = pymupdf.open(stream=buf.getvalue(), filetype="pdf")
    doc.set_metadata(
        {
            "title": bundle.report_title,
            "subject": f"Aggregate Inclusion Report - {bundle.institution_name}",
            "author": "Inclusion Analytics Platform",
            "keywords": "inclusion, equity, aggregate metrics, privacy suppression",
        }
    )
    doc.xref_set_key(doc.pdf_catalog(), "Lang", "(en-US)")

    # Build PDF outline (TOC bookmarks) pointing to actual pages
    toc: List[Tuple[int, str, int]] = [(1, bundle.report_title, 1)]
    for heading in section_headings:
        found_page = 1
        for page_idx in range(len(doc)):
            if doc[page_idx].search_for(heading):
                found_page = page_idx + 1
                break
        toc.append((2, heading, found_page))
    doc.set_toc(toc)

    final_bytes = doc.tobytes(deflate=True, garbage=3)
    doc.close()
    return final_bytes


# ─────────────────────────────────────────────────────────────────────────────
# 2. DOCX Renderer (python-docx + Accessible Metadata, Tables, Alt Text)
# ─────────────────────────────────────────────────────────────────────────────

def _set_cell_background(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_repeat_table_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    trPr.append(tblHeader)


def _set_inline_image_alt_text(inline_shape, title: str, alt_text: str) -> None:
    """Populate wp:docPr name & descr attributes so screen readers read full alt text."""
    inline = inline_shape._inline
    docPr = inline.find(qn("wp:docPr"))
    if docPr is not None:
        docPr.set("title", title)
        docPr.set("descr", alt_text)


def _add_styled_table(doc: docx.Document, headers: List[str], rows: List[List[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"

    hdr_row = table.rows[0]
    _set_repeat_table_header(hdr_row)
    for idx, text in enumerate(headers):
        cell = hdr_row.cells[idx]
        _set_cell_background(cell, "07518A")
        p = cell.paragraphs[0]
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xF0, 0xD5)

    for row_vals in rows:
        row_cells = table.add_row().cells
        for idx, val in enumerate(row_vals):
            cell = row_cells[idx]
            _set_cell_background(cell, "FFFBF2")
            p = cell.paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x1B, 0x2A, 0x3A)


def render_docx_report(bundle: ReportDataBundle) -> bytes:
    """Render ReportDataBundle into an accessible Word (.docx) byte stream."""
    doc = docx.Document()
    sections = set(bundle.sections_included)

    # Accessible Document Metadata & Language (en-US)
    doc.core_properties.title = bundle.report_title
    doc.core_properties.subject = f"Aggregate Inclusion Report - {bundle.institution_name}"
    doc.core_properties.author = "Inclusion Analytics Platform"
    doc.core_properties.language = "en-US"

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(0x1B, 0x2A, 0x3A)
    rPr = normal_style.element.get_or_add_rPr()
    lang_el = OxmlElement("w:lang")
    lang_el.set(qn("w:val"), "en-US")
    rPr.append(lang_el)

    # Cover Heading
    title_heading = doc.add_heading(bundle.report_title, level=0)
    for r in title_heading.runs:
        r.font.color.rgb = RGBColor(0x07, 0x51, 0x8A)

    cover_meta = doc.add_paragraph()
    cover_meta.add_run("Institution: ").bold = True
    cover_meta.add_run(f"{bundle.institution_name}  |  ")
    cover_meta.add_run("Reporting Period: ").bold = True
    cover_meta.add_run(f"{bundle.period_label}\n")
    cover_meta.add_run("Dataset Snapshot Date: ").bold = True
    cover_meta.add_run(f"{bundle.as_of_date}  |  ")
    cover_meta.add_run("Generated: ").bold = True
    cover_meta.add_run(f"{bundle.generated_at_display}\n")
    cover_meta.add_run("Analysed Headcount: ").bold = True
    cover_meta.add_run(f"{bundle.total_headcount:,}  |  ")
    cover_meta.add_run("Data Provenance: ").bold = True
    cover_meta.add_run(bundle.data_provenance)

    if bundle.provenance_details:
        prov_p = doc.add_paragraph()
        prov_p.add_run("Data Source Attribution: ").bold = True
        prov_p.add_run(
            f"{bundle.provenance_details.get('source_name')} (v{bundle.provenance_details.get('source_version')}) — "
            f"Licence: {bundle.provenance_details.get('licence')}. {bundle.provenance_details.get('attribution_text')}"
        )

    # 1. Executive Summary
    if "executive_summary" in sections:
        doc.add_heading("1. Executive Summary", level=1)
        for para in bundle.executive_summary_paragraphs:
            doc.add_paragraph(para)

    # 2. Core Equity KPIs
    if "kpis" in sections:
        doc.add_heading("2. Core Inclusion & Equity KPIs", level=1)
        kpi_rows = [
            [
                kpi.title,
                kpi.value,
                kpi.status_label,
                f"{kpi.distinction_statement}\n{kpi.ci_statement}\n{kpi.adjusted_note}",
            ]
            for kpi in bundle.kpis
        ]
        _add_styled_table(
            doc,
            ["Indicator", "Value", "Status", "Uncertainty & Statistical Distinction"],
            kpi_rows,
        )

    # 3. Accessible Visual Charts
    if "charts" in sections and bundle.charts:
        doc.add_heading("3. Equity & Workforce Charts", level=1)
        for ch in bundle.charts:
            doc.add_heading(ch.title, level=2)
            pic = doc.add_picture(io.BytesIO(ch.png_bytes), width=Inches(6.2))
            _set_inline_image_alt_text(pic, ch.title, ch.alt_text)
            cap_p = doc.add_paragraph()
            cap_r = cap_p.add_run(ch.caption)
            cap_r.bold = True
            cap_r.font.size = Pt(9.5)
            alt_p = doc.add_paragraph()
            alt_r = alt_p.add_run(f"Accessible Description: {ch.alt_text}")
            alt_r.italic = True
            alt_r.font.size = Pt(9)

    # 4. Pay-Gap Decomposition
    if "decomposition" in sections:
        doc.add_heading("4. Pay-Gap Decomposition (Oaxaca-Blinder)", level=1)
        if bundle.decomposition:
            d = bundle.decomposition
            doc.add_paragraph(
                f"Comparison: {d['dimension']} | Covariates: {', '.join(d['covariates_used'])}\n{d['summary_sentence']}"
            )
            _add_styled_table(
                doc,
                ["Component", "Estimate (% of Log Gap)", "95% Bootstrap CI"],
                [
                    ["Total Observed Pay Gap", f"{d['total_gap_percent']:.1f}%", f"[{d['ci_low']}%, {d['ci_high']}%]"],
                    ["Explained by Observable Factors", f"{d['explained_pct']:.1f}%", f"[{d['explained_ci'][0]}%, {d['explained_ci'][1]}%]"],
                    ["Unexplained Remainder", f"{d['unexplained_pct']:.1f}%", f"[{d['unexplained_ci'][0]}%, {d['unexplained_ci'][1]}%]"],
                ],
            )
            warn_p = doc.add_paragraph()
            warn_p.add_run(f"Important Boundary: {d['limitation_disclaimer']}").bold = True
        else:
            doc.add_paragraph(
                "Pay-gap decomposition is unavailable for this dataset snapshot (insufficient cohort sample size n < 30 or missing covariates)."
            )

    # 5. UK Benchmark Comparison
    if "benchmarks" in sections:
        doc.add_heading("5. External Reference Benchmark (UK Gender Pay Gap)", level=1)
        if bundle.benchmark:
            b = bundle.benchmark
            pts = b["percentiles"]
            tenant_gap_str = f"{b['tenant_pay_gap']:.1f}%" if b["tenant_pay_gap"] is not None else "Suppressed / Unavailable"
            doc.add_paragraph(
                f"Institution Gap ({b['measure']}): {tenant_gap_str} | Percentile Band: {b['percentile_band']} | "
                f"Reference Employers: {b['benchmark_n_employers']:,}"
            )
            _add_styled_table(
                doc,
                ["p10", "p25", "p50 (Median)", "p75", "p90"],
                [[f"{pts['p10']:.1f}%", f"{pts['p25']:.1f}%", f"{pts['p50']:.1f}%", f"{pts['p75']:.1f}%", f"{pts['p90']:.1f}%"]],
            )
            doc.add_paragraph(f"Attribution: {b['source_attribution']} ({b['source_licence']})")
        else:
            doc.add_paragraph("External UK Gender Pay Gap benchmark distribution data is not available for this report.")

    # 6. Alert Summary
    if "alerts" in sections:
        doc.add_heading("6. Disparity & Quality Alert Summary", level=1)
        al = bundle.alerts_summary
        doc.add_paragraph(
            f"Total non-suppressed alerts recorded: {al['total_alerts']} "
            f"(Open: {al['by_status']['open']}, Acknowledged: {al['by_status']['acknowledged']}, Resolved: {al['by_status']['resolved']} | "
            f"Action: {al['by_severity']['action']}, Watch: {al['by_severity']['watch']}, Info: {al['by_severity']['info']})."
        )
        if al["highlights"]:
            _add_styled_table(
                doc,
                ["Severity", "Status", "Department", "Summary"],
                [[i["severity"].upper(), i["status"], i["department"], i["title"]] for i in al["highlights"]],
            )

    # 7. Data Protection Section (HOW MANY hidden, NEVER WHICH)
    if "data_protection" in sections:
        doc.add_heading("7. Data Protection & Statistical Privacy", level=1)
        dp = doc.add_paragraph()
        dp.add_run(f"Minimum Cell Threshold: k = {bundle.privacy_threshold} individuals per subgroup.\n").bold = True
        dp.add_run(
            f"Hidden Subgroups Count: Exact metrics and headcounts for {bundle.suppressed_groups_count} small demographic "
            f"cells/subgroups were suppressed (including complementary secondary suppression) to protect confidentiality. "
            f"Specific identities and counts of suppressed groups are never disclosed.\n"
        )
        dp.add_run(
            "Zero Individual Records: This report contains aggregate statistics only. "
            "Individual names, identifiers, salaries, and personal risk predictions are strictly excluded."
        )

    # 8. Methodology Appendix
    if "methodology" in sections:
        doc.add_heading("8. Methodology Appendix", level=1)
        _add_styled_table(
            doc,
            ["Method / Metric", "Statistical Specification"],
            [[m["topic"], m["detail"]] for m in bundle.methodology_notes],
        )
        if bundle.ml_fairness_notes:
            doc.add_heading("Algorithmic Fairness & Screening Notes", level=2)
            for note in bundle.ml_fairness_notes:
                doc.add_paragraph(note, style="List Bullet")

    # 9. Limitations & Decision-Support Disclaimer
    if "limitations" in sections:
        doc.add_heading("9. Limitations & Decision-Support Disclaimer", level=1)
        for lim in bundle.limitations:
            doc.add_paragraph(lim, style="List Bullet")
        disc_p = doc.add_paragraph()
        disc_r = disc_p.add_run(bundle.disclaimer)
        disc_r.bold = True

    out_buf = io.BytesIO()
    doc.save(out_buf)
    return out_buf.getvalue()
