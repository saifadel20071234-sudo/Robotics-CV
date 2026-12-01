import base64
import subprocess
from pathlib import Path
from markdown_it import MarkdownIt

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
MD_PATH = WORKSPACE / "docs" / "PHARMASORT_MASTER_SPEC_V3.md"
HTML_PATH = WORKSPACE / "docs_v3_temp.html"
PDF_PATH = WORKSPACE / "docs" / "PharmaSort_Master_Spec_V3.pdf"
IMAGE_PATH = WORKSPACE / "assets" / "pharmasort_conveyor_blueprint.png"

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
        <p style="font-size: 10pt; color: #475569; margin-top: 8px; font-weight: 600;">الشكل 1: المخطط الهندسي لمحطة PharmaSort v3.0 — نظام السير الناقل والمنصة الدوارة والفرز</p>
    </div>
    '''
    parts = body_html.split("</h1>", 1)
    body_html = parts[0] + "</h1>" + image_tag + parts[1]

html_content = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>PharmaSort (فارما سورت) v3.0 — الدليل الهندسي الشامل</title>
<style>
    @page {{
        size: A4;
        margin: 16mm 14mm 16mm 14mm;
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
        font-size: 19pt;
        color: #0f172a;
        border-bottom: 3px solid #2563eb;
        padding-bottom: 10px;
        margin: 0 0 16px 0;
        font-weight: 800;
    }}
    h2 {{
        font-size: 14pt;
        color: #1e40af;
        border-right: 5px solid #2563eb;
        padding-right: 11px;
        margin-top: 22px;
        margin-bottom: 10px;
        font-weight: 700;
    }}
    h3 {{
        font-size: 11.5pt;
        color: #0f172a;
        margin-top: 14px;
        margin-bottom: 6px;
        font-weight: 700;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 14px 0;
        font-size: 9.5pt;
    }}
    th, td {{
        border: 1px solid #cbd5e1;
        padding: 8px 10px;
        text-align: right;
        vertical-align: top;
    }}
    th {{
        background-color: #1e293b;
        color: #ffffff;
        font-weight: 700;
    }}
    tr:nth-child(even) {{
        background-color: #f8fafc;
    }}
    code {{
        background-color: #f1f5f9;
        padding: 1px 5px;
        border-radius: 4px;
        font-family: Consolas, monospace;
        font-size: 9pt;
        color: #0f172a;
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

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    f"--print-to-pdf={PDF_PATH}",
    str(HTML_PATH.as_uri())
], check=True)

HTML_PATH.unlink(missing_ok=True)
print("PDF generated:", PDF_PATH)
