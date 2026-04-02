import os
import re
from datetime import datetime
from markdown import markdown
from xhtml2pdf import pisa
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

TURKISH_MONTHS = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan",
    5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos",
    9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}

# ─── Font Kayıt ─────────────────────────────────────────────────────────────
FONT_DIR = "C:/Windows/Fonts"

_FONT_MAP = {
    "DejaVu":           "DejaVuSans.ttf",
    "DejaVuBold":       "DejaVuSans-Bold.ttf",
    "DejaVuItalic":     "DejaVuSans-Oblique.ttf",
    "DejaVuBoldItalic": "DejaVuSans-BoldOblique.ttf",
    "DejaVuMono":       "DejaVuSansMono.ttf",
    "DejaVuMonoBold":   "DejaVuSansMono-Bold.ttf",
}

_FALLBACK_MAP = {
    "DejaVu":           "arial.ttf",
    "DejaVuBold":       "arialbd.ttf",
    "DejaVuItalic":     "ariali.ttf",
    "DejaVuBoldItalic": "arialbi.ttf",
    "DejaVuMono":       "cour.ttf",
    "DejaVuMonoBold":   "courbd.ttf",
}


def _register_fonts():
    registered = False
    for alias, filename in _FONT_MAP.items():
        path = os.path.join(FONT_DIR, filename)
        if os.path.isfile(path):
            try:
                pdfmetrics.registerFont(TTFont(alias, path))
                registered = True
            except Exception as e:
                print(f"[WARN] Font kayit hatasi ({alias}): {e}")

    if not registered:
        for alias, filename in _FALLBACK_MAP.items():
            path = os.path.join(FONT_DIR, filename)
            if os.path.isfile(path):
                try:
                    pdfmetrics.registerFont(TTFont(alias, path))
                except Exception:
                    pass
        print("[INFO] DejaVu bulunamadi, Arial fallback kullaniliyor.")

    # Font ailesi tanimla — xhtml2pdf bunu kullanacak
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    try:
        registerFontFamily(
            "DejaVu",
            normal="DejaVu",
            bold="DejaVuBold",
            italic="DejaVuItalic",
            boldItalic="DejaVuBoldItalic",
        )
    except Exception:
        pass

    try:
        registerFontFamily(
            "DejaVuMono",
            normal="DejaVuMono",
            bold="DejaVuMonoBold",
            italic="DejaVuMono",
            boldItalic="DejaVuMonoBold",
        )
    except Exception:
        pass


_register_fonts()


# ─── Kod bloğu işleme ───────────────────────────────────────────────────────
def _process_code_blocks(html: str) -> str:
    """
    <pre><code> bloklarını xhtml2pdf-dostu düz <pre> bloklarına dönüştürür.
    Satır numarası eklenir ve her satır ayrı bir div olarak yazılır.
    """

    def _format_block(m):
        raw = m.group(1)
        # HTML entity decode
        raw = (raw.replace("&amp;", "&")
                  .replace("&lt;", "<")
                  .replace("&gt;", ">")
                  .replace("&quot;", '"')
                  .replace("&#x27;", "'"))
        lines = raw.split("\n")
        # Sondaki boş satırları temizle
        while lines and lines[-1].strip() == "":
            lines.pop()

        # Her satırı numara + içerik olarak formatla
        formatted_lines = []
        pad = len(str(len(lines)))  # satır numarası genişliği
        for i, line in enumerate(lines, 1):
            safe_line = (line.replace("&", "&amp;")
                             .replace("<", "&lt;")
                             .replace(">", "&gt;"))
            num = str(i).rjust(pad)
            # Boş satır için en az bir boşluk koy
            if not safe_line.strip():
                safe_line = " "
            formatted_lines.append(
                f'<span class="line-num">{num}</span>'
                f'<span class="line-sep"> | </span>'
                f'{safe_line}'
            )

        code_body = "\n".join(formatted_lines)
        return f'<pre class="codeblock">{code_body}</pre>'

    # <pre><code ...>…</code></pre>
    html = re.sub(
        r"<pre><code[^>]*>(.*?)</code></pre>",
        _format_block, html, flags=re.DOTALL
    )
    # bare <pre>…</pre>
    html = re.sub(
        r"<pre>(.*?)</pre>",
        _format_block, html, flags=re.DOTALL
    )
    return html


# ═════════════════════════════════════════════════════════════════════════════
CSS = """
/* ── SAYFA ── */
@page {
    size: A4;
    margin: 2.4cm 2.0cm 2.2cm 2.4cm;

    @frame footer {
        -pdf-frame-content: footer-content;
        bottom: 0.5cm;
        margin-left: 2.0cm;
        margin-right: 2.0cm;
        height: 1cm;
    }
}

body {
    font-family: DejaVu;
    font-size: 10.5pt;
    line-height: 1.70;
    color: #1a1a1a;
    text-align: justify;
}

/* ── SAYFA SONU ── */
.page-break { page-break-after: always; }

/* ══════════════════════════════════════════════════════════════════
   KAPAK SAYFASI  —  sade, akademik, border/background yok
   ══════════════════════════════════════════════════════════════════ */
.cover {
    text-align: center;
    padding-top: 2.5cm;
}

.cover-logo {
    margin-bottom: 8pt;
}

.cover-univ {
    font-family: DejaVuBold;
    font-size: 14pt;
    text-transform: uppercase;
    letter-spacing: 0.5pt;
    color: #111;
    margin-top: 4pt;
    margin-bottom: 2pt;
}

.cover-dept {
    font-family: DejaVu;
    font-size: 11pt;
    color: #444;
    margin-bottom: 0;
}

.cover-line {
    border: none;
    border-top: 1.5pt solid #333;
    width: 60%;
    margin: 18pt auto;
}

.cover-course {
    font-family: DejaVuItalic;
    font-size: 11pt;
    color: #555;
    margin-bottom: 14pt;
}

.cover-title {
    font-family: DejaVuBold;
    font-size: 20pt;
    color: #111;
    line-height: 1.30;
    margin-bottom: 4pt;
}

.cover-sub {
    font-family: DejaVu;
    font-size: 10pt;
    color: #777;
    letter-spacing: 2pt;
    text-transform: uppercase;
    margin-bottom: 0;
}

.cover-bottom {
    margin-top: 4.0cm;
    text-align: center;
    line-height: 1.70;
}

.cover-meta {
    font-family: DejaVu;
    font-size: 11pt;
    color: #333;
}

.cover-meta-bold {
    font-family: DejaVuBold;
    font-size: 11pt;
    color: #111;
}

.cover-date {
    font-family: DejaVu;
    font-size: 11pt;
    color: #555;
    margin-top: 2pt;
}

/* ══════════════════════════════════════════════════════════════════
   BASLIKLAR
   ══════════════════════════════════════════════════════════════════ */
h1 {
    font-family: DejaVuBold;
    font-size: 15.5pt;
    color: #0a2342;
    text-align: left;
    margin-top: 24pt;
    margin-bottom: 7pt;
    border-bottom: 2pt solid #0a2342;
    padding-bottom: 4pt;
    page-break-after: avoid;
}
h2 {
    font-family: DejaVuBold;
    font-size: 12.5pt;
    color: #0a2342;
    text-align: left;
    margin-top: 16pt;
    margin-bottom: 5pt;
    border-bottom: 0.5pt solid #b0c4de;
    padding-bottom: 3pt;
    page-break-after: avoid;
}
h3 {
    font-family: DejaVuBold;
    font-size: 11pt;
    color: #1a1a1a;
    text-align: left;
    margin-top: 11pt;
    margin-bottom: 4pt;
    page-break-after: avoid;
}

/* ── PARAGRAF ── */
p {
    margin-bottom: 6pt;
    text-align: justify;
    orphans: 3;
    widows: 3;
}

/* ── LISTELER ── */
ul, ol {
    margin-left: 18pt;
    margin-bottom: 7pt;
    display: block;
}
li {
    display: block;
    margin-bottom: 3pt;
    text-align: left;
}

/* ── TABLO ── */
table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 8pt;
    margin-bottom: 10pt;
    font-size: 9.5pt;
}
th {
    font-family: DejaVuBold;
    background-color: #dde8f5;
    border: 0.5pt solid #6699cc;
    padding: 4pt 7pt;
    text-align: left;
    color: #0a2342;
}
td {
    border: 0.5pt solid #b0c4de;
    padding: 3pt 7pt;
    text-align: left;
}
tr:nth-child(even) td { background-color: #f2f7fd; }

/* ══════════════════════════════════════════════════════════════════
   KOD BLOKLARI
   ══════════════════════════════════════════════════════════════════ */
pre.codeblock {
    font-family: DejaVuMono;
    font-size: 8pt;
    line-height: 1.50;
    background-color: #f6f8fa;
    border-left: 3pt solid #3b82f6;
    padding: 10pt 12pt;
    margin-top: 8pt;
    margin-bottom: 12pt;
    color: #24292f;
    white-space: pre-wrap;
    word-wrap: break-word;
    page-break-inside: avoid;
}

/* Satir numarasi */
.line-num {
    font-family: DejaVuMono;
    font-size: 7.5pt;
    color: #9ca3af;
}

/* Ayirici */
.line-sep {
    font-family: DejaVuMono;
    font-size: 7.5pt;
    color: #d1d5db;
}

/* Inline kod */
code {
    font-family: DejaVuMono;
    font-size: 9pt;
    background-color: #eef2f7;
    color: #1a4070;
    padding: 1pt 3pt;
}

/* ── ALINTI ── */
blockquote {
    border-left: 3pt solid #4a90d9;
    margin-left: 8pt;
    margin-top: 7pt;
    margin-bottom: 7pt;
    padding: 3pt 10pt;
    color: #444;
    font-family: DejaVuItalic;
    background-color: #f5f9ff;
}

/* ── YAZI STILLERI ── */
strong { font-family: DejaVuBold; }
em     { font-family: DejaVuItalic; }

/* ── YATAY CIZGI ── */
hr {
    border-top: 0.5pt solid #ccc;
    margin: 10pt 0;
}
"""


class ReportConverter:
    def convert_to_pdf(
        self,
        markdown_text: str,
        metadata: dict,
        output_filename: str = "proje_raporu.pdf",
    ) -> str:
        output_path = os.path.join(os.getcwd(), output_filename)

        student_name    = metadata.get("student_name", "").strip()
        project_name    = metadata.get("project_name", "Proje Raporu").strip()
        course_name     = metadata.get("course_name", "").strip()
        university_name = metadata.get("university_name", "").strip()
        department_name = metadata.get("department_name", "").strip()
        logo_base64     = metadata.get("logo_base64", "").strip()

        now      = datetime.now()
        date_str = f"{TURKISH_MONTHS[now.month]} {now.year}"

        # --- Logo ---
        logo_html = ""
        if logo_base64:
            logo_html = (
                f'<img src="data:image/png;base64,{logo_base64}" '
                f'class="cover-logo" style="max-height:72pt;" /><br/>'
            )

        # --- Markdown -> HTML ---
        html_body = markdown(
            markdown_text,
            extensions=["fenced_code", "tables", "nl2br"],
        )
        html_body = _process_code_blocks(html_body)

        # --- Kapak bilgi satiri ---
        meta_line = ""
        if student_name:
            meta_line = (
                f'<div class="cover-meta">'
                f'Hazirlayan - <span class="cover-meta-bold">{student_name}</span>'
                f'</div>'
            )

        # --- Kapak HTML ---
        def _div(text, cls):
            return f'<div class="{cls}">{text}</div>' if text else ""

        cover = f"""
<div class="cover">
    {logo_html}
    {_div(university_name, "cover-univ")}
    {_div(department_name, "cover-dept")}
    <hr class="cover-line"/>
    {_div(course_name, "cover-course")}
    <div class="cover-title">{project_name}</div>
    <div class="cover-sub">Proje Raporu</div>
    <div class="cover-bottom">
        {meta_line}
        <div class="cover-date">{date_str}</div>
    </div>
</div>
"""

        # --- Tam HTML ---
        full_html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>
    <style>{CSS}</style>
</head>
<body>
    {cover}
    <div class="page-break"></div>
    <div class="content">
        {html_body}
    </div>
</body>
</html>"""

        with open(output_path, "wb") as f:
            status = pisa.CreatePDF(
                full_html.encode("utf-8"),
                dest=f,
                encoding="utf-8",
            )

        if status.err:
            print(f"[WARN] PDF olusturuldu ama {status.err} hata vardi.")
        else:
            print(f"[OK] PDF olusturuldu: {output_path}")

        return output_path