import os
import base64
import subprocess
from pathlib import Path
from markdown_it import MarkdownIt

# Paths
WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
MD_PATH = WORKSPACE / "docs" / "SECTIONS_FULL_GUIDE.md"
HTML_PATH = WORKSPACE / "docs_temp.html"
PDF_PATH = WORKSPACE / "MedScan_Full_Technical_Guide.pdf"
ARTIFACT_DIR = Path(r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4")
ARTIFACT_PDF = ARTIFACT_DIR / "MedScan_Full_Technical_Guide.pdf"
IMAGE_PATH = WORKSPACE / "assets" / "system_overview.jpg"

# Encode image to base64
img_b64 = ""
if IMAGE_PATH.exists():
    with open(IMAGE_PATH, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

# Read markdown
with open(MD_PATH, "r", encoding="utf-8") as f:
    md_content = f.read()

# Setup markdown parser
md = MarkdownIt('default').enable('table')
body_html = md.render(md_content)

# Insert the image right after the first title if available
if img_b64:
    image_tag = f'''
    <div style="text-align: center; margin: 25px 0 35px 0;">
        <img src="data:image/jpeg;base64,{img_b64}" style="width: 100%; max-width: 820px; border-radius: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.18); border: 1px solid #cbd5e1;" />
        <p style="font-size: 11pt; color: #64748b; margin-top: 8px; font-weight: 500;">الشكل 1: التصميم الهندسي العام لمحطة الفحص الذكية (MedScan Workcell Concept)</p>
    </div>
    '''
    # Insert after first h1
    if "</h1>" in body_html:
        parts = body_html.split("</h1>", 1)
        body_html = parts[0] + "</h1>" + image_tag + parts[1]

# Complete HTML Template with professional typography and print styles
html_content = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>MedScan - الدليل التقني الشامل للأقسام الثمانية</title>
<style>
    @page {{
        size: A4;
        margin: 18mm 14mm 18mm 14mm;
        @bottom-right {{
            content: "MedScan - Robotics-CV";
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
    
    * {{
        box-sizing: border-box;
    }}

    body {{
        font-family: 'Segoe UI', Tahoma, 'Arial', sans-serif;
        font-size: 10.5pt;
        line-height: 1.65;
        color: #1e293b;
        background-color: #ffffff;
        margin: 0;
        padding: 0;
        direction: rtl;
        text-align: right;
    }}

    /* Headers */
    h1 {{
        font-size: 22pt;
        color: #0f172a;
        border-bottom: 3px solid #2563eb;
        padding-bottom: 12px;
        margin-top: 0;
        margin-bottom: 20px;
        font-weight: 800;
    }}

    h2 {{
        font-size: 16pt;
        color: #1e40af;
        border-right: 5px solid #2563eb;
        padding-right: 12px;
        margin-top: 32px;
        margin-bottom: 14px;
        font-weight: 700;
        page-break-after: avoid;
    }}

    h3 {{
        font-size: 12.5pt;
        color: #0369a1;
        margin-top: 20px;
        margin-bottom: 8px;
        font-weight: 600;
        page-break-after: avoid;
    }}

    p {{
        margin: 8px 0;
    }}

    /* Tables */
    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 14px 0 20px 0;
        font-size: 9.5pt;
        page-break-inside: avoid;
    }}

    th {{
        background: linear-gradient(135deg, #1e3a8a, #2563eb);
        color: #ffffff;
        font-weight: 600;
        text-align: right;
        padding: 9px 12px;
        border: 1px solid #cbd5e1;
    }}

    td {{
        padding: 8px 12px;
        border: 1px solid #e2e8f0;
        vertical-align: middle;
    }}

    tr:nth-child(even) {{
        background-color: #f8fafc;
    }}

    tr:hover {{
        background-color: #f1f5f9;
    }}

    /* Code & ASCII Diagrams */
    pre {{
        background-color: #0f172a;
        color: #38bdf8;
        padding: 14px 16px;
        border-radius: 8px;
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: 9pt;
        line-height: 1.4;
        direction: ltr;
        text-align: left;
        overflow-x: auto;
        border: 1px solid #334155;
        page-break-inside: avoid;
        margin: 14px 0;
    }}

    code {{
        background-color: #f1f5f9;
        color: #0f172a;
        padding: 2px 6px;
        border-radius: 4px;
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: 9pt;
        border: 1px solid #e2e8f0;
    }}

    pre code {{
        background: transparent;
        color: inherit;
        padding: 0;
        border: none;
    }}

    /* Callouts / Blockquotes */
    blockquote {{
        border-right: 4px solid #f59e0b;
        background-color: #fffbeb;
        color: #92400e;
        padding: 10px 16px;
        margin: 16px 0;
        border-radius: 0 8px 8px 0;
        page-break-inside: avoid;
    }}

    blockquote strong {{
        color: #b45309;
    }}

    /* Lists */
    ul, ol {{
        padding-right: 22px;
        margin: 8px 0;
    }}

    li {{
        margin-bottom: 5px;
    }}

    hr {{
        border: none;
        height: 1px;
        background: linear-gradient(to left, transparent, #cbd5e1, transparent);
        margin: 28px 0;
    }}

    /* Page Break Helpers */
    .page-break {{
        page-break-before: always;
    }}

    /* Badge styles */
    .badge {{
        display: inline-block;
        padding: 3px 8px;
        font-size: 8.5pt;
        font-weight: 600;
        border-radius: 4px;
        margin-left: 4px;
    }}
    .badge-blue {{ background-color: #dbeafe; color: #1e40af; }}
    .badge-green {{ background-color: #dcfce7; color: #166534; }}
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
