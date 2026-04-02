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

# ─── FONT HACK (XHTML2PDF BUG BYPASS) ───────────────────────────────────────
def _setup_turkish_fonts():
    """
    Windows'ta xhtml2pdf'in CSS @font-face ile Temp klasöründe patlaması ve 
    dosya yolu bulunamadığında Türkçe karakterleri yutması sorununu tamamen aşar.
    Sistemdeki gerçek font dosyasını bulup, xhtml2pdf'in arka planda aradığı 
    varsayılan İngilizce fontların (Helvetica ve Courier) üzerine zorla yazar.
    """
    def _get_font_path(font_names):
        # Hem sistem fontlarını hem de kullanıcı seviyesindeki fontları tara
        search_dirs = [
            "C:/Windows/Fonts",
            os.path.join(os.environ.get('LOCALAPPDATA', 'C:/'), "Microsoft", "Windows", "Fonts"),
            os.path.join(os.environ.get('APPDATA', 'C:/'), "Microsoft", "Windows", "Fonts")
        ]
        for sdir in search_dirs:
            if not os.path.exists(sdir): continue
            try:
                # Küçük/büyük harf duyarsız arama
                files = {f.lower(): f for f in os.listdir(sdir)}
                for fname in font_names:
                    if fname.lower() in files:
                        return os.path.join(sdir, files[fname.lower()]).replace("\\", "/")
            except:
                pass
        return None

    # Arial yoksa Calibri, o da yoksa Tahoma bul
    reg = _get_font_path(["arial.ttf", "calibri.ttf", "tahoma.ttf", "segoeui.ttf"])
    bld = _get_font_path(["arialbd.ttf", "calibrib.ttf", "tahomabd.ttf", "segoeuib.ttf"])
    ita = _get_font_path(["ariali.ttf", "calibrii.ttf", "segoeuii.ttf"])
    mon = _get_font_path(["cour.ttf", "consola.ttf", "lucon.ttf"])

    if reg:
        try:
            # ReportLab ana damarına girip Helvetica'yı Türkçe TTF ile eziyoruz!
            pdfmetrics.registerFont(TTFont('Helvetica', reg))
            pdfmetrics.registerFont(TTFont('Helvetica-Bold', bld or reg))
            pdfmetrics.registerFont(TTFont('Helvetica-Oblique', ita or reg))
            pdfmetrics.registerFont(TTFont('Helvetica-BoldOblique', ita or reg))
            
            if mon:
                pdfmetrics.registerFont(TTFont('Courier', mon))
                pdfmetrics.registerFont(TTFont('Courier-Bold', mon))
                pdfmetrics.registerFont(TTFont('Courier-Oblique', mon))
                pdfmetrics.registerFont(TTFont('Courier-BoldOblique', mon))
                
            print(f"[OK] Türkçe Karakter Bypass Aktif! Bulunan Font: {reg}")
        except Exception as e:
            print(f"[WARN] Font bypass başarısız: {e}")

_setup_turkish_fonts()


# ─── Kod Bloğu İşleme (Tablo Yapısı - Sorunsuz Çalışan Kısım) ───────────────
def _process_code_blocks(html: str) -> str:
    def _format_block(m):
        raw = m.group(1)
        raw = (raw.replace("&amp;", "&")
                  .replace("&lt;", "<")
                  .replace("&gt;", ">")
                  .replace("&quot;", '"')
                  .replace("&#x27;", "'"))
        lines = raw.split("\n")
        
        while lines and lines[-1].strip() == "":
            lines.pop()

        rows = []
        for i, line in enumerate(lines, 1):
            safe_line = (line.replace("&", "&amp;")
                             .replace("<", "&lt;")
                             .replace(">", "&gt;"))
            
            if not safe_line.strip():
                safe_line = "&nbsp;"
            else:
                safe_line = f"<pre class='code-pre'>{safe_line}</pre>"

            rows.append(
                f"<tr>"
                f"<td class='code-num'>{i}</td>"
                f"<td class='code-line'>{safe_line}</td>"
                f"</tr>"
            )
        
        tbody = "\n".join(rows)
        return f'<table class="code-table"><tbody>{tbody}</tbody></table>'

    html = re.sub(
        r"<pre><code[^>]*>(.*?)</code></pre>",
        _format_block, html, flags=re.DOTALL
    )
    html = re.sub(
        r"<pre>(.*?)</pre>",
        _format_block, html, flags=re.DOTALL
    )
    return html


# ═════════════════════════════════════════════════════════════════════════════
# CSS Içinden @font-face tamamen silindi! Tüm fontlar Helvetica (yani ezilmiş Türkçe font) oldu.
CSS = """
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
    font-family: Helvetica, sans-serif;
    font-size: 10.5pt;
    line-height: 1.70;
    color: #1a1a1a;
    text-align: justify;
}

.page-break { page-break-after: always; }

/* ── KAPAK SAYFASI ── */
.cover { text-align: center; padding-top: 1.0cm; }
.cover-logo { margin-bottom: 8pt; }
.cover-univ { font-weight: bold; font-size: 14pt; text-transform: uppercase; letter-spacing: 0.5pt; color: #111; margin-top: 4pt; margin-bottom: 2pt; }
.cover-dept { font-size: 11pt; color: #444; margin-bottom: 0; }
.cover-line { border: none; border-top: 1.5pt solid #333; width: 60%; margin: 18pt auto; }
.cover-course { font-style: italic; font-size: 11pt; color: #555; margin-bottom: 14pt; }
.cover-title { font-weight: bold; font-size: 20pt; color: #111; line-height: 1.30; margin-bottom: 4pt; }
.cover-sub { font-size: 10pt; color: #777; letter-spacing: 2pt; text-transform: uppercase; margin-bottom: 0; }
.cover-bottom { margin-top: 2.0cm; text-align: center; line-height: 1.70; }
.cover-meta { font-size: 11pt; color: #333; }
.cover-meta-bold { font-weight: bold; font-size: 11pt; color: #111; }
.cover-date { font-size: 11pt; color: #555; margin-top: 2pt; }

/* ── BASLIKLAR ── */
h1 { font-weight: bold; font-size: 15.5pt; color: #0a2342; margin-top: 24pt; border-bottom: 2pt solid #0a2342; padding-bottom: 4pt; }
h2 { font-weight: bold; font-size: 12.5pt; color: #0a2342; margin-top: 16pt; border-bottom: 0.5pt solid #b0c4de; padding-bottom: 3pt; }
h3 { font-weight: bold; font-size: 11pt; color: #1a1a1a; margin-top: 11pt; }

p { margin-bottom: 6pt; text-align: justify; }
ul, ol { margin-left: 18pt; margin-bottom: 7pt; }
li { margin-bottom: 3pt; }

/* ── GENEL TABLOLAR ── */
table { width: 100%; border-collapse: collapse; margin-top: 8pt; margin-bottom: 10pt; font-size: 9.5pt; }
th { font-weight: bold; background-color: #dde8f5; border: 0.5pt solid #6699cc; padding: 4pt 7pt; text-align: left; }
td { border: 0.5pt solid #b0c4de; padding: 3pt 7pt; text-align: left; }
tr:nth-child(even) td { background-color: #f2f7fd; }

/* ── KOD BLOKLARI ── */
table.code-table { width: 100%; border: none; border-left: 3pt solid #3b82f6; background-color: #f6f8fa; margin-top: 8pt; margin-bottom: 12pt; }
table.code-table td { border: none; background-color: transparent; padding: 2pt 6pt; }
table.code-table tr:nth-child(even) td { background-color: transparent; }
td.code-num { width: 25pt; font-family: Courier, monospace; font-size: 8pt; color: #9ca3af; text-align: right; border-right: 0.5pt solid #d1d5db; }
td.code-line { font-family: Courier, monospace; font-size: 8.5pt; color: #24292f; text-align: left; }
pre.code-pre { margin: 0; padding: 0; font-family: Courier, monospace; font-size: 8.5pt; }

/* Inline kod */
code { font-family: Courier, monospace; font-size: 9pt; background-color: #eef2f7; color: #1a4070; padding: 1pt 3pt; }
blockquote { border-left: 3pt solid #4a90d9; margin-left: 8pt; margin-top: 7pt; margin-bottom: 7pt; padding: 3pt 10pt; color: #444; font-style: italic; background-color: #f5f9ff; }
hr { border-top: 0.5pt solid #ccc; margin: 10pt 0; }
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

        logo_html = ""
        if logo_base64:
            logo_html = (
                f'<img src="data:image/png;base64,{logo_base64}" '
                f'class="cover-logo" style="max-height:72pt;" /><br/>'
            )

        html_body = markdown(
            markdown_text,
            extensions=["fenced_code", "tables", "nl2br"],
        )
        html_body = _process_code_blocks(html_body)

        meta_line = ""
        if student_name:
            meta_line = (
                f'<div class="cover-meta">'
                f'Hazırlayan - <span class="cover-meta-bold">{student_name}</span>'
                f'</div>'
            )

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
                encoding="utf-8"
            )

        if status.err:
            print(f"[WARN] PDF olusturuldu ama hata vardi: {status.err}")
        else:
            print(f"[OK] PDF olusturuldu: {output_path}")

        return output_path