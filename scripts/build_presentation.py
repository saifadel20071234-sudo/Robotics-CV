from io import BytesIO
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
OUT_PPTX = WORKSPACE / "docs" / "PharmaSort_Presentation_V3.pptx"

# Colors (3-color executive palette)
NAVY = RGBColor(15, 23, 42)        # #0F172A
SLATE_BG = RGBColor(248, 250, 252) # #F8FAFC
DARK_TEXT = RGBColor(30, 41, 59)   # #1E293B
MUTED_TEXT = RGBColor(100, 116, 139) # #64748B
ACCENT = RGBColor(2, 132, 199)     # #0284C7
ACCENT_LIGHT = RGBColor(224, 242, 254) # #E0F2FE
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)   # #CBD5E1
GREEN = RGBColor(22, 163, 74)
RED = RGBColor(220, 38, 38)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, tag_text, title_text):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()

    # Tag pill
    tag = slide.shapes.add_textbox(Inches(0.7), Inches(0.28), Inches(4.5), Inches(0.32))
    tf = tag.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = tag_text.upper()
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = ACCENT
    p.font.name = "Segoe UI"

    # Action Title
    tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.55), Inches(11.9), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = NAVY
    p.font.name = "Segoe UI"


def add_footer(slide, page_num):
    tb = slide.shapes.add_textbox(Inches(0.7), Inches(7.05), Inches(11.9), Inches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = f"PharmaSort (فارما سورت) v3.0  |  Autonomous Pharmaceutical Inspection & Sorting  |  Slide {page_num}"
    p.font.size = Pt(9.5)
    p.font.color.rgb = MUTED_TEXT
    p.font.name = "Segoe UI"


def add_card(slide, left, top, width, height, title, body_lines, accent_color=ACCENT):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    # Top strip
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.15), Inches(top + 0.12), Inches(width - 0.3), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent_color
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.28), Inches(width - 0.44), Inches(height - 0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = NAVY
    p.font.name = "Segoe UI"
    p.space_after = Pt(8)

    for line in body_lines:
        p2 = tf.add_paragraph()
        p2.text = f"• {line}"
        p2.font.size = Pt(12)
        p2.font.color.rgb = DARK_TEXT
        p2.font.name = "Segoe UI"
        p2.space_after = Pt(6)


def add_member_slot(slide, left, top, width, height, member_label, role_label, is_supervisor=False, image_path=None):
    # Card container
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = ACCENT if is_supervisor else BORDER
    card.line.width = Pt(1.5 if is_supervisor else 1)

    # Photo placeholder box
    photo_h = height - 0.72
    box_w = width - 0.24
    photo_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left + 0.12), Inches(top + 0.12), Inches(box_w), Inches(photo_h))
    photo_box.fill.solid()
    photo_box.fill.fore_color.rgb = ACCENT_LIGHT if is_supervisor else RGBColor(241, 245, 249)
    photo_box.line.color.rgb = ACCENT if is_supervisor else BORDER
    photo_box.line.width = Pt(1)

    if image_path and Path(image_path).exists():
        # Preserve original aspect ratio & optimize resolution to keep PPTX well under 10 MB
        with Image.open(image_path) as im:
            im_rgb = im.convert("RGB")
            im_rgb.thumbnail((520, 520), Image.Resampling.LANCZOS)
            iw, ih = im_rgb.size
            buf = BytesIO()
            im_rgb.save(buf, format="JPEG", quality=88, optimize=True)
            buf.seek(0)
        max_w = box_w - 0.08
        max_h = photo_h - 0.08
        scale = min(max_w / iw, max_h / ih)
        disp_w = iw * scale
        disp_h = ih * scale
        img_left = left + 0.12 + (box_w - disp_w) / 2
        img_top = top + 0.12 + (photo_h - disp_h) / 2
        slide.shapes.add_picture(buf, Inches(img_left), Inches(img_top), width=Inches(disp_w), height=Inches(disp_h))
    else:
        tf_p = photo_box.text_frame
        tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_p = tf_p.paragraphs[0]
        p_p.alignment = PP_ALIGN.CENTER
        p_p.text = "اضغط لإدراج الصورة\n[Photo]"
        p_p.font.size = Pt(9.5)
        p_p.font.color.rgb = ACCENT if is_supervisor else MUTED_TEXT
        p_p.font.name = "Segoe UI"

    # Name & Role text
    tb = slide.shapes.add_textbox(Inches(left + 0.08), Inches(top + photo_h + 0.14), Inches(width - 0.16), Inches(0.54))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = member_label
    p1.font.size = Pt(10.5)
    p1.font.bold = True
    p1.font.color.rgb = NAVY
    p1.font.name = "Segoe UI"

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = role_label
    p2.font.size = Pt(8.5)
    p2.font.color.rgb = ACCENT if is_supervisor else MUTED_TEXT
    p2.font.name = "Segoe UI"


# ==================== SLIDE 1: COVER ====================
s1 = prs.slides.add_slide(blank_layout)
set_bg(s1, NAVY)

# Left Studio 3D Image
img_3d = WORKSPACE / "assets" / "pharmasort_v3_3d_studio.jpg"
if img_3d.exists():
    s1.shapes.add_picture(str(img_3d), Inches(0.6), Inches(1.05), width=Inches(6.6))

# Right Title Content
tb1 = s1.shapes.add_textbox(Inches(7.5), Inches(1.4), Inches(5.3), Inches(4.8))
tf1 = tb1.text_frame
tf1.word_wrap = True

p = tf1.paragraphs[0]
p.text = "PHARMASORT (فارما سورت) v3.0"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = RGBColor(56, 189, 248)
p.font.name = "Segoe UI"
p.space_after = Pt(10)

p2 = tf1.add_paragraph()
p2.text = "Autonomous Pharmaceutical\nInspection & Sorting Station"
p2.font.size = Pt(30)
p2.font.bold = True
p2.font.color.rgb = WHITE
p2.font.name = "Segoe UI"
p2.space_after = Pt(14)

p3 = tf1.add_paragraph()
p3.text = "محطة فحص وفرز الأدوية الذكية المستقلة\nبالرؤية الحاسوبية والذكاء الاصطناعي (بدون باركود)"
p3.font.size = Pt(16)
p3.font.color.rgb = RGBColor(203, 213, 225)
p3.font.name = "Segoe UI"
p3.space_after = Pt(28)

p4 = tf1.add_paragraph()
p4.text = "60 × 60 × 60 cm Standalone Unit  |  Raspberry Pi 5 (8GB)  |  Arduino Mega\nTeam Leader: Saif Adel  |  21 Team Members (4 Hybrid Sub-Teams)"
p4.font.size = Pt(12)
p4.font.color.rgb = RGBColor(148, 163, 184)
p4.font.name = "Segoe UI"


# ==================== SLIDE 2: PROBLEM -> SOLUTION -> IMPACT ====================
s2 = prs.slides.add_slide(blank_layout)
set_bg(s2, SLATE_BG)
add_header(s2, "01 | Executive Summary & Innovation", "PharmaSort eliminates manual expiry errors on barcode-less Egyptian medicine cartons")
add_footer(s2, 2)

add_card(s2, 0.7, 1.6, 3.8, 5.0, "The Problem (المشكلة)", [
    "Manual expiry checking in pharmacies and warehouses is slow and error-prone.",
    "Most Egyptian medicine cartons lack GS1 DataMatrix barcodes containing expiry dates.",
    "Dates are printed via faint dot-matrix, inkjet, or blind debossed stamps on glossy boxes.",
    "Dispensing expired medication poses direct risks to patient safety."
], RED)

add_card(s2, 4.76, 1.6, 3.8, 5.0, "Creative Solution (الحل المبتكر)", [
    "100% Standalone 60×60×60 cm cell (no external laptop required).",
    "Zero barcode dependency: relies on 360° dual-camera Vision + Edge AI.",
    "Low-angle grazing LED lighting highlights blind debossed expiry stamps.",
    "2-Stage AI: YOLOv8n (NCNN) crops ROI + PaddleOCR extracts & verifies dates."
], ACCENT)

add_card(s2, 8.82, 1.6, 3.8, 5.0, "Impact & Fail-Safe (الأثر والأمان)", [
    "Strict Pharmaceutical Fail-Safe: any confidence < 70% routes to Expired/Review.",
    "Gentle, jam-free sorting via flat PVC conveyors and Y-chute servo gate.",
    "Real-time SQLite logging and wireless Streamlit dashboard over Wi-Fi.",
    "Automates tedious inventory auditing in seconds per carton."
], GREEN)


# ==================== SLIDE 3: FULL SYSTEM ARCHITECTURE ====================
s3 = prs.slides.add_slide(blank_layout)
set_bg(s3, SLATE_BG)
add_header(s3, "02 | System Architecture (3D Blueprint)", "Dual-conveyor transport and 360° dual-camera inspection operate 100% standalone")
add_footer(s3, 3)

img_bp = WORKSPACE / "assets" / "pharmasort_conveyor_blueprint.png"
if img_bp.exists():
    s3.shapes.add_picture(str(img_bp), Inches(0.95), Inches(1.4), width=Inches(11.4))


# ==================== SLIDE 4: MECHANICS DEEP-DIVE ====================
s4 = prs.slides.add_slide(blank_layout)
set_bg(s4, SLATE_BG)
add_header(s4, "03 | Mechanical Engineering", "Smooth PVC conveyors, 360° turntable, and Y-chute diverter ensure jam-free sorting")
add_footer(s4, 4)

img_conv = WORKSPACE / "assets" / "conveyor_internal_mechanism.png"
if img_conv.exists():
    s4.shapes.add_picture(str(img_conv), Inches(0.7), Inches(1.65), width=Inches(5.85))

img_div = WORKSPACE / "assets" / "sorting_diverter_mechanism.png"
if img_div.exists():
    s4.shapes.add_picture(str(img_div), Inches(6.78), Inches(1.88), width=Inches(5.85))

tb4_l = s4.shapes.add_textbox(Inches(0.7), Inches(5.3), Inches(5.85), Inches(1.3))
tf4_l = tb4_l.text_frame
tf4_l.word_wrap = True
p4l = tf4_l.paragraphs[0]
p4l.text = "Conveyor 1 & 2: Drive Roller with high-friction grip + 608ZZ bearings + smooth acrylic slider bed + flat PVC belt for smooth lateral servo pushing."
p4l.font.size = Pt(12)
p4l.font.color.rgb = DARK_TEXT
p4l.font.name = "Segoe UI"

tb4_r = s4.shapes.add_textbox(Inches(6.78), Inches(5.3), Inches(5.85), Inches(1.3))
tf4_r = tb4_r.text_frame
tf4_r.word_wrap = True
p4r = tf4_r.paragraphs[0]
p4r.text = "Y-Chute Diverter Gate: MG996R servo paddle switches ±35° before carton arrival, smoothly routing Valid cartons Left and Expired cartons Right."
p4r.font.size = Pt(12)
p4r.font.color.rgb = DARK_TEXT
p4r.font.name = "Segoe UI"


# ==================== SLIDE 5: HARDWARE & EDGE AI ====================
s5 = prs.slides.add_slide(blank_layout)
set_bg(s5, SLATE_BG)
add_header(s5, "04 | Electronics & 2-Stage Edge AI", "Raspberry Pi 5 (8GB) and Arduino Mega execute real-time detection and OCR locally")
add_footer(s5, 5)

add_card(s5, 0.7, 1.6, 3.8, 5.0, "Compute & Control", [
    "Raspberry Pi 5 (8GB RAM) + Active Cooler + 27W PSU inside 10 cm base.",
    "Arduino Mega 2560 controls 12V DC conveyor motors, Nema 17 turntable, and 3× MG996R servos.",
    "E18-D80NK photoelectric sensors + 12V 20A SMPS + E-Stop safety switch."
], NAVY)

add_card(s5, 4.76, 1.6, 3.8, 5.0, "Hybrid Dual-Camera Vision", [
    "Side Camera (Expiry Date): RPi Camera Module 3 (12MP Sony IMX708, HDR, Macro PDAF) via CSI.",
    "Top Camera (Drug Name): Logitech C920 Pro HD (1080p) via USB 3.0.",
    "Synchronized capture at 0°, 90°, 180°, 270° + Laplacian blur gate + CLAHE contrast boost."
], ACCENT)

add_card(s5, 8.82, 1.6, 3.8, 5.0, "2-Stage Edge AI & Dashboard", [
    "Stage 1 (YOLOv8n NCNN): locates expiry_area and drug_name ROIs on RPi 5 CPU.",
    "Stage 2 (PaddleOCR + Regex + RapidFuzz): reads high-res crops and validates EXP vs MFG.",
    "Live Wi-Fi Streamlit Dashboard + SQLite3 database hosted locally on Pi 5."
], GREEN)


# ==================== SLIDE 6: SUPERVISORS & LEADERSHIP ====================
s6 = prs.slides.add_slide(blank_layout)
set_bg(s6, SLATE_BG)
add_header(s6, "05 | Project Supervision & Leadership", "Academic supervisors and sub-team leaders guiding PharmaSort v3.0")
add_footer(s6, 6)

# Row 1: 1 Supervisor (Tamer) + Team Leader (Saif Adel)
supervisor_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372400025_f5d573dc.jpg"
saif_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372477160_b8733092.jpg"
add_member_slot(s6, 3.1, 1.55, 3.2, 2.55, "د. / م. تامر [الاسم الكامل]", "Project Supervisor | المشرف الأكاديمي", is_supervisor=True, image_path=supervisor_img)
add_member_slot(s6, 7.0, 1.55, 3.2, 2.55, "سيف عادل (Saif Adel)", "Team Leader | قائد الفريق", is_supervisor=True, image_path=saif_img)

# Row 2: 5 Sub-Team Leaders (Karim, Reda, Ziad, Amir, Ziad 2)
karim_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797373752971_5a1d3e3b.jpg"
reda_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372663320_531efb27.jpg"
ziad_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372685542_d8aa56f5.jpg"
amir_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372709925_20621d43.jpg"
ziad2_img = r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797373059004_b630773c.jpg"

add_member_slot(s6, 0.72, 4.35, 2.28, 2.45, "كريم [الاسم الكامل]", "Team Lead | السيور + الـ AI", image_path=karim_img)
add_member_slot(s6, 3.14, 4.35, 2.28, 2.45, "رضا [الاسم الكامل]", "Team Lead | الفرز + الكاميرات", image_path=reda_img)
add_member_slot(s6, 5.56, 4.35, 2.28, 2.45, "زياد [الاسم الكامل]", "Team Lead | المنصة + الداشبورد", image_path=ziad_img)
add_member_slot(s6, 7.98, 4.35, 2.28, 2.45, "أمير [الاسم الكامل]", "Team Lead | الكنترول + الكهرباء", image_path=amir_img)
add_member_slot(s6, 10.40, 4.35, 2.28, 2.45, "زياد [الاسم الكامل]", "Team Lead | قائد فريق", image_path=ziad2_img)


# ==================== SLIDE 7: TEAM MEMBERS (1 - 11) ====================
s7 = prs.slides.add_slide(blank_layout)
set_bg(s7, SLATE_BG)
add_header(s7, "06 | Team Roster (Part 1 of 2)", "PharmaSort Engineering Team — Members 1 to 11")
add_footer(s7, 7)

member_imgs_p1 = [
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372726537_7318fdff.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372737115_cf56244d.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372744969_22f24299.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372754929_f3d87e22.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372776835_c67a3f72.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372806057_7c3f7171.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372813698_543b711f.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797372856728_681577c9.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797373338586_83b6cd75.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797373345974_efaa89b7.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797373766901_5009b18f.jpg",
]

# Top row: 6 slots | Bottom row: 5 slots
for i in range(6):
    x = 0.65 + i * 2.02
    img = member_imgs_p1[i] if i < len(member_imgs_p1) else None
    add_member_slot(s7, x, 1.55, 1.88, 2.55, f"عضو {i+1}: [الاسم]", "Sub-Team [1/2/3/4]", image_path=img)

for i in range(5):
    x = 1.65 + i * 2.02
    idx = i + 6
    img = member_imgs_p1[idx] if idx < len(member_imgs_p1) else None
    add_member_slot(s7, x, 4.3, 1.88, 2.55, f"عضو {i+7}: [الاسم]", "Sub-Team [1/2/3/4]", image_path=img)


# ==================== SLIDE 8: TEAM MEMBERS (12 - 21) ====================
s8 = prs.slides.add_slide(blank_layout)
set_bg(s8, SLATE_BG)
add_header(s8, "07 | Team Roster (Part 2 of 2)", "PharmaSort Engineering Team — Members 12 to 21")
add_footer(s8, 8)

member_imgs_p2 = [
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797373935724_19302827.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797387577813_dd057009.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797387587697_4e7a23e1.jpg",
    r"C:\Users\Adel\.gemini\antigravity\brain\3d5b076a-7e3b-4336-8b2f-3f943290c2f4\.user_uploaded\media_1797387719951_b7bc5e8c.jpg",
]

# Top row: 5 slots | Bottom row: 5 slots
for i in range(5):
    x = 1.65 + i * 2.02
    img = member_imgs_p2[i] if i < len(member_imgs_p2) else None
    add_member_slot(s8, x, 1.55, 1.88, 2.55, f"عضو {i+12}: [الاسم]", "Sub-Team [1/2/3/4]", image_path=img)

for i in range(5):
    x = 1.65 + i * 2.02
    idx = i + 5
    img = member_imgs_p2[idx] if idx < len(member_imgs_p2) else None
    add_member_slot(s8, x, 4.3, 1.88, 2.55, f"عضو {i+17}: [الاسم]", "Sub-Team [1/2/3/4]", image_path=img)


prs.save(str(OUT_PPTX))
print("Saved PPTX:", OUT_PPTX, "Size MB:", round(OUT_PPTX.stat().st_size / (1024 * 1024), 2))
