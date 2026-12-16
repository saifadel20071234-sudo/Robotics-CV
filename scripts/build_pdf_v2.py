import base64
from pathlib import Path
from markdown_it import MarkdownIt

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
MD_PATH = WORKSPACE / "docs" / "PHARMASORT_MASTER_SPEC_V2.md"
HTML_PATH = WORKSPACE / "docs_v2_temp.html"
IMAGE_PATH = WORKSPACE / "assets" / "pharmasort_enclosed_xyz_blueprint.png"

img_b64 = ""
if IMAGE_PATH.exists():
    with open(IMAGE_PATH, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

with open(MD_PATH, "r", encoding="utf-8") as f:
    md_content = f.read()

md = MarkdownIt("default").enable("table")
body_html = md.render(md_content)

if img_b64 and "</h1>" in body_html:
    image_tag = f'''
    <div style="text-align: center; margin: 18px 0 28px 0; page-break-inside: avoid;">
        <img src="data:image/png;base64,{img_b64}" style="width: 100%; max-width: 820px; border-radius: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.14); border: 1px solid #cbd5e1;" />
        <p style="font-size: 10pt; color: #475569; margin-top: 8px; font-weight: 600;">الشكل 1: المخطط الهندسي والأبعاد الكاملة لمحطة PharmaSort (فارما سورت) — 60 × 60 × 60 سم (قاعدة 10 سم + غرفة 50 سم)</p>
    </div>
    '''
    parts = body_html.split("</h1>", 1)
    body_html = parts[0] + "</h1>" + image_tag + parts[1]

html_content = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>PharmaSort (فارما سورت) v2.0 — الدليل الهندسي الشامل</title>
<style>
    @page {{
        size: A4;
        margin: 16mm 14mm 16mm 14mm;
        @bottom-right {{
            content: "PharmaSort (فارما سورت) v2.0 — Engineering Spec";
            font-size: 8pt;
            color: #94a3b8;
            font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
        }}
        @bottom-left {{
            content: counter(page);
            font-size: 8pt;
            color: #94a3b8;
            font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
        }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
        font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
        font-size: 10pt;
        line-height: 1.62;
        color: #1e293b;
        background-color: #ffffff;
        margin: 0;
        padding: 0;
        direction: rtl;
        text-align: right;
    }}
    h1 {{
        font-size: 20pt;
        color: #0f172a;
        border-bottom: 3px solid #2563eb;
        padding-bottom: 10px;
        margin: 0 0 16px 0;
        font-weight: 800;
    }}
    h2 {{
        font-size: 14.5pt;
        color: #1e40af;
        border-right: 5px solid #2563eb;
        padding-right: 11px;
        margin-top: 24px;
        margin-bottom: 10px;
        font-weight: 700;
        page-break-after: avoid;
    }}
    h3 {{
        font-size: 11.8pt;
        color: #0369a1;
        margin-top: 16px;
        margin-bottom: 6px;
        font-weight: 700;
        page-break-after: avoid;
    }}
    p {{ margin: 6px 0; }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 12px 0 18px 0;
        font-size: 9pt;
        page-break-inside: avoid;
    }}
    th {{
        background: #1e3a8a;
        color: #ffffff;
        font-weight: 600;
        text-align: right;
        padding: 8px 10px;
        border: 1px solid #cbd5e1;
    }}
    td {{
        padding: 7px 10px;
        border: 1px solid #e2e8f0;
        vertical-align: middle;
    }}
    tr:nth-child(even) {{ background-color: #f8fafc; }}
    pre {{
        background-color: #0f172a;
        color: #38bdf8;
        padding: 12px 14px;
        border-radius: 8px;
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: 8.6pt;
        line-height: 1.45;
        direction: rtl;
        text-align: right;
        border: 1px solid #334155;
        page-break-inside: avoid;
        margin: 12px 0;
        white-space: pre-wrap;
    }}
    code {{
        background-color: #f1f5f9;
        color: #0f172a;
        padding: 1px 5px;
        border-radius: 4px;
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: 8.8pt;
        border: 1px solid #e2e8f0;
        direction: ltr;
        unicode-bidi: embed;
    }}
    pre code {{
        background: transparent;
        color: inherit;
        padding: 0;
        border: none;
    }}
    blockquote {{
        border-right: 4px solid #f59e0b;
        background-color: #fffbeb;
        color: #92400e;
        padding: 9px 14px;
        margin: 12px 0;
        border-radius: 0 8px 8px 0;
        page-break-inside: avoid;
    }}
    ul, ol {{ padding-right: 20px; margin: 6px 0; }}
    li {{ margin-bottom: 4px; }}
    hr {{
        border: none;
        height: 1px;
        background: #cbd5e1;
        margin: 20px 0;
    }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML written to {HTML_PATH}")
