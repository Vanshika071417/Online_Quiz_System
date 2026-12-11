"""
Generate Review 1, 2, 3 & 4 Comprehensive PowerPoint Presentation (.pptx)
and High-DPI Visual Charts (FMEA RPN Chart + House of Quality Diagram)
styled in the user's Earlier Presentation Theme (Warm Cream #F7F5F1, Crisp White
#FFFFFF cards, Sage Teal #568A80, Terracotta #D0805C, Ochre #CD972B, Charcoal #2C3431).

Outputs:
- docs/assets/fmea_rpn_chart.png
- docs/assets/hoq_diagram.png
- QuizSphere_Review_Presentation.pptx (23 widescreen 16:9 slides, preserving cover & Thank You slides)
"""

import os
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE


def load_font(size, bold=False):
    font_candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for path in font_candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def generate_fmea_rpn_chart(out_path):
    """Render clean high-DPI grouped bar chart in Warm Cream / Sage Teal / Terracotta theme."""
    W, H = 1520, 560
    CREAM_BG = (255, 255, 255)
    CHARCOAL = (44, 52, 49)
    MUTED = (90, 103, 104)
    GRID_LN = (221, 214, 204)
    TERRACOTTA = (208, 128, 92)
    TERRACOTTA_DARK = (168, 86, 52)
    SAGE = (86, 138, 128)
    SAGE_DARK = (52, 98, 89)
    OCHRE = (205, 151, 43)
    OLIVE = (120, 160, 128)

    img = Image.new("RGB", (W, H), CREAM_BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W - 1, H - 1], outline=GRID_LN, width=2)

    f_title = load_font(26, bold=True)
    f_sub = load_font(16, bold=False)
    f_lbl = load_font(15, bold=True)
    f_val = load_font(15, bold=True)
    f_axis = load_font(14, bold=False)

    draw.text((38, 18), "Avg Initial RPN vs. Revised RPN Across Project Modules (M1–M9)", fill=CHARCOAL, font=f_title)
    draw.text((38, 52), "Portfolio Avg RPN dropped 171.1 -> 19.4 (-88.6%) | Every module reduced below RPN = 50 safe threshold", fill=MUTED, font=f_sub)

    # Legend (top-right, clear of plot)
    draw.rectangle([975, 22, 998, 42], fill=TERRACOTTA)
    draw.text((1006, 20), "Avg Initial RPN", fill=CHARCOAL, font=f_lbl)
    draw.rectangle([1145, 22, 1168, 42], fill=SAGE)
    draw.text((1176, 20), "Avg Revised RPN", fill=CHARCOAL, font=f_lbl)
    draw.line([(1325, 32), (1355, 32)], fill=OCHRE, width=3)
    draw.text((1362, 20), "Action (100)", fill=OCHRE, font=f_axis)
    draw.line([(1325, 56), (1355, 56)], fill=OLIVE, width=3)
    draw.text((1362, 44), "Target (50)", fill=SAGE_DARK, font=f_axis)

    modules = [
        ("M1\nAuth", 150.0, 11.0),
        ("M2\nStudio", 147.5, 20.5),
        ("M3\nSchedule", 200.0, 12.0),
        ("M4\nArena/QR", 156.0, 13.0),
        ("M5\nProctor", 336.0, 48.0),
        ("M6\nGrading", 183.0, 23.0),
        ("M7\nGroups", 140.0, 15.0),
        ("M8\nFirebase", 200.0, 24.0),
        ("M9\nAdmin/DB", 123.0, 19.0),
    ]

    plot_l, plot_t, plot_r, plot_b = 78, 96, 1375, 482
    max_rpn = 365.0

    for tick in [0, 50, 100, 150, 200, 250, 300, 350]:
        y = int(plot_b - (tick / max_rpn) * (plot_b - plot_t))
        col = GRID_LN
        if tick == 100:
            col = OCHRE
        elif tick == 50:
            col = OLIVE
        draw.line([(plot_l, y), (plot_r, y)], fill=col, width=2 if tick in (50, 100) else 1)
        draw.text((30, y - 9), str(tick), fill=MUTED, font=f_axis)
        if tick == 100:
            draw.text((plot_r + 10, y - 9), "Threshold 100", fill=OCHRE, font=f_axis)
        elif tick == 50:
            draw.text((plot_r + 10, y - 9), "Safe Target 50", fill=SAGE_DARK, font=f_axis)

    draw.line([(plot_l, plot_t), (plot_l, plot_b)], fill=MUTED, width=2)
    draw.line([(plot_l, plot_b), (plot_r, plot_b)], fill=MUTED, width=2)

    n = len(modules)
    slot_w = (plot_r - plot_l) / n
    bar_w = 40

    for idx, (mlbl, v_init, v_rev) in enumerate(modules):
        cx = plot_l + slot_w * (idx + 0.5)
        h_init = (v_init / max_rpn) * (plot_b - plot_t)
        h_rev = (v_rev / max_rpn) * (plot_b - plot_t)

        x1_l, x1_r = int(cx - bar_w - 4), int(cx - 4)
        y1_t = int(plot_b - h_init)
        draw.rectangle([x1_l, y1_t, x1_r, plot_b], fill=TERRACOTTA)
        lbl_i = f"{v_init:.0f}" if v_init.is_integer() else f"{v_init:.1f}"
        draw.text((x1_l + 4, y1_t - 22), lbl_i, fill=TERRACOTTA_DARK, font=f_val)

        x2_l, x2_r = int(cx + 4), int(cx + bar_w + 4)
        y2_t = int(plot_b - h_rev)
        draw.rectangle([x2_l, y2_t, x2_r, plot_b], fill=SAGE)
        lbl_r = f"{v_rev:.0f}" if v_rev.is_integer() else f"{v_rev:.1f}"
        draw.text((x2_l + 6, y2_t - 22), lbl_r, fill=SAGE_DARK, font=f_val)

        lines = mlbl.split("\n")
        for li, ln in enumerate(lines):
            bbox = draw.textbbox((0, 0), ln, font=f_lbl)
            tw = bbox[2] - bbox[0]
            draw.text((int(cx - tw / 2), plot_b + 10 + li * 20), ln, fill=CHARCOAL, font=f_lbl)

    img.save(out_path)
    print(f"Saved chart: {out_path}")


def generate_hoq_diagram(out_path):
    """Render high-DPI House of Quality (QFD) diagram in Warm Cream / Sage Teal / Terracotta theme."""
    W, H = 1760, 960
    CREAM = (247, 245, 241)
    WHITE = (255, 255, 255)
    SAND = (243, 239, 232)
    BORDER = (210, 202, 190)
    CHARCOAL = (44, 52, 49)
    MUTED = (90, 103, 104)
    SAGE = (86, 138, 128)
    SAGE_DARK = (52, 98, 89)
    TERRACOTTA = (208, 128, 92)
    OCHRE = (205, 151, 43)
    SLATE_BLUE = (91, 127, 166)

    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)

    f_h1 = load_font(22, bold=True)
    f_bold = load_font(15, bold=True)
    f_reg = load_font(14, bold=False)
    f_sm = load_font(13, bold=True)
    f_xs = load_font(12, bold=False)

    left_w_x0 = 30
    left_w_x1 = 445
    wt_x1 = 505
    n_hows = 8
    col_w = 104
    mat_x0 = wt_x1
    mat_x1 = mat_x0 + n_hows * col_w  # 1337
    bench_x0 = mat_x1 + 16
    bench_x1 = 1730

    roof_base_y = 210
    how_hdr_y0 = 210
    how_hdr_y1 = 315
    mat_y0 = how_hdr_y1
    n_whats = 10
    row_h = 44
    mat_y1 = mat_y0 + n_whats * row_h  # 755

    # Title area top-left
    draw.text((30, 20), "HOUSE OF QUALITY (QFD)", fill=SAGE_DARK, font=f_h1)
    draw.text((30, 52), "Customer WHATs -> Technical HOWs", fill=CHARCOAL, font=f_bold)
    draw.text((30, 82), "Relationships:  [9] Strong (Sage)   [3] Moderate (Blue)   [1] Weak (Ochre)", fill=MUTED, font=f_reg)
    draw.text((30, 108), "Roof Synergies:  ++ Strong Positive   + Positive   - Trade-off", fill=MUTED, font=f_reg)

    # Roof triangle & lattice
    mid_x = (mat_x0 + mat_x1) / 2
    roof_h = 192.0
    apex_y = roof_base_y - roof_h
    draw.polygon([(mat_x0, roof_base_y), (mid_x, apex_y), (mat_x1, roof_base_y)], fill=WHITE, outline=SAGE, width=2)

    corr_pairs = {
        (0, 1): "+", (0, 2): "+", (0, 4): "+", (0, 5): "+", (0, 6): "++", (0, 7): "+",
        (1, 3): "+", (1, 4): "+", (1, 7): "++",
        (2, 4): "+", (2, 5): "++", (2, 6): "+",
        (3, 4): "+", (3, 5): "+", (3, 7): "+",
        (4, 6): "+", (4, 7): "+",
        (5, 6): "+", (5, 7): "+",
        (6, 7): "++",
        (0, 3): "-", (1, 5): "-",
    }
    slope = roof_h / ((mat_x1 - mat_x0) / 2.0)
    for k in range(1, n_hows):
        xk = mat_x0 + k * col_w
        x_end_r = (xk + mat_x1) / 2.0
        y_end_r = roof_base_y - (x_end_r - xk) * slope
        draw.line([(xk, roof_base_y), (x_end_r, y_end_r)], fill=BORDER, width=1)
        x_end_l = (mat_x0 + xk) / 2.0
        y_end_l = roof_base_y - (xk - x_end_l) * slope
        draw.line([(xk, roof_base_y), (x_end_l, y_end_l)], fill=BORDER, width=1)

    for (i, j), sym in corr_pairs.items():
        xi = mat_x0 + (i + 0.5) * col_w
        xj = mat_x0 + (j + 0.5) * col_w
        cx = (xi + xj) / 2.0
        cy = roof_base_y - ((xj - xi) / 2.0) * slope
        col = SAGE_DARK if sym == "++" else (SLATE_BLUE if sym == "+" else TERRACOTTA)
        draw.ellipse([cx - 12, cy - 10, cx + 12, cy + 10], fill=WHITE, outline=col, width=2)
        tw = draw.textbbox((0, 0), sym, font=f_sm)[2]
        draw.text((cx - tw / 2, cy - 8), sym, fill=col, font=f_sm)

    hows = [
        ("HOW-1", "Firebase\nRTDB Sync\n[▲]"),
        ("HOW-2", "O(1) Auto-\nGrading\n[▼]"),
        ("HOW-3", "QR Gen &\nScanner\n[▲]"),
        ("HOW-4", "Anti-Cheat\nProctor\n[▲]"),
        ("HOW-5", "Quiz Time\nSchedule\n[▲]"),
        ("HOW-6", "Mobile PWA\n& Focus\n[▲]"),
        ("HOW-7", "RBAC & IDs\nAdmin Gate\n[▲]"),
        ("HOW-8", "Pytest &\nPoka-Yoke\n[▲]"),
    ]
    draw.rectangle([left_w_x0, how_hdr_y0, wt_x1, how_hdr_y1], fill=SAGE, outline=BORDER, width=2)
    draw.text((left_w_x0 + 14, how_hdr_y0 + 38), "Customer Requirements (WHATs)", fill=WHITE, font=f_bold)
    draw.text((left_w_x1 + 14, how_hdr_y0 + 38), "Wt", fill=WHITE, font=f_bold)

    for j, (hid, hname) in enumerate(hows):
        x0 = mat_x0 + j * col_w
        draw.rectangle([x0, how_hdr_y0, x0 + col_w, how_hdr_y1], fill=SAGE, outline=BORDER, width=2)
        draw.text((x0 + 26, how_hdr_y0 + 10), hid, fill=(224, 242, 238), font=f_sm)
        for li, line in enumerate(hname.split("\n")):
            tw = draw.textbbox((0, 0), line, font=f_xs)[2]
            draw.text((x0 + (col_w - tw) / 2, how_hdr_y0 + 34 + li * 20), line, fill=WHITE, font=f_xs)

    draw.rectangle([bench_x0, how_hdr_y0, bench_x1, how_hdr_y1], fill=SAGE, outline=BORDER, width=2)
    draw.text((bench_x0 + 48, how_hdr_y0 + 14), "Competitive Benchmark (1–5)", fill=WHITE, font=f_bold)
    draw.ellipse([bench_x0 + 18, how_hdr_y0 + 50, bench_x0 + 30, how_hdr_y0 + 62], fill=(220, 252, 231))
    draw.text((bench_x0 + 36, how_hdr_y0 + 47), "QuizSphere Pro (5.0)", fill=(220, 252, 231), font=f_sm)
    draw.polygon([(bench_x0 + 210, how_hdr_y0 + 49), (bench_x0 + 217, how_hdr_y0 + 56), (bench_x0 + 210, how_hdr_y0 + 63), (bench_x0 + 203, how_hdr_y0 + 56)], fill=(254, 243, 199))
    draw.text((bench_x0 + 223, how_hdr_y0 + 47), "Google Forms (2.8)", fill=(254, 243, 199), font=f_sm)
    draw.polygon([(bench_x0 + 24, how_hdr_y0 + 75), (bench_x0 + 18, how_hdr_y0 + 87), (bench_x0 + 30, how_hdr_y0 + 87)], fill=(254, 226, 226))
    draw.text((bench_x0 + 36, how_hdr_y0 + 73), "Paper Exam (2.3)", fill=(254, 226, 226), font=f_sm)

    for s in range(1, 6):
        sx = int(bench_x0 + 35 + (s - 1) * ((bench_x1 - bench_x0 - 70) / 4.0))
        draw.line([(sx, mat_y0), (sx, mat_y1)], fill=BORDER, width=1)
        draw.text((sx - 4, mat_y1 + 6), str(s), fill=MUTED, font=f_xs)

    whats = [
        ("W01 Zero lost answers on crash/drop", 5,      [9, 9, 0, 0, 0, 0, 0, 3], 5, 3, 4),
        ("W02 Instant accurate grading & review", 5,     [3, 9, 0, 0, 0, 0, 0, 9], 5, 4, 1),
        ("W03 Effortless join via Code / Scan QR", 4,    [3, 0, 9, 0, 3, 3, 3, 3], 5, 3, 1),
        ("W04 Fair, cheat-resistant exam", 5,            [0, 0, 0, 9, 3, 1, 3, 3], 5, 2, 4),
        ("W05 Optional live/end exam scheduling", 4,     [3, 3, 0, 3, 9, 0, 0, 3], 5, 2, 3),
        ("W06 Cross-device sync (Web & Desktop)", 5,     [9, 0, 3, 0, 3, 3, 9, 3], 5, 4, 1),
        ("W07 Mobile-friendly UI & Focus Mode", 4,       [0, 0, 3, 3, 0, 9, 0, 3], 5, 4, 2),
        ("W08 Classroom groups, chat & polls", 4,        [9, 0, 9, 0, 3, 3, 3, 0], 5, 1, 2),
        ("W09 RBAC security & STU/TCH/ADM IDs", 5,       [3, 0, 0, 3, 0, 0, 9, 3], 5, 2, 3),
        ("W10 CSV gradebooks & auto DB backups", 4,      [3, 3, 0, 3, 0, 0, 3, 9], 5, 3, 2),
    ]

    pts_qs, pts_gf, pts_pp = [], [], []
    for i, (wtxt, wt, rels, bq, bg, bp) in enumerate(whats):
        y0 = mat_y0 + i * row_h
        y1 = y0 + row_h
        rbg = WHITE if i % 2 == 0 else SAND
        draw.rectangle([left_w_x0, y0, left_w_x1, y1], fill=rbg, outline=BORDER, width=1)
        draw.text((left_w_x0 + 12, y0 + 12), wtxt, fill=CHARCOAL, font=f_reg)

        draw.rectangle([left_w_x1, y0, wt_x1, y1], fill=rbg, outline=BORDER, width=1)
        draw.text((left_w_x1 + 24, y0 + 12), str(wt), fill=SAGE_DARK, font=f_bold)

        for j, rv in enumerate(rels):
            x0 = mat_x0 + j * col_w
            draw.rectangle([x0, y0, x0 + col_w, y1], fill=rbg, outline=BORDER, width=1)
            if rv > 0:
                cx, cy = x0 + col_w / 2, y0 + row_h / 2
                bcol = SAGE if rv == 9 else (SLATE_BLUE if rv == 3 else OCHRE)
                draw.ellipse([cx - 14, cy - 13, cx + 14, cy + 13], fill=bcol)
                draw.text((cx - 4, cy - 9), str(rv), fill=WHITE, font=f_sm)

        draw.rectangle([bench_x0, y0, bench_x1, y1], fill=rbg, outline=BORDER, width=1)
        cy = y0 + row_h / 2
        for val, arr in [(bq, pts_qs), (bg, pts_gf), (bp, pts_pp)]:
            px = int(bench_x0 + 35 + (val - 1) * ((bench_x1 - bench_x0 - 70) / 4.0))
            arr.append((px, cy))

    draw.line(pts_pp, fill=TERRACOTTA, width=3)
    draw.line(pts_gf, fill=OCHRE, width=3)
    draw.line(pts_qs, fill=SAGE_DARK, width=4)
    for px, py in pts_pp:
        draw.polygon([(px, py - 7), (px - 7, py + 6), (px + 7, py + 6)], fill=TERRACOTTA)
    for px, py in pts_gf:
        draw.polygon([(px, py - 7), (px + 7, py), (px, py + 7), (px - 7, py)], fill=OCHRE)
    for px, py in pts_qs:
        draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=SAGE_DARK, outline=WHITE, width=1)

    raw_scores = [192, 114, 99, 96, 90, 80, 141, 177]
    rel_pcts = ["19.4%", "11.5%", "10.0%", "9.7%", "9.1%", "8.1%", "14.3%", "17.9%"]
    ranks = ["#1", "#4", "#5", "#6", "#7", "#8", "#3", "#2"]

    bot_rows = [
        ("Raw Importance Score", [str(s) for s in raw_scores], SAGE, WHITE),
        ("Relative Weight %", rel_pcts, WHITE, CHARCOAL),
        ("Priority Rank (1 = Top)", ranks, SAND, SAGE_DARK),
    ]
    for r_i, (r_lbl, r_vals, r_bg, r_fg) in enumerate(bot_rows):
        ry0 = mat_y1 + r_i * 42 + 12
        ry1 = ry0 + 40
        draw.rectangle([left_w_x0, ry0, wt_x1, ry1], fill=r_bg, outline=BORDER, width=1)
        draw.text((left_w_x0 + 20, ry0 + 10), r_lbl, fill=WHITE if r_bg == SAGE else CHARCOAL, font=f_bold)
        for j, v in enumerate(r_vals):
            x0 = mat_x0 + j * col_w
            draw.rectangle([x0, ry0, x0 + col_w, ry1], fill=r_bg, outline=BORDER, width=1)
            tw = draw.textbbox((0, 0), v, font=f_bold)[2]
            draw.text((x0 + (col_w - tw) / 2, ry0 + 10), v, fill=r_fg, font=f_bold)

    img.save(out_path)
    print(f"Saved chart: {out_path}")


def delete_slide_by_index(prs, idx):
    """Remove a slide cleanly from presentation XML and drop its relationship."""
    sldIdLst = prs.slides._sldIdLst
    sldId = list(sldIdLst)[idx]
    rId = sldId.rId
    sldIdLst.remove(sldId)
    prs.part.drop_rel(rId)


def build_review_presentation():
    os.makedirs("docs/assets", exist_ok=True)
    fmea_chart_path = os.path.abspath("docs/assets/fmea_rpn_chart.png")
    hoq_chart_path = os.path.abspath("docs/assets/hoq_diagram.png")
    template_path = os.path.abspath("docs/assets/earlier_theme_template.pptx")

    generate_fmea_rpn_chart(fmea_chart_path)
    generate_hoq_diagram(hoq_chart_path)

    # Load exact earlier template (Warm Cream #F7F5F1, Raleway/JasmineUPC, Cover & Thank You graphics)
    prs = Presentation(template_path)

    # Palette mapped to earlier template theme1.xml
    CHARCOAL = RGBColor(44, 52, 49)         # #2C3431 Primary Ink
    MUTED_INK = RGBColor(90, 103, 104)      # #5A6768 Muted Slate
    CARD_BG = RGBColor(255, 255, 255)       # #FFFFFF Pure White Cards
    SAND_ALT = RGBColor(243, 239, 232)      # #F3EFE8 Warm Sand Alt Row
    CARD_BORDER = RGBColor(221, 214, 204)   # #DDD6CC Subtle Warm Border

    SAGE_TEAL = RGBColor(86, 138, 128)      # #568A80 Primary Accent
    SAGE_DEEP = RGBColor(48, 102, 91)       # #30665B High-contrast Teal Text
    TERRACOTTA = RGBColor(208, 128, 92)     # #D0805C Warm Alert Accent
    TERRA_DEEP = RGBColor(168, 86, 52)      # #A85634 High-contrast Terracotta Text
    OCHRE_GOLD = RGBColor(205, 151, 43)     # #CD972B Warm Amber
    OCHRE_DEEP = RGBColor(154, 106, 16)     # #9A6A10 High-contrast Amber Text
    OLIVE_GREEN = RGBColor(120, 160, 128)   # #78A080 Positive Secondary
    SLATE_BLUE = RGBColor(91, 127, 166)     # #5B7FA6 Slate Blue Accent
    WHITE_TXT = RGBColor(255, 255, 255)

    FONT_TITLE = "Raleway"
    FONT_BODY = "Raleway"

    # Customize Slide 0 (Title Cover) and Slide 16 (Thank You) BEFORE adding/deleting so partnames never collide
    cover = prs.slides[0]
    for sh in cover.shapes:
        if sh.has_text_frame and "Online Quiz System" in sh.text_frame.text:
            sh.left = Inches(0.65)
            sh.top = Inches(0.85)
            sh.width = Inches(6.45)
            sh.height = Inches(2.85)
            tf = sh.text_frame
            tf.word_wrap = True
            tf.clear()
            p_tag = tf.paragraphs[0]
            p_tag.text = "BBAT104 TQM · REVIEWS 1, 2, 3 & 4 MASTER DECK"
            p_tag.font.name = FONT_TITLE
            p_tag.font.size = Pt(11)
            p_tag.font.bold = True
            p_tag.font.color.rgb = SAGE_DEEP
            p_tag.space_after = Pt(10)

            p_main = tf.add_paragraph()
            p_main.text = "Online Quiz System\n(QuizSphere Pro)"
            p_main.font.name = FONT_TITLE
            p_main.font.size = Pt(36)
            p_main.font.bold = True
            p_main.font.color.rgb = CHARCOAL
            p_main.line_spacing = 1.12

            p_sub = tf.add_paragraph()
            p_sub.text = "Cloud Quiz PWA + Desktop · Stakeholders, Module FMEA & House of Quality (HOQ)"
            p_sub.font.name = FONT_BODY
            p_sub.font.size = Pt(14)
            p_sub.font.color.rgb = MUTED_INK
            p_sub.space_before = Pt(14)

        elif sh.has_text_frame and "Vanshika" in sh.text_frame.text:
            sh.left = Inches(0.65)
            sh.top = Inches(4.15)
            sh.width = Inches(6.35)
            sh.height = Inches(2.25)
            tf = sh.text_frame
            tf.word_wrap = True
            tf.clear()
            p1 = tf.paragraphs[0]
            p1.text = "Presented by: Vanshika Malik"
            p1.font.name = FONT_TITLE
            p1.font.size = Pt(18)
            p1.font.bold = True
            p1.font.color.rgb = CHARCOAL
            p2 = tf.add_paragraph()
            p2.text = "Baseline System 9  |  Assigned Quality Goal: Q20"
            p2.font.name = FONT_BODY
            p2.font.size = Pt(12)
            p2.font.color.rgb = SAGE_DEEP
            p2.space_before = Pt(6)
            p3 = tf.add_paragraph()
            p3.text = "Live Site: https://vanshika071417.github.io/Online_Quiz_System/\nRepo: github.com/Vanshika071417/Online_Quiz_System (v4.13)"
            p3.font.name = FONT_BODY
            p3.font.size = Pt(11)
            p3.font.color.rgb = MUTED_INK
            p3.space_before = Pt(6)

    # Customize preserved Thank You slide (still at index 16 until cleanup below)
    thanks_sl = prs.slides[16]
    sub_ty = thanks_sl.shapes.add_textbox(Inches(6.60), Inches(3.25), Inches(5.90), Inches(1.8))
    tf_ty = sub_ty.text_frame
    tf_ty.word_wrap = True
    p_ty1 = tf_ty.paragraphs[0]
    p_ty1.text = "Presented by Vanshika Malik"
    p_ty1.font.name = FONT_TITLE
    p_ty1.font.size = Pt(16)
    p_ty1.font.bold = True
    p_ty1.font.color.rgb = SAGE_DEEP
    p_ty2 = tf_ty.add_paragraph()
    p_ty2.text = "BBAT104 TQM · Baseline System 9 · Goal Q20\nReviews 1–4 Complete · Ready for Live Demo & Viva!"
    p_ty2.font.name = FONT_BODY
    p_ty2.font.size = Pt(13)
    p_ty2.font.color.rgb = MUTED_INK
    p_ty2.space_before = Pt(8)

    TOTAL_SLIDES = 23
    title_only_layout = prs.slide_layouts[23]  # 'Title Only' from original template

    def new_content_slide(title_text, category_text, slide_num):
        sl = prs.slides.add_slide(title_only_layout)
        # Clear footer/date clutter and style slide number + native title cleanly
        for sh in list(sl.shapes):
            nm = sh.name.lower()
            if "footer" in nm or "date" in nm:
                sh.text_frame.text = ""
            elif "slide number" in nm:
                sh.left = Inches(11.9)
                sh.top = Inches(0.24)
                sh.width = Inches(0.85)
                sh.height = Inches(0.32)
                tfn = sh.text_frame
                tfn.clear()
                pn = tfn.paragraphs[0]
                pn.text = f"{slide_num}/{TOTAL_SLIDES}"
                pn.font.name = FONT_BODY
                pn.font.size = Pt(10.5)
                pn.font.bold = True
                pn.font.color.rgb = MUTED_INK
                pn.alignment = PP_ALIGN.RIGHT
            elif "title" in nm:
                sh.left = Inches(0.65)
                sh.top = Inches(0.50)
                sh.width = Inches(11.6)
                sh.height = Inches(0.75)
                tft = sh.text_frame
                tft.margin_top = tft.margin_bottom = tft.margin_left = tft.margin_right = 0
                tft.word_wrap = True
                tft.clear()
                pt = tft.paragraphs[0]
                pt.text = title_text
                pt.font.name = FONT_TITLE
                pt.font.size = Pt(22)
                pt.font.bold = True
                pt.font.color.rgb = CHARCOAL

        # Uppercase category tag above native title
        sub_box = sl.shapes.add_textbox(Inches(0.65), Inches(0.22), Inches(11.0), Inches(0.28))
        tf_sub = sub_box.text_frame
        tf_sub.margin_top = tf_sub.margin_bottom = tf_sub.margin_left = tf_sub.margin_right = 0
        p_sub = tf_sub.paragraphs[0]
        p_sub.text = category_text.upper()
        p_sub.font.name = FONT_TITLE
        p_sub.font.size = Pt(9.5)
        p_sub.font.bold = True
        p_sub.font.color.rgb = SAGE_DEEP

        # Subtle Warm Sage divider line below header
        rule = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.30), Inches(12.03), Inches(0.025))
        rule.fill.solid()
        rule.fill.fore_color.rgb = CARD_BORDER
        rule.line.fill.background()
        return sl

    def add_card(slide, left, top, width, height, stripe_color=None, fill_rgb=CARD_BG):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.adjustments[0] = 0.03
        card.fill.solid()
        card.fill.fore_color.rgb = fill_rgb
        card.line.color.rgb = CARD_BORDER
        card.line.width = Pt(1.2)
        if stripe_color:
            stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.07))
            stripe.fill.solid()
            stripe.fill.fore_color.rgb = stripe_color
            stripe.line.fill.background()
        return card

    def style_table_cell(cell, text, font_size=9.5, bold=False, color=CHARCOAL, bg_color=CARD_BG, align=PP_ALIGN.LEFT):
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.07)
        cell.margin_right = Inches(0.07)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = str(text)
        p.font.name = FONT_BODY
        p.font.size = Pt(font_size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.alignment = align

    # =========================================================================
    # SLIDE 2: Review 1 & 2 Incorporation & Post-Review Upgrades
    # =========================================================================
    s2 = new_content_slide("Review 1 & 2 Corrections Incorporated + Platform Upgrades (v4.13)", "NOTICE COMPLIANCE · CONTINUOUS IMPROVEMENT LOG", 2)

    add_card(s2, Inches(0.65), Inches(1.52), Inches(5.8), Inches(5.45), stripe_color=OCHRE_GOLD)
    b2l = s2.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.35), Inches(5.05))
    tf2l = b2l.text_frame
    tf2l.word_wrap = True
    p = tf2l.paragraphs[0]
    p.text = "REVIEW 1 & 2 CORRECTIONS & SLIDE FIXES"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = OCHRE_DEEP
    p.space_after = Pt(8)
    fixes_r12 = [
        ("Slide Layout & Overlap Cleanup", "Fixed overlapping titles (Slides 1, 2, 4, 11) and enlarged KPI boxes so '100.0%' fits on 1 line."),
        ("Duplicate KPI & Typo Resolution", "Corrected 'records stock attempts' -> 'records student attempts' and removed duplicate Accuracy card."),
        ("Test Metric Traceability", "Aligned test count to exact executable scope: 7/7 pytest checks + live E2E verification."),
        ("Module-Level FMEA Granularity", "Expanded 5-row FMEA into 14 failure modes mapped across all 9 project modules in Excel."),
        ("Complete Review 3 & 4 Additions", "Added Working GitHub & Live Pages proof, Stakeholder Sheet, Module FMEA & House of Quality (HOQ)."),
    ]
    for title, desc in fixes_r12:
        pt = tf2l.add_paragraph()
        pt.text = f"✔ {title}:"
        pt.font.name = FONT_BODY
        pt.font.bold = True
        pt.font.size = Pt(10.5)
        pt.font.color.rgb = CHARCOAL
        pt.space_before = Pt(5)
        pd = tf2l.add_paragraph()
        pd.text = f"   {desc}"
        pd.font.name = FONT_BODY
        pd.font.size = Pt(9.5)
        pd.font.color.rgb = MUTED_INK

    add_card(s2, Inches(6.7), Inches(1.52), Inches(5.98), Inches(5.45), stripe_color=SAGE_TEAL)
    b2r = s2.shapes.add_textbox(Inches(6.92), Inches(1.72), Inches(5.55), Inches(5.05))
    tf2r = b2r.text_frame
    tf2r.word_wrap = True
    p = tf2r.paragraphs[0]
    p.text = "NEW PRODUCTION FEATURES BUILT (v4.1 → v4.13)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(8)
    upgrades = [
        ("Firebase RTDB + GitHub Pages PWA", "Live cloud-synced website synced 1:1 with Windows Desktop across quizzes, attempts, users & groups."),
        ("Unique Member IDs & Classroom Groups", "Auto STU/TCH/ADM-XXXX IDs; GRP-XXXX groups with QR invite, live chat, polls & in-chat Quiz Launch."),
        ("Optional Timed Quiz Scheduling", "Teachers set optional Go Live At / End At windows (Upcoming / Live / Ended) with auto timer cap."),
        ("Student Scan QR & Role Governance", "Camera/Image/Link QR Scanner for Quizzes & Groups; Cloud Sync Settings locked to Admin only."),
        ("Mobile Web Optimization & Focus Mode", "Responsive 360px/390px mobile UI, bottom-sheet modals, Focus Mode & Question Breakdown Gradebook."),
    ]
    for title, desc in upgrades:
        pt = tf2r.add_paragraph()
        pt.text = f"★ {title}:"
        pt.font.name = FONT_BODY
        pt.font.bold = True
        pt.font.size = Pt(10.5)
        pt.font.color.rgb = SAGE_DEEP
        pt.space_before = Pt(5)
        pd = tf2r.add_paragraph()
        pd.text = f"   {desc}"
        pd.font.name = FONT_BODY
        pd.font.size = Pt(9.5)
        pd.font.color.rgb = CHARCOAL

    # =========================================================================
    # SLIDE 3: Problem Statement & Baseline Understanding
    # =========================================================================
    s3 = new_content_slide("Problem Statement & Baseline Understanding", "REVIEW 1 · PROBLEM DEFINITION & SOLUTION", 3)

    add_card(s3, Inches(0.65), Inches(1.52), Inches(5.8), Inches(5.45), stripe_color=TERRACOTTA)
    b3l = s3.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.35), Inches(5.05))
    tf3l = b3l.text_frame
    tf3l.word_wrap = True
    p = tf3l.paragraphs[0]
    p.text = "TRADITIONAL SYSTEM PAIN POINTS"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = TERRA_DEEP
    p.space_after = Pt(8)
    problems = [
        ("Submission Hangs & Answer Loss", "Network drops freeze Confirm & Submit modals, causing partial or lost student answers."),
        ("Academic Dishonesty", "Unmonitored exam windows allow tab-switching and external answer lookups undetected."),
        ("Manual Faculty Burden", "Teachers waste hours formatting sheets, manually grading, and chasing unscheduled quiz links."),
        ("Siloed Local Storage", "Standalone desktop/offline quizzes fail to sync scores or question banks across devices."),
        ("Poor Mobile Accessibility", "Desktop-only layouts overflow on student smartphones and lack quick QR join flows."),
    ]
    for title, desc in problems:
        pt = tf3l.add_paragraph()
        pt.text = f"• {title}:"
        pt.font.name = FONT_BODY
        pt.font.bold = True
        pt.font.size = Pt(10.8)
        pt.font.color.rgb = CHARCOAL
        pt.space_before = Pt(6)
        pd = tf3l.add_paragraph()
        pd.text = f"  {desc}"
        pd.font.name = FONT_BODY
        pd.font.size = Pt(9.8)
        pd.font.color.rgb = MUTED_INK

    add_card(s3, Inches(6.7), Inches(1.52), Inches(5.98), Inches(5.45), stripe_color=SAGE_TEAL)
    b3r = s3.shapes.add_textbox(Inches(6.92), Inches(1.72), Inches(5.55), Inches(5.05))
    tf3r = b3r.text_frame
    tf3r.word_wrap = True
    p = tf3r.paragraphs[0]
    p.text = "QUIZSPHERE PRO ARCHITECTURAL SOLUTION"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(8)
    solutions = [
        ("Sub-25ms Atomic Auto-Grading", "O(1) answer-key scoring closes Confirm modals cleanly with idempotent submit locking."),
        ("Active Anti-Cheat Proctoring", "Browser visibilitychange & OS FocusOut listeners record infraction tallies in real time."),
        ("AI Quiz Studio & Timed Windows", "Instant MCQ syllabus synthesis plus optional Go-Live / End-At schedule enforcement."),
        ("Offline-First Firebase RTDB Sync", "Automatic cross-device persistence across GitHub Pages Web PWA & Python Desktop App."),
        ("QR Join & Classroom Groups", "Camera/image QR scanner, unique STU/TCH IDs, GRP-XXXX class channels & Focus Mode."),
    ]
    for title, desc in solutions:
        pt = tf3r.add_paragraph()
        pt.text = f"✔ {title}:"
        pt.font.name = FONT_BODY
        pt.font.bold = True
        pt.font.size = Pt(10.8)
        pt.font.color.rgb = SAGE_DEEP
        pt.space_before = Pt(6)
        pd = tf3r.add_paragraph()
        pd.text = f"  {desc}"
        pd.font.name = FONT_BODY
        pd.font.size = Pt(9.8)
        pd.font.color.rgb = CHARCOAL

    # =========================================================================
    # SLIDE 4: Vision, Mission & Quality Objectives O1-O5
    # =========================================================================
    s4 = new_content_slide("Vision, Mission & Measurable Quality Objectives (O1–O5)", "REVIEW 1 · QUALITY CHARTER", 4)

    add_card(s4, Inches(0.65), Inches(1.52), Inches(12.03), Inches(1.48), stripe_color=SAGE_TEAL)
    b4t = s4.shapes.add_textbox(Inches(0.88), Inches(1.68), Inches(11.55), Inches(1.22))
    tf4t = b4t.text_frame
    tf4t.word_wrap = True
    p = tf4t.paragraphs[0]
    p.text = "VISION: An examination ecosystem where zero unrecorded answers, zero grading latency, and zero undetected infractions occur."
    p.font.name = FONT_BODY
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p2 = tf4t.add_paragraph()
    p2.text = "MISSION: Deliver a 1:1 synchronized Web PWA & Desktop platform that records student attempts atomically, monitors exam integrity via active proctoring, auto-grades in <250ms, and enforces strict RBAC traceability."
    p2.font.name = FONT_BODY
    p2.font.size = Pt(10.8)
    p2.font.color.rgb = CHARCOAL
    p2.space_before = Pt(6)

    objs = [
        ("O1", "Zero lost submissions on any student attempt via offline local cache + atomic Firebase RTDB / SQLite flush.", SLATE_BLUE),
        ("O2", "100% transactional atomicity: every submission either saves completely with question breakdown or fails safely.", SAGE_TEAL),
        ("O3", "100% audit traceability: unique STU/TCH/ADM IDs, proctor violations, and activity timestamps logged.", OCHRE_GOLD),
        ("O4", "Automated timestamped database backups stored in backups/ plus RFC-4180 CSV gradebook & roster exports.", OLIVE_GREEN),
        ("O5", "Poka-Yoke validation & scheduled window guards prevent blank inputs, malformed MCQs, and out-of-window joins.", TERRACOTTA),
    ]
    for i, (code, desc, col) in enumerate(objs):
        top_pos = Inches(3.24 + i * 0.75)
        add_card(s4, Inches(0.65), top_pos, Inches(1.15), Inches(0.62), stripe_color=col)
        bl = s4.shapes.add_textbox(Inches(0.65), top_pos + Inches(0.15), Inches(1.15), Inches(0.36))
        p = bl.text_frame.paragraphs[0]
        p.text = code
        p.font.name = FONT_TITLE
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = col
        p.alignment = PP_ALIGN.CENTER

        add_card(s4, Inches(1.95), top_pos, Inches(10.73), Inches(0.62))
        br = s4.shapes.add_textbox(Inches(2.18), top_pos + Inches(0.15), Inches(10.3), Inches(0.36))
        p = br.text_frame.paragraphs[0]
        p.text = desc
        p.font.name = FONT_BODY
        p.font.size = Pt(10.8)
        p.font.color.rgb = CHARCOAL

    # =========================================================================
    # SLIDE 5: Three Quality Ideas & Feature-to-Quality Mapping
    # =========================================================================
    s5 = new_content_slide("Three Quality Ideas & Feature-to-Quality Mapping", "REVIEW 1 · CORE TQM PRINCIPLES", 5)

    add_card(s5, Inches(0.65), Inches(1.52), Inches(5.8), Inches(5.45), stripe_color=SLATE_BLUE)
    bl5 = s5.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.35), Inches(5.05))
    tfl5 = bl5.text_frame
    tfl5.word_wrap = True
    p = tfl5.paragraphs[0]
    p.text = "THREE QUALITY IDEAS BEHIND QUIZSPHERE PRO"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = SLATE_BLUE
    p.space_after = Pt(10)
    q_ideas = [
        ("1. Error Prevention at Source (Poka-Yoke)", "Blank questions, missing answer keys, out-of-range durations, and malformed Join/Group codes are hard-blocked before save."),
        ("2. Controlled Assessment Workflow", "Teacher Authors -> Optional Live/End Window -> Code/QR Issued -> Student Focus Exam -> Atomic Auto-Grade. Steps cannot be bypassed."),
        ("3. Continuous Telemetry & SQC Loop", "Violation counters, gradebook breakdowns, and error logs feed directly into FMEA, Pareto 80/20, and Fishbone audits."),
    ]
    for q_t, q_d in q_ideas:
        pt = tfl5.add_paragraph()
        pt.text = f"• {q_t}:"
        pt.font.name = FONT_BODY
        pt.font.bold = True
        pt.font.size = Pt(11)
        pt.font.color.rgb = CHARCOAL
        pt.space_before = Pt(8)
        pd = tfl5.add_paragraph()
        pd.text = f"  {q_d}"
        pd.font.name = FONT_BODY
        pd.font.size = Pt(10)
        pd.font.color.rgb = MUTED_INK

    add_card(s5, Inches(6.7), Inches(1.52), Inches(5.98), Inches(5.45), stripe_color=SAGE_TEAL)
    br5 = s5.shapes.add_textbox(Inches(6.92), Inches(1.72), Inches(5.55), Inches(5.05))
    tfr5 = br5.text_frame
    tfr5.word_wrap = True
    p = tfr5.paragraphs[0]
    p.text = "FEATURE → TQM QUALITY MECHANISM MAPPING"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(10)
    f_map = [
        ("Poka-Yoke Form & Code Validators", "Error prevention at source (zero un-gradable quizzes)"),
        ("RBAC + STU/TCH/ADM IDs + Admin Cloud Gate", "Strict accountability & access governance"),
        ("Optional liveFrom / liveUntil Time Gate", "Time-window compliance & automatic timer capping"),
        ("Window Visibility / FocusOut Proctor + Focus Mode", "Continuous integrity monitoring & distraction control"),
        ("Offline-First Firebase RTDB + SQLite Backups", "High reliability & cross-device fault tolerance"),
    ]
    for feat, q_idea in f_map:
        pf = tfr5.add_paragraph()
        pf.text = f"▪ {feat}:"
        pf.font.name = FONT_BODY
        pf.font.bold = True
        pf.font.size = Pt(10.5)
        pf.font.color.rgb = TERRA_DEEP
        pf.space_before = Pt(7)
        pq = tfr5.add_paragraph()
        pq.text = f"  → {q_idea}"
        pq.font.name = FONT_BODY
        pq.font.size = Pt(10)
        pq.font.color.rgb = CHARCOAL

    # =========================================================================
    # SLIDE 6: Process Map, Embedded Controls & SIPOC Matrix
    # =========================================================================
    s6 = new_content_slide("Process Map, Embedded Controls & SIPOC Matrix", "REVIEW 1 · PROCESS ENGINEERING", 6)

    p_steps = ["1. Teacher", "2. Author/Schedule", "3. Code / QR / Group", "4. Candidate Scan", "5. Proctored Exam", "6. Grade & Sync"]
    for i, step in enumerate(p_steps):
        s_left = Inches(0.65 + i * 2.02)
        box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, s_left, Inches(1.52), Inches(1.90), Inches(0.55))
        box.adjustments[0] = 0.2
        box.fill.solid()
        box.fill.fore_color.rgb = SAGE_TEAL
        box.line.fill.background()
        p = box.text_frame.paragraphs[0]
        p.text = step
        p.font.name = FONT_BODY
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = WHITE_TXT
        p.alignment = PP_ALIGN.CENTER

    c_boxes = [
        ("On Authoring & Schedule", "4 options + key required; optional liveFrom / liveUntil windows validated.", SLATE_BLUE),
        ("On Code / QR Share", "Uppercase normalized QZ/GRP code; Student Scan QR decodes quiz & group URLs.", SAGE_TEAL),
        ("On Exam Execution", "FocusOut / visibility tracking, Focus Mode, & countdown capped at liveUntil.", TERRACOTTA),
        ("On Grade & Cloud Sync", "Atomic <25ms grading, breakdown modal, & Firebase RTDB 5-node sync.", OCHRE_GOLD),
    ]
    for i, (cn, cd, col) in enumerate(c_boxes):
        c_left = Inches(0.65 + i * 3.05)
        add_card(s6, c_left, Inches(2.26), Inches(2.88), Inches(1.58), stripe_color=col)
        box = s6.shapes.add_textbox(c_left + Inches(0.14), Inches(2.42), Inches(2.60), Inches(1.30))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = cn
        p.font.name = FONT_TITLE
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(4)
        pd = tf.add_paragraph()
        pd.text = cd
        pd.font.name = FONT_BODY
        pd.font.size = Pt(9.5)
        pd.font.color.rgb = CHARCOAL

    add_card(s6, Inches(0.65), Inches(4.02), Inches(12.03), Inches(2.95), stripe_color=SAGE_TEAL)
    bs = s6.shapes.add_textbox(Inches(0.88), Inches(4.18), Inches(11.55), Inches(2.65))
    tfs = bs.text_frame
    tfs.word_wrap = True
    p = tfs.paragraphs[0]
    p.text = "SIPOC MODEL OF THE ASSESSMENT PROCESS"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(6)
    sipoc_text = [
        ("Suppliers (S):", "Faculty / Teachers, AI Syllabus Synthesizer, Classroom Coordinators, Firebase RTDB / SQLite."),
        ("Inputs (I):", "Topic prompts, MCQs + answer keys, optional Go-Live/End-At timestamps, unique STU/TCH IDs, Join/Group QRs."),
        ("Process (P):", "Validate Input -> Publish Code/QR or Group Quiz -> Enforce Schedule -> Monitor Focus -> Grade (<25ms) -> Sync."),
        ("Outputs (O):", "Instant Scorecards, Question-Breakdown Gradebooks, Group Poll Tallies, Proctor Audit Logs, CSVs & Backups."),
        ("Customers (C):", "Students (instant mobile/desktop results), Faculty (zero manual grading), Admins & TQM QA Reviewers."),
    ]
    for lbl, desc in sipoc_text:
        ps = tfs.add_paragraph()
        ps.text = f"{lbl}  {desc}"
        ps.font.name = FONT_BODY
        ps.font.size = Pt(10)
        ps.font.color.rgb = CHARCOAL
        ps.space_before = Pt(3)

    # =========================================================================
    # SLIDE 7: Scope, Unique Member IDs & RBAC
    # =========================================================================
    s7 = new_content_slide("Scope, Unique Member IDs & Role-Based Access Control (RBAC)", "REVIEW 1 · GOVERNANCE & SECURITY BOUNDARIES", 7)

    roles = [
        ("STUDENT / CANDIDATE", "ID Format: STU-XXXX · Candidate Arena", [
            "Join quizzes via 6-char code or Camera/Image Scan QR",
            "Join Classroom Groups (GRP-XXXX) for notices, chat & polls",
            "Enforced schedule windows (Upcoming / Live / Ended) & timer cap",
            "Focus Mode & Active Anti-Cheat tab/window blur detection",
            "Restricted: Examiner Studio, Admin & Cloud Settings hidden"
        ], SLATE_BLUE),
        ("FACULTY / EXAMINER", "ID Format: TCH-XXXX · Examiner Studio", [
            "Create/Edit/Delete quizzes manually or with AI Generator",
            "Set optional Go-Live (liveFrom) & End-At (liveUntil) schedules",
            "Create Classroom Groups, Group QRs & in-chat quick quizzes",
            "Gradebook: Marks, Attempted, Wrong & Question Breakdown",
            "Clean Studio UI: Admin Console & Cloud Settings restricted"
        ], SAGE_TEAL),
        ("ADMINISTRATOR", "ID Format: ADM-XXXX · Platform Control Center", [
            "Exclusive access to Firebase Cloud Settings & Sync Now controls",
            "Global KPIs (users, active quizzes, avg score, proctor flags)",
            "Filterable User Governance roster & candidate drill-down modal",
            "One-click RFC-4180 CSV exports for rosters & audit trails",
            "SQLite database health checks & timestamped DB backups"
        ], TERRACOTTA),
    ]
    for i, (rname, portal, perms, col) in enumerate(roles):
        c_left = Inches(0.65 + i * 4.07)
        add_card(s7, c_left, Inches(1.52), Inches(3.88), Inches(5.45), stripe_color=col)
        box = s7.shapes.add_textbox(c_left + Inches(0.2), Inches(1.72), Inches(3.48), Inches(5.05))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = rname
        p.font.name = FONT_TITLE
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = col
        ps = tf.add_paragraph()
        ps.text = portal
        ps.font.name = FONT_BODY
        ps.font.size = Pt(10)
        ps.font.bold = True
        ps.font.color.rgb = CHARCOAL
        ps.space_after = Pt(10)
        for perm in perms:
            pp = tf.add_paragraph()
            pp.text = f"• {perm}"
            pp.font.name = FONT_BODY
            pp.font.size = Pt(10)
            pp.font.color.rgb = MUTED_INK
            pp.space_before = Pt(6)

    # =========================================================================
    # SLIDE 8: SRS & Measurable CTQ Requirements
    # =========================================================================
    s8 = new_content_slide("Software Requirements Specification (IEEE 830) & CTQ Metrics", "REVIEW 1 · MEASURABLE TARGETS", 8)

    add_card(s8, Inches(0.65), Inches(1.52), Inches(5.8), Inches(5.45), stripe_color=SLATE_BLUE)
    bl8 = s8.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.35), Inches(5.05))
    tfl8 = bl8.text_frame
    tfl8.word_wrap = True
    p = tfl8.paragraphs[0]
    p.text = "FORMAL SRS SPECIFICATION (IEEE 830)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SLATE_BLUE
    p.space_after = Pt(8)
    srs_bullets = [
        ("Standards Traceability", "Documented in docs/SRS.md & docs/SRS_Document.md."),
        ("System Boundaries", "Covers Web PWA (GitHub Pages), FastAPI Server & Desktop GUI."),
        ("Cloud Persistence Layer", "Offline-first Firebase RTDB sync across 5 core data collections."),
        ("Poka-Yoke Input Guards", "Pydantic v2 + UI validators block malformed questions & blank logins."),
        ("Automated Quality Gate", "7/7 core pytest integration checks + E2E live browser tests passing."),
    ]
    for st, sd in srs_bullets:
        pt = tfl8.add_paragraph()
        pt.text = f"• {st}:"
        pt.font.name = FONT_BODY
        pt.font.bold = True
        pt.font.size = Pt(10.5)
        pt.font.color.rgb = CHARCOAL
        pt.space_before = Pt(6)
        pd = tfl8.add_paragraph()
        pd.text = f"  {sd}"
        pd.font.name = FONT_BODY
        pd.font.size = Pt(10)
        pd.font.color.rgb = MUTED_INK

    add_card(s8, Inches(6.7), Inches(1.52), Inches(5.98), Inches(5.45), stripe_color=SAGE_TEAL)
    br8 = s8.shapes.add_textbox(Inches(6.92), Inches(1.72), Inches(5.55), Inches(5.05))
    tfr8 = br8.text_frame
    tfr8.word_wrap = True
    p = tfr8.paragraphs[0]
    p.text = "CRITICAL-TO-QUALITY (CTQ) TARGETS vs ACHIEVED"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(8)
    viva_nums = [
        ("Zero Lost Submissions", "Target: 0 lost  ->  Achieved: 0 (Local cache + RTDB/SQLite)"),
        ("Auto-Grading Latency", "Target: < 250 ms  ->  Achieved: 15–35 ms O(1) lookup"),
        ("Cloud Sync Latency", "Target: < 1000 ms  ->  Achieved: ~390 ms Firebase RTDB"),
        ("Mobile Layout Integrity", "Target: 0 overflow at 360px  ->  Achieved: 0 px horizontal overflow"),
        ("Proctor Event Capture", "Target: 100% tab switches  ->  Achieved: 100% logged per attempt"),
        ("FMEA Post-Mitigation", "Target: All RPN < 50  ->  Achieved: Max 48, Avg 19.4 (-88.6%)"),
    ]
    for need, num in viva_nums:
        pn = tfr8.add_paragraph()
        pn.text = f"✔ {need}:"
        pn.font.name = FONT_BODY
        pn.font.bold = True
        pn.font.size = Pt(10.5)
        pn.font.color.rgb = OCHRE_DEEP
        pn.space_before = Pt(5)
        pnd = tfr8.add_paragraph()
        pnd.text = f"   {num}"
        pnd.font.name = FONT_BODY
        pnd.font.size = Pt(9.5)
        pnd.font.color.rgb = CHARCOAL

    # =========================================================================
    # SLIDE 9: Dual-Platform Modular Architecture & Cloud Sync
    # =========================================================================
    s9 = new_content_slide("Dual-Platform Modular Architecture (Web PWA + Desktop 1:1 Parity)", "REVIEW 2 · SYSTEM DESIGN & CLOUD SYNC", 9)

    add_card(s9, Inches(0.65), Inches(1.52), Inches(12.03), Inches(1.05), stripe_color=TERRACOTTA)
    bgold = s9.shapes.add_textbox(Inches(0.88), Inches(1.66), Inches(11.55), Inches(0.80))
    tfg = bgold.text_frame
    p = tfg.paragraphs[0]
    p.text = "ARCHITECTURAL RULE: Strict separation of Presentation, Service Logic, and Persistence (UI -> Service -> Local DB / Firebase RTDB)"
    p.font.name = FONT_BODY
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = TERRA_DEEP
    p2 = tfg.add_paragraph()
    p2.text = "Every feature behaves identically across GitHub Pages Mobile/Desktop Web PWA (HTML/CSS/JS) and Python CustomTkinter Desktop App."
    p2.font.name = FONT_BODY
    p2.font.size = Pt(10.2)
    p2.font.color.rgb = CHARCOAL
    p2.space_before = Pt(4)

    f_cols = [
        ("WEB PWA (GITHUB PAGES)", SLATE_BLUE, [
            "index.html + sw.js (v17 offline cache)",
            "assets/js/app.js: Arena, Scan QR, Focus Mode",
            "assets/js/examiner.js: Studio, Schedule, Breakdown",
            "assets/js/groups.js: Class Groups, Chat & Polls",
            "assets/js/firebase-config.js: Live 5-node RTDB sync",
            "assets/css/*: Responsive 360px/390px mobile UI"
        ]),
        ("PYTHON DESKTOP & BACKEND", SAGE_TEAL, [
            "desktop_app.py: Native CustomTkinter App",
            "firebase_sync.py: Pure-stdlib RTDB REST client",
            "server.py: FastAPI API, WebSockets & QR endpoint",
            "ai_quiz_generator.py: Curriculum synthesizer",
            "backend/: Decoupled services & SQLite ORM",
            "tqm_sqc_tools.py: SQC charts & DB snapshots"
        ]),
        ("TQM REPORTS & QUALITY DOCS", OCHRE_GOLD, [
            "docs/Stakeholder_Analysis.xlsx (Review 3 & 4)",
            "docs/FMEA_Risk_Analysis.xlsx (Review 3 & 4)",
            "docs/House_of_Quality_HOQ.xlsx (Review 3 & 4)",
            "sqc_charts/: Pareto 80/20 & Fishbone PNGs",
            "backups/: Timestamped SQLite DB snapshots",
            "test_quiz_system.py: 7 automated integration checks"
        ]),
    ]
    for i, (title, col, items) in enumerate(f_cols):
        c_left = Inches(0.65 + i * 4.07)
        add_card(s9, c_left, Inches(2.78), Inches(3.88), Inches(4.19), stripe_color=col)
        box = s9.shapes.add_textbox(c_left + Inches(0.18), Inches(2.98), Inches(3.52), Inches(3.8))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_TITLE
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(8)
        for it in items:
            pi = tf.add_paragraph()
            pi.text = f"• {it}"
            pi.font.name = FONT_BODY
            pi.font.size = Pt(10)
            pi.font.color.rgb = CHARCOAL
            pi.space_before = Pt(5)

    # =========================================================================
    # SLIDE 10: Nine Core System Modules (M1–M9)
    # =========================================================================
    s10 = new_content_slide("Nine Core Functional Modules (Mapped 1:1 to FMEA & Stakeholders)", "REVIEW 2 · COMPLETE SYSTEM CAPABILITIES (v4.13)", 10)

    modules_s10 = [
        ("M1: Identity & Auth", "Student/Faculty/Admin login, RBAC tabs, & unique STU/TCH/ADM-XXXX IDs.", SLATE_BLUE),
        ("M2: Examiner Studio & AI", "Manual MCQ authoring, AI topic synthesis, & Poka-Yoke validation.", SAGE_TEAL),
        ("M3: Timed Quiz Scheduling", "Optional liveFrom / liveUntil windows with Upcoming/Live/Ended badges.", OCHRE_GOLD),
        ("M4: Student Arena & Scan QR", "Quiz search, 6-char Join Code & Camera/Image/Link QR Scanner.", SLATE_BLUE),
        ("M5: Anti-Cheat Proctoring", "FocusOut & visibilitychange listeners plus distraction-free Focus Mode.", TERRACOTTA),
        ("M6: Auto-Grading & Breakdown", "Sub-25ms scoring, Confirm modal fix & Question-by-Question review.", OLIVE_GREEN),
        ("M7: Classroom Groups & Chat", "GRP-XXXX invite codes, Group QR, pinned notices, live polls & quizzes.", SLATE_BLUE),
        ("M8: Firebase Cloud Sync", "Bidirectional RTDB sync across 5 nodes; settings restricted to Admin.", SAGE_TEAL),
        ("M9: Admin & DB Persistence", "Global KPIs, user roster governance, CSV exports & backups/ snapshots.", OCHRE_GOLD),
    ]
    for i, (mtitle, mdesc, col) in enumerate(modules_s10):
        row = i // 3
        col_idx = i % 3
        c_left = Inches(0.65 + col_idx * 4.07)
        c_top = Inches(1.52 + row * 1.85)
        add_card(s10, c_left, c_top, Inches(3.88), Inches(1.68), stripe_color=col)
        box = s10.shapes.add_textbox(c_left + Inches(0.16), c_top + Inches(0.16), Inches(3.55), Inches(1.38))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = mtitle
        p.font.name = FONT_TITLE
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(5)
        pd = tf.add_paragraph()
        pd.text = mdesc
        pd.font.name = FONT_BODY
        pd.font.size = Pt(10)
        pd.font.color.rgb = MUTED_INK

    # =========================================================================
    # SLIDE 11: Hybrid Database Schema, Firebase RTDB & CRUD Alignment
    # =========================================================================
    s11 = new_content_slide("Hybrid Database Schema, Firebase RTDB & CRUD Alignment", "REVIEW 2 · DATA ENGINEERING & ATOMICITY", 11)

    cruds_s11 = [
        ("USERS & MEMBER IDS (users)", SLATE_BLUE, [
            "CREATE: Register with auto STU/TCH/ADM-XXXX ID & role",
            "READ: Auth verify + Admin filterable user governance roster",
            "UPDATE: Sync profile & role changes to Firebase /users node",
            "DELETE: Deactivate test accounts safely without losing history"
        ]),
        ("QUIZZES & SCHEDULING (quizzes)", SAGE_TEAL, [
            "CREATE: Studio / AI Wizard with optional liveFrom & liveUntil",
            "READ: Join Code / Scan QR resolver + Upcoming/Live/Ended check",
            "UPDATE: Edit questions, timer, passing %, or schedule window",
            "DELETE: Clean quiz deletion across local cache, SQLite & RTDB"
        ]),
        ("ATTEMPTS & PROCTORING (attempts)", OCHRE_GOLD, [
            "CREATE: Atomic <25ms submit saving score, attempted & answers_json",
            "READ: Teacher Gradebook Breakdown modal & Leaderboard History",
            "UPDATE: Real-time exam progress autosave prevents mid-test loss",
            "DELETE: Controlled admin cleanup & audit trail retention"
        ]),
        ("GROUPS CHAT & BACKUPS (groups / audit)", TERRACOTTA, [
            "CREATE: GRP-XXXX groups, live chat, polls, backups/ snapshots",
            "READ: Group QR join, pinned notices, RFC-4180 CSV exports",
            "UPDATE: Bidirectional RTDB merge across group_messages node",
            "DELETE: Clean Admin-only Cloud sync reset & rolling backups"
        ]),
    ]
    for i, (title, col, ops) in enumerate(cruds_s11):
        row = i // 2
        col_idx = i % 2
        c_left = Inches(0.65 + col_idx * 6.08)
        c_top = Inches(1.52 + row * 2.80)
        add_card(s11, c_left, c_top, Inches(5.95), Inches(2.60), stripe_color=col)
        box = s11.shapes.add_textbox(c_left + Inches(0.2), c_top + Inches(0.18), Inches(5.55), Inches(2.25))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_TITLE
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(6)
        for op in ops:
            po = tf.add_paragraph()
            po.text = f"• {op}"
            po.font.name = FONT_BODY
            po.font.size = Pt(10)
            po.font.color.rgb = CHARCOAL
            po.space_before = Pt(3)

    # =========================================================================
    # SLIDE 12: End-to-End System Workflow
    # =========================================================================
    s12 = new_content_slide("End-to-End System Workflow (How a Submission Click Travels)", "REVIEW 2 · EXECUTION PIPELINE", 12)

    click_steps = [
        ("1. SCREEN / QR", "Candidate joins via Scan QR or QZ-XXXX, checks schedule window (Live Now), & clicks Confirm & Submit.", SLATE_BLUE),
        ("2. FOCUS & PROCTOR", "proctor_service attaches exact focus-loss / visibilitychange violation count & Focus Mode session status.", TERRACOTTA),
        ("3. VALIDATION", "Poka-Yoke guard enforces submit lock (preventing double clicks) and validates candidate & quiz payload.", OCHRE_GOLD),
        ("4. GRADING (<25ms)", "O(1) deterministic grading evaluates marks scored, attempted count, skipped items & per-question explanations.", SAGE_TEAL),
        ("5. LOCAL PERSISTENCE", "Instant Confirm modal close; atomic commit writes attempt + answers_json to SQLite / localStorage.", OLIVE_GREEN),
        ("6. CLOUD RTDB SYNC", "firebase_sync / firebase-config pushes attempt record to Asia-Southeast1 Firebase RTDB (~390ms).", SLATE_BLUE),
        ("7. GRADEBOOK & SQC", "Teacher Breakdown modal, CSV exports, Pareto 80/20, Fishbone & FMEA telemetry update automatically.", SAGE_DEEP),
    ]
    for i, (lbl, desc, col) in enumerate(click_steps):
        top_pos = Inches(1.52 + i * 0.78)
        add_card(s12, Inches(0.65), top_pos, Inches(2.55), Inches(0.66), stripe_color=col)
        bl = s12.shapes.add_textbox(Inches(0.82), top_pos + Inches(0.16), Inches(2.25), Inches(0.36))
        p = bl.text_frame.paragraphs[0]
        p.text = lbl
        p.font.name = FONT_TITLE
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = col

        add_card(s12, Inches(3.38), top_pos, Inches(9.30), Inches(0.66))
        br = s12.shapes.add_textbox(Inches(3.58), top_pos + Inches(0.16), Inches(8.90), Inches(0.36))
        p = br.text_frame.paragraphs[0]
        p.text = desc
        p.font.name = FONT_BODY
        p.font.size = Pt(10.2)
        p.font.color.rgb = CHARCOAL

    # =========================================================================
    # SLIDE 13: [REVIEW 3 & 4] Working GitHub Repository & Live Deployment
    # =========================================================================
    s13 = new_content_slide("Working GitHub Repository, Live Website & Cloud Infrastructure", "REVIEW 3 & 4 · DELIVERABLE 1 (GITHUB & DEPLOYMENT PROOF)", 13)

    add_card(s13, Inches(0.65), Inches(1.52), Inches(6.28), Inches(5.45), stripe_color=SLATE_BLUE)
    b13l = s13.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.85), Inches(5.05))
    tf13l = b13l.text_frame
    tf13l.word_wrap = True
    p = tf13l.paragraphs[0]
    p.text = "LIVE PRODUCTION ENDPOINTS & REPOSITORY"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SLATE_BLUE
    p.space_after = Pt(10)
    endpoints = [
        ("GitHub Repository (Public)", "https://github.com/Vanshika071417/Online_Quiz_System"),
        ("Live Web App (GitHub Pages)", "https://vanshika071417.github.io/Online_Quiz_System/"),
        ("Firebase Realtime DB", "https://quiz-40602-default-rtdb.asia-southeast1.firebasedatabase.app/"),
        ("Synced RTDB Collections", "/quizzes, /attempts, /users, /groups, /group_messages"),
        ("Release Progression", "v4.8 Schedule -> v4.9 Firebase -> v4.10 QR Scan -> v4.11 Cleanup -> v4.12 Mobile & Focus -> v4.13 UI"),
    ]
    for et, ed in endpoints:
        pe = tf13l.add_paragraph()
        pe.text = f"▸ {et}:"
        pe.font.name = FONT_BODY
        pe.font.bold = True
        pe.font.size = Pt(10.5)
        pe.font.color.rgb = OCHRE_DEEP
        pe.space_before = Pt(6)
        ped = tf13l.add_paragraph()
        ped.text = f"   {ed}"
        ped.font.name = FONT_BODY
        ped.font.size = Pt(9.8)
        ped.font.color.rgb = CHARCOAL

    add_card(s13, Inches(7.13), Inches(1.52), Inches(5.55), Inches(5.45), stripe_color=SAGE_TEAL)
    b13r = s13.shapes.add_textbox(Inches(7.35), Inches(1.72), Inches(5.12), Inches(5.05))
    tf13r = b13r.text_frame
    tf13r.word_wrap = True
    p = tf13r.paragraphs[0]
    p.text = "VERIFIED ARTIFACTS IN REPOSITORY"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(10)
    repo_files = [
        ("Source & Tests", "server.py, desktop_app.py, firebase_sync.py, index.html, assets/js/*, test_quiz_system.py (7/7 passing)"),
        ("Stakeholder Excel Sheet", "docs/Stakeholder_Analysis.xlsx (Register + Power-Interest Chart)"),
        ("Module-Mapped FMEA Excel", "docs/FMEA_Risk_Analysis.xlsx (14 modes, S/O/D formulas, M1–M9 Chart)"),
        ("House of Quality Excel", "docs/House_of_Quality_HOQ.xlsx (10 WHATs × 8 HOWs, Roof, Benchmark)"),
        ("SQC Charts & Presentation", "sqc_charts/{pareto_analysis,ishikawa_fishbone}.png + QuizSphere_Review_Presentation.pptx"),
        ("Browser E2E Verified", "Tested across Desktop 1280px, Mobile Chrome 360×800 & 390×844 (0 errors, 0 overflow)."),
    ]
    for rt, rd in repo_files:
        pr = tf13r.add_paragraph()
        pr.text = f"✔ {rt}:"
        pr.font.name = FONT_BODY
        pr.font.bold = True
        pr.font.size = Pt(10.5)
        pr.font.color.rgb = CHARCOAL
        pr.space_before = Pt(5)
        prd = tf13r.add_paragraph()
        prd.text = f"   {rd}"
        prd.font.name = FONT_BODY
        prd.font.size = Pt(9.5)
        prd.font.color.rgb = MUTED_INK

    # =========================================================================
    # SLIDE 14: [REVIEW 3 & 4] Stakeholder Analysis & Power-Interest Matrix
    # =========================================================================
    s14 = new_content_slide("Stakeholder Analysis & Power-Interest Grid (10 Key Stakeholders)", "REVIEW 3 & 4 · DELIVERABLE 2 (docs/Stakeholder_Analysis.xlsx)", 14)

    quad_data = [
        ("KEEP SATISFIED (2)\nHigh Power · Moderate Interest", "• SH-04 Academic HOD (P:5, I:3)\n• SH-06 IT & Cloud Ops (P:4, I:3)\nStrategy: Compliance KPIs & clean RTDB schemas.", OCHRE_GOLD),
        ("MANAGE CLOSELY (4)\nHigh Power · High Interest", "• SH-02 Faculty / Teachers (P:5, I:5)\n• SH-03 System Admins (P:5, I:5)\n• SH-05 TQM Reviewers (P:5, I:4)\n• SH-08 Batch Coordinators (P:4, I:4)", TERRACOTTA),
        ("MONITOR (2)\nLow/Med Power · Mod Interest", "• SH-09 Parents / Guardians (P:2, I:3)\n• SH-10 QA Auditors (P:3, I:3)\nStrategy: Transparent scorecards & audit trails.", OLIVE_GREEN),
        ("KEEP INFORMED (2)\nModerate Power · High Interest", "• SH-01 Students / Candidates (P:3, I:5)\n• SH-07 Exam Proctors (P:3, I:4)\nStrategy: Scan QR UX, Groups & Proctor alerts.", SLATE_BLUE),
    ]
    for i, (q_title, q_body, col) in enumerate(quad_data):
        row = i // 2
        col_i = i % 2
        q_left = Inches(0.65 + col_i * 3.25)
        q_top = Inches(1.52 + row * 2.78)
        add_card(s14, q_left, q_top, Inches(3.10), Inches(2.60), stripe_color=col)
        box = s14.shapes.add_textbox(q_left + Inches(0.14), q_top + Inches(0.14), Inches(2.82), Inches(2.35))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = q_title
        p.font.name = FONT_TITLE
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(6)
        pb = tf.add_paragraph()
        pb.text = q_body
        pb.font.name = FONT_BODY
        pb.font.size = Pt(9.5)
        pb.font.color.rgb = CHARCOAL
        pb.line_spacing = 1.2

    sh_rows = [
        ("ID", "Stakeholder", "P×I", "Primary Expectation / Modules"),
        ("SH-01", "Students", "15", "Zero answer loss, QR scan, Mobile Focus (M1,M4–M7)"),
        ("SH-02", "Faculty", "25", "AI Studio, Optional Schedule, Breakdown (M1–M3,M6–M7)"),
        ("SH-03", "System Admin", "25", "Admin-only Cloud Sync, Backups, CSVs (M1,M8,M9)"),
        ("SH-04", "Dept HOD", "15", "Integrity metrics & term compliance (M5,M6,M9)"),
        ("SH-05", "TQM Reviewers", "20", "HOQ/FMEA/SQC traceability & live GitHub (All M1–M9)"),
        ("SH-06", "IT / Cloud Ops", "12", "Lightweight RTDB REST sync & PWA cache (M4,M8)"),
        ("SH-07", "Exam Proctors", "12", "Real-time blur violation flags & schedules (M3,M5)"),
        ("SH-08", "Coordinators", "16", "STU/TCH IDs, GRP-XXXX QR, polls (M1,M3,M7)"),
    ]
    tbl_shape = s14.shapes.add_table(len(sh_rows), 4, Inches(7.22), Inches(1.52), Inches(5.46), Inches(5.42))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(0.70)
    tbl.columns[1].width = Inches(1.32)
    tbl.columns[2].width = Inches(0.56)
    tbl.columns[3].width = Inches(2.88)
    for r_i, row_vals in enumerate(sh_rows):
        for c_i, val in enumerate(row_vals):
            is_hdr = (r_i == 0)
            bg = SAGE_TEAL if is_hdr else (CARD_BG if r_i % 2 == 1 else SAND_ALT)
            style_table_cell(
                tbl.cell(r_i, c_i), val,
                font_size=9 if not is_hdr else 9.5,
                bold=is_hdr or (c_i == 0),
                color=WHITE_TXT if is_hdr else CHARCOAL,
                bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 2) else PP_ALIGN.LEFT,
            )

    # =========================================================================
    # SLIDE 15: [REVIEW 3 & 4] Module-Mapped FMEA (M1–M5)
    # =========================================================================
    s15 = new_content_slide("Module-Mapped FMEA Risk Matrix — Modules M1 to M5", "REVIEW 3 & 4 · DELIVERABLE 3 (docs/FMEA_Risk_Analysis.xlsx)", 15)

    fmea_p1 = [
        ("ID", "Module & Process", "Failure Mode", "S", "O", "D", "Init\nRPN", "Mitigation / Poka-Yoke Action", "Rev\nRPN", "Red."),
        ("FM-01", "M1: Auth\nLogin & IDs", "Cross-role access or missing member ID", "8", "4", "5", "160", "RBAC tab gate + auto STU/TCH/ADM-XXXX IDs", "12", "-92.5%"),
        ("FM-02", "M1: Auth\nValidation", "Blank registration fields / casing mismatch", "7", "5", "4", "140", "Trim/blank validator, role guard & error banner", "10", "-92.9%"),
        ("FM-03", "M2: Studio\nQuiz Authoring", "Blank prompt, <4 choices, missing key", "7", "5", "5", "175", "Poka-Yoke check blocks save until valid", "21", "-88.0%"),
        ("FM-04", "M2: Studio\nAI Synthesis", "API timeout returns empty MCQ JSON", "6", "5", "4", "120", "Offline topic synthesizer + schema validator", "20", "-83.3%"),
        ("FM-05", "M3: Schedule\nTime Window", "Early attempt or late post-close entry", "8", "5", "5", "200", "liveFrom/liveUntil badges + timer cap", "12", "-94.0%"),
        ("FM-06", "M4: Arena/QR\nQuiz Join", "Join code typo or broken QR deep-link", "6", "6", "4", "144", "Uppercase normalize + Camera/Image Scan QR", "16", "-88.9%"),
        ("FM-07", "M4: Arena/QR\nMobile View", "Overflow / clipped buttons on 360px phone", "7", "6", "4", "168", "Mobile CSS breakpoints, bottom sheets & Focus", "10", "-94.0%"),
        ("FM-08", "M5: Proctor\nTab Focus", "Undetected tab/window switch cheating", "8", "6", "7", "336", "visibilitychange + FocusOut real-time logs", "48", "-85.7%"),
    ]
    t15_shape = s15.shapes.add_table(len(fmea_p1), 10, Inches(0.65), Inches(1.52), Inches(12.03), Inches(5.45))
    t15 = t15_shape.table
    for ci, w in enumerate([0.68, 1.55, 2.30, 0.42, 0.42, 0.42, 0.72, 3.80, 0.72, 1.00]):
        t15.columns[ci].width = Inches(w)

    for r_i, row_vals in enumerate(fmea_p1):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg = SAGE_TEAL if is_hdr else (CARD_BG if r_i % 2 == 1 else SAND_ALT)
            fg = CHARCOAL
            if is_hdr:
                fg = WHITE_TXT
            elif c_i == 6:
                fg = TERRA_DEEP
            elif c_i in (8, 9):
                fg = SAGE_DEEP
            style_table_cell(
                t15.cell(r_i, c_i), val,
                font_size=9.2 if not is_hdr else 9.5,
                bold=is_hdr or (c_i in (0, 6, 8, 9)),
                color=fg, bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 3, 4, 5, 6, 8, 9) else PP_ALIGN.LEFT,
            )

    # =========================================================================
    # SLIDE 16: [REVIEW 3 & 4] Module FMEA (M6–M9) + RPN Chart
    # =========================================================================
    s16 = new_content_slide("Module-Mapped FMEA (Modules M6–M9) & RPN Reduction Chart", "REVIEW 3 & 4 · PORTFOLIO RPN DROP: 171.1 -> 19.4 (-88.6%)", 16)

    fmea_p2 = [
        ("ID", "Module", "Failure Mode", "Init", "Mitigation / Poka-Yoke Action", "Rev", "Red."),
        ("FM-09", "M6: Grading", "Confirm & Submit modal freeze / duplicate", "96", "O(1) key scoring (~25ms), modal close & lock", "10", "-89.6%"),
        ("FM-10", "M6: Grading", "Wi-Fi drop / crash loses exam progress", "270", "Incremental localStorage + SQLite autosave", "36", "-86.7%"),
        ("FM-11", "M7: Groups", "Wrong student joins / missed group quiz", "140", "GRP-XXXX invite, Group QR & in-chat quiz launch", "15", "-89.3%"),
        ("FM-12", "M8: Firebase", "Stale cache overwrites live Firebase data", "200", "Bidirectional 5-node RTDB merge + Admin lock", "24", "-88.0%"),
        ("FM-13", "M9: Admin/DB", "SQLite write lock or DB file corruption", "150", "ACID commits + automated backups/ snapshots", "30", "-80.0%"),
        ("FM-14", "M9: Admin/DB", "CSV omits question breakdown / UTF-8 bug", "96", "RFC-4180 CSV + Question Breakdown modal", "8", "-91.7%"),
    ]
    t16_shape = s16.shapes.add_table(len(fmea_p2), 7, Inches(0.65), Inches(1.52), Inches(12.03), Inches(2.55))
    t16 = t16_shape.table
    for ci, w in enumerate([0.72, 1.35, 2.75, 0.72, 4.77, 0.72, 1.00]):
        t16.columns[ci].width = Inches(w)
    for r_i, row_vals in enumerate(fmea_p2):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg = SAGE_TEAL if is_hdr else (CARD_BG if r_i % 2 == 1 else SAND_ALT)
            fg = WHITE_TXT if is_hdr else (TERRA_DEEP if c_i == 3 else (SAGE_DEEP if c_i in (5, 6) else CHARCOAL))
            style_table_cell(
                t16.cell(r_i, c_i), val,
                font_size=9.2 if not is_hdr else 9.5,
                bold=is_hdr or (c_i in (0, 3, 5, 6)),
                color=fg, bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 3, 5, 6) else PP_ALIGN.LEFT,
            )

    s16.shapes.add_picture(fmea_chart_path, Inches(0.65), Inches(4.24), width=Inches(7.75), height=Inches(2.86))

    add_card(s16, Inches(8.6), Inches(4.24), Inches(4.08), Inches(2.86), stripe_color=SAGE_TEAL)
    b16r = s16.shapes.add_textbox(Inches(8.8), Inches(4.42), Inches(3.7), Inches(2.5))
    tf16r = b16r.text_frame
    tf16r.word_wrap = True
    p = tf16r.paragraphs[0]
    p.text = "FMEA AUDIT SUMMARY (M1–M9)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(6)
    f_kpis = [
        "• Total Failure Modes Mapped: 14 (9 Modules)",
        "• Avg Initial RPN: 171.1  (Peak: 336 in M5)",
        "• Avg Revised RPN: 19.4  (Peak: 48 in M5)",
        "• Overall Portfolio Risk Drop: -88.6%",
        "• All 14 modes driven below RPN = 50 threshold",
        "• Workbook: docs/FMEA_Risk_Analysis.xlsx",
    ]
    for fk in f_kpis:
        pk = tf16r.add_paragraph()
        pk.text = fk
        pk.font.name = FONT_BODY
        pk.font.size = Pt(10)
        pk.font.color.rgb = CHARCOAL
        pk.space_before = Pt(3)

    # =========================================================================
    # SLIDE 17: [REVIEW 3 & 4] House of Quality (HOQ / QFD) Diagram
    # =========================================================================
    s17 = new_content_slide("House of Quality (HOQ / QFD) — Voice of Customer to Engineering", "REVIEW 3 & 4 · DELIVERABLE 4 (docs/House_of_Quality_HOQ.xlsx)", 17)
    s17.shapes.add_picture(hoq_chart_path, Inches(1.22), Inches(1.42), height=Inches(5.85))

    # =========================================================================
    # SLIDE 18: [REVIEW 3 & 4] HOQ Engineering Priorities & Benchmark
    # =========================================================================
    s18 = new_content_slide("HOQ Technical Priorities, Roof Trade-Offs & Competitive Benchmark", "REVIEW 3 & 4 · QFD ENGINEERING DECISIONS", 18)

    hoq_ranks = [
        ("Rank", "Technical Mechanism (HOW)", "Score", "Rel %", "Target / Achieved"),
        ("#1", "HOW-1: Offline-First Firebase RTDB Sync", "192", "19.4%", "Live ~390ms across 5 nodes"),
        ("#2", "HOW-8: Automated Pytest & Poka-Yoke Checks", "177", "17.9%", "7/7 tests + hard input gates"),
        ("#3", "HOW-7: RBAC, STU/TCH IDs & Admin Cloud Gate", "141", "14.3%", "100% role isolation enforced"),
        ("#4", "HOW-2: O(1) Auto-Grading & Submit Lock", "114", "11.5%", "15–35ms zero-freeze scoring"),
        ("#5", "HOW-3: QR Generator & Camera/Image Scanner", "99", "10.0%", "1-click Quiz & Group QR"),
        ("#6", "HOW-4: Window Focus / Visibility Proctoring", "96", "9.7%", "100% tab switches logged"),
        ("#7", "HOW-5: Optional liveFrom/liveUntil Scheduler", "90", "9.1%", "Upcoming/Live/Ended + cap"),
        ("#8", "HOW-6: Mobile PWA CSS & Focus Mode UI", "80", "8.1%", "0px overflow at 360px/390px"),
    ]
    t18_shape = s18.shapes.add_table(len(hoq_ranks), 5, Inches(0.65), Inches(1.52), Inches(7.75), Inches(5.42))
    t18 = t18_shape.table
    for ci, w in enumerate([0.65, 3.35, 0.72, 0.78, 2.25]):
        t18.columns[ci].width = Inches(w)
    for r_i, row_vals in enumerate(hoq_ranks):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg = SAGE_TEAL if is_hdr else (CARD_BG if r_i % 2 == 1 else SAND_ALT)
            fg = WHITE_TXT if is_hdr else (SAGE_DEEP if c_i == 0 else (TERRA_DEEP if c_i == 2 else CHARCOAL))
            style_table_cell(
                t18.cell(r_i, c_i), val,
                font_size=9.5, bold=is_hdr or (c_i in (0, 2)),
                color=fg, bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 2, 3) else PP_ALIGN.LEFT,
            )

    add_card(s18, Inches(8.6), Inches(1.52), Inches(4.08), Inches(2.58), stripe_color=SLATE_BLUE)
    b18t = s18.shapes.add_textbox(Inches(8.78), Inches(1.68), Inches(3.72), Inches(2.30))
    tf18t = b18t.text_frame
    tf18t.word_wrap = True
    p = tf18t.paragraphs[0]
    p.text = "ROOF SYNERGIES & TRADE-OFFS"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = SLATE_BLUE
    p.space_after = Pt(5)
    for item, col in [
        ("++ Firebase Sync ↔ RBAC IDs: Multi-device login & group chat stay unified.", CHARCOAL),
        ("++ QR Scanner ↔ Mobile PWA: Touch UI powers instant classroom joining.", CHARCOAL),
        ("-  Sync Frequency vs Proctor Focus: Solved via debounced async RTDB saves.", TERRA_DEEP),
    ]:
        pi = tf18t.add_paragraph()
        pi.text = f"• {item}"
        pi.font.name = FONT_BODY
        pi.font.size = Pt(9.5)
        pi.font.color.rgb = col
        pi.space_before = Pt(4)

    add_card(s18, Inches(8.6), Inches(4.28), Inches(4.08), Inches(2.66), stripe_color=SAGE_TEAL)
    b18b = s18.shapes.add_textbox(Inches(8.78), Inches(4.44), Inches(3.72), Inches(2.38))
    tf18b = b18b.text_frame
    tf18b.word_wrap = True
    p = tf18b.paragraphs[0]
    p.text = "COMPETITIVE BENCHMARK (AVG / 5.0)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(6)
    for b_line, b_col in [
        ("★ QuizSphere Pro: 5.00 / 5.00", SAGE_DEEP),
        ("   Only platform with offline cache + Firebase RTDB + Proctoring + Scan QR + Groups + Schedule", MUTED_INK),
        ("◆ Google Forms: 2.80 / 5.00", OCHRE_DEEP),
        ("   Lacks offline exam resilience, Focus proctoring, QR scanner & class groups", MUTED_INK),
        ("▲ Paper Exams: 2.30 / 5.00", TERRA_DEEP),
        ("   Zero auto-grading, manual tabulation & no real-time analytics", MUTED_INK),
    ]:
        pb = tf18b.add_paragraph()
        pb.text = b_line
        pb.font.name = FONT_BODY
        pb.font.size = Pt(9.5 if "5.00" in b_line else 8.8)
        pb.font.bold = ("5.00" in b_line)
        pb.font.color.rgb = b_col
        pb.space_before = Pt(3 if "5.00" in b_line else 1)

    # =========================================================================
    # SLIDE 19: TQM Quality Dashboard, Pareto 80/20 & Fishbone
    # =========================================================================
    s19 = new_content_slide("TQM Quality Dashboard, Pareto 80/20 & Ishikawa Fishbone", "REVIEW 4 · STATISTICAL QUALITY CONTROL (SQC)", 19)

    q_metrics_s19 = [
        ("Grading Accuracy", "100.0%", SAGE_DEEP, SAGE_TEAL),
        ("Average Latency", "24.8 ms", SLATE_BLUE, SLATE_BLUE),
        ("Proctor Violation Rate", "0.4%", OCHRE_DEEP, OCHRE_GOLD),
        ("Portfolio RPN Drop", "-88.6%", TERRA_DEEP, TERRACOTTA),
    ]
    for i, (mname, mval, txt_col, bar_col) in enumerate(q_metrics_s19):
        c_left = Inches(0.65 + i * 3.05)
        add_card(s19, c_left, Inches(1.52), Inches(2.88), Inches(1.18), stripe_color=bar_col)
        box = s19.shapes.add_textbox(c_left + Inches(0.15), Inches(1.66), Inches(2.58), Inches(0.95))
        tf = box.text_frame
        tf.margin_left = tf.margin_right = 0
        p = tf.paragraphs[0]
        p.text = mname
        p.font.name = FONT_BODY
        p.font.size = Pt(10.5)
        p.font.color.rgb = MUTED_INK
        pv = tf.add_paragraph()
        pv.text = mval
        pv.font.name = FONT_TITLE
        pv.font.size = Pt(22)
        pv.font.bold = True
        pv.font.color.rgb = txt_col
        pv.space_before = Pt(3)

    add_card(s19, Inches(0.65), Inches(2.90), Inches(5.88), Inches(4.12), stripe_color=SLATE_BLUE)
    bp_hdr = s19.shapes.add_textbox(Inches(0.85), Inches(3.04), Inches(5.48), Inches(0.30))
    p = bp_hdr.text_frame.paragraphs[0]
    p.text = "PARETO 80/20 ROOT CAUSES (sqc_charts/pareto_analysis.png)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = SLATE_BLUE
    pareto_img = os.path.abspath("sqc_charts/pareto_analysis.png")
    if os.path.exists(pareto_img):
        s19.shapes.add_picture(pareto_img, Inches(0.82), Inches(3.40), width=Inches(5.54), height=Inches(3.46))

    add_card(s19, Inches(6.75), Inches(2.90), Inches(5.93), Inches(4.12), stripe_color=SAGE_TEAL)
    bf_hdr = s19.shapes.add_textbox(Inches(6.95), Inches(3.04), Inches(5.53), Inches(0.30))
    p = bf_hdr.text_frame.paragraphs[0]
    p.text = "ISHIKAWA FISHBONE DIAGRAM (sqc_charts/ishikawa_fishbone.png)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    fish_img = os.path.abspath("sqc_charts/ishikawa_fishbone.png")
    if os.path.exists(fish_img):
        s19.shapes.add_picture(fish_img, Inches(6.92), Inches(3.40), width=Inches(5.59), height=Inches(3.46))

    # =========================================================================
    # SLIDE 20: Working Application Demo Guide
    # =========================================================================
    s20 = new_content_slide("Working Application Demo Guide — Live URLs, Setup & Credentials", "DEMO READINESS · WEB PWA + DESKTOP APP", 20)

    add_card(s20, Inches(0.65), Inches(1.52), Inches(5.8), Inches(5.45), stripe_color=SLATE_BLUE)
    bl20 = s20.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.35), Inches(5.05))
    tfl20 = bl20.text_frame
    tfl20.word_wrap = True
    p = tfl20.paragraphs[0]
    p.text = "LAUNCH CHANNELS & TEST SUITE"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SLATE_BLUE
    p.space_after = Pt(8)
    demo_cmds = [
        ("1. Live Cloud Web PWA (GitHub Pages)", "https://vanshika071417.github.io/Online_Quiz_System/\nWorks directly in Desktop & Mobile Chrome; synced via Firebase RTDB."),
        ("2. Native Windows Desktop App", "py desktop_app.py\nCustomTkinter GUI with 1:1 Web parity & pure-stdlib Firebase sync."),
        ("3. Local FastAPI + WebSocket Server", "py server.py\nRuns SQLite API + WebSockets + /api/quizzes/code/{code}/qr."),
        ("4. Automated Verification Suite", "py -m pytest test_quiz_system.py tests/test_desktop_auth.py -v\nExecutes 7 core integration & auth tests cleanly."),
    ]
    for ct, cd in demo_cmds:
        pc = tfl20.add_paragraph()
        pc.text = f"▶ {ct}:"
        pc.font.name = FONT_BODY
        pc.font.bold = True
        pc.font.size = Pt(10.5)
        pc.font.color.rgb = CHARCOAL
        pc.space_before = Pt(6)
        pcd = tfl20.add_paragraph()
        pcd.text = f"   {cd}"
        pcd.font.name = FONT_BODY
        pcd.font.size = Pt(9.5)
        pcd.font.color.rgb = MUTED_INK

    add_card(s20, Inches(6.7), Inches(1.52), Inches(5.98), Inches(5.45), stripe_color=SAGE_TEAL)
    br20 = s20.shapes.add_textbox(Inches(6.92), Inches(1.72), Inches(5.55), Inches(5.05))
    tfr20 = br20.text_frame
    tfr20.word_wrap = True
    p = tfr20.paragraphs[0]
    p.text = "READY-TO-USE DEMO ACCOUNTS"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(8)
    demo_accs = [
        ("STUDENT (STU-1001)", "student", "student123", "Search quizzes, Scan QR (Quiz & Group), take timed Focus exam, instant scorecard."),
        ("FACULTY (TCH-1001)", "faculty", "faculty123", "Examiner Studio, AI Wizard, optional Go-Live/End-At schedule, Group chat/polls & Gradebook Breakdown."),
        ("ADMIN (ADM-1001)", "admin", "admin123", "Platform Control Center, Firebase Cloud Sync Settings, user governance & CSV exports."),
    ]
    for rh, un, pwd, purp in demo_accs:
        pa = tfr20.add_paragraph()
        pa.text = f"👤 {rh}:"
        pa.font.name = FONT_BODY
        pa.font.bold = True
        pa.font.size = Pt(11)
        pa.font.color.rgb = OCHRE_DEEP
        pa.space_before = Pt(8)
        pad = tfr20.add_paragraph()
        pad.text = f"   Username: {un}  |  Password: {pwd}"
        pad.font.name = FONT_BODY
        pad.font.size = Pt(10.5)
        pad.font.bold = True
        pad.font.color.rgb = CHARCOAL
        pad2 = tfr20.add_paragraph()
        pad2.text = f"   {purp}"
        pad2.font.name = FONT_BODY
        pad2.font.size = Pt(9.5)
        pad2.font.color.rgb = MUTED_INK

    # =========================================================================
    # SLIDE 21: Live Demonstration Walkthroughs
    # =========================================================================
    s21 = new_content_slide("Live Demonstration Walkthroughs (Student · Faculty · Admin)", "LIVE SYSTEM VIVA FLOW", 21)

    flows_s21 = [
        ("STUDENT ARENA & SCAN QR FLOW", SLATE_BLUE, [
            "1. Sign in as student (assigned STU-1001)",
            "2. Search quizzes or click 'Scan QR' (Camera / Image / Link)",
            "3. Join Classroom Group (GRP-XXXX) via Group QR or code",
            "4. Launch live quiz & toggle distraction-free Focus Mode",
            "5. Switch tabs briefly to verify Anti-Cheat violation counter",
            "6. Click Confirm & Submit -> Scorecard & Review in ~25ms"
        ]),
        ("FACULTY STUDIO & SCHEDULE FLOW", SAGE_TEAL, [
            "1. Sign in as faculty (assigned TCH-1001)",
            "2. Create quiz via AI Generator or Manual Studio",
            "3. Set optional Go-Live & End-At schedule window",
            "4. Share scannable QR code or launch directly in Group Chat",
            "5. Open Class Gradebook -> inspect Marks, Attempted & Breakdown modal + export CSV"
        ]),
        ("ADMIN TELEMETRY & CLOUD SYNC", TERRACOTTA, [
            "1. Sign in as admin (assigned ADM-1001)",
            "2. Verify Cloud Sync settings appear ONLY in Admin view",
            "3. Click Sync Now / Test Firebase RTDB connectivity",
            "4. Filter User Roster by Student/Faculty ID & inspect card",
            "5. Export Users & Submissions CSVs & verify backups/"
        ]),
    ]
    for i, (title, col, steps) in enumerate(flows_s21):
        c_left = Inches(0.65 + i * 4.07)
        add_card(s21, c_left, Inches(1.52), Inches(3.88), Inches(5.45), stripe_color=col)
        box = s21.shapes.add_textbox(c_left + Inches(0.2), Inches(1.72), Inches(3.48), Inches(5.05))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_TITLE
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(10)
        for st in steps:
            ps = tf.add_paragraph()
            ps.text = st
            ps.font.name = FONT_BODY
            ps.font.size = Pt(10)
            ps.font.color.rgb = CHARCOAL
            ps.space_before = Pt(7)

    # =========================================================================
    # SLIDE 22: Conclusion & Review 1–4 Checklist
    # =========================================================================
    s22 = new_content_slide("Reviews 1–4 Deliverables Summary & Viva Defense Key Points", "PROJECT COMPLETION SUMMARY", 22)

    add_card(s22, Inches(0.65), Inches(1.52), Inches(5.8), Inches(5.45), stripe_color=SAGE_TEAL)
    bl22 = s22.shapes.add_textbox(Inches(0.88), Inches(1.72), Inches(5.35), Inches(5.05))
    tfl22 = bl22.text_frame
    tfl22.word_wrap = True
    p = tfl22.paragraphs[0]
    p.text = "ALL REVIEW 1–4 DELIVERABLES VERIFIED"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = SAGE_DEEP
    p.space_after = Pt(10)
    checklist = [
        "✔ Review 1 & 2 fixes + v4.13 Cloud, Groups, Schedule & Mobile UI",
        "✔ Working GitHub Repo + Live Pages PWA + Firebase RTDB Sync",
        "✔ Stakeholder Excel Sheet (docs/Stakeholder_Analysis.xlsx)",
        "✔ Module-Mapped FMEA Excel (14 modes, -88.6% RPN reduction)",
        "✔ House of Quality (HOQ) Excel & QFD Priority Matrix",
        "✔ SQC Pareto 80/20 Chart, Fishbone Diagram & PDCA Cycle",
        "✔ 7/7 pytest tests & live mobile/desktop E2E verification",
    ]
    for chk in checklist:
        pc = tfl22.add_paragraph()
        pc.text = chk
        pc.font.name = FONT_BODY
        pc.font.size = Pt(10.5)
        pc.font.color.rgb = CHARCOAL
        pc.space_before = Pt(6)

    add_card(s22, Inches(6.7), Inches(1.52), Inches(5.98), Inches(5.45), stripe_color=OCHRE_GOLD)
    br22 = s22.shapes.add_textbox(Inches(6.92), Inches(1.72), Inches(5.55), Inches(5.05))
    tfr22 = br22.text_frame
    tfr22.word_wrap = True
    p = tfr22.paragraphs[0]
    p.text = "VIVA DEFENSE ONE-LINERS (KEY TAKEAWAYS)"
    p.font.name = FONT_TITLE
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = OCHRE_DEEP
    p.space_after = Pt(12)
    viva_lines = [
        ("Voice of Customer drives code:", "HOQ ranks Firebase Sync (#1) & Poka-Yoke (#2).", SLATE_BLUE),
        ("Errors stopped at the source:", "Poka-Yoke, QR scan & time windows prevent faults.", SAGE_DEEP),
        ("Risks measured by module:", "FMEA reduced RPN from 171.1 to 19.4 (-88.6%).", TERRA_DEEP),
        ("Zero lost answers anywhere:", "Offline cache + SQLite + Firebase RTDB 1:1 parity.", OCHRE_DEEP),
        ("Ready for Questions & Live Demo!", "Presented by Vanshika Malik · BBAT104 TQM.", CHARCOAL),
    ]
    for lead, tail, col in viva_lines:
        pv = tfr22.add_paragraph()
        pv.text = f"• {lead}"
        pv.font.name = FONT_BODY
        pv.font.size = Pt(11.5)
        pv.font.bold = True
        pv.font.color.rgb = col
        pv.space_before = Pt(7)
        pt = tfr22.add_paragraph()
        pt.text = f"  {tail}"
        pt.font.name = FONT_BODY
        pt.font.size = Pt(10)
        pt.font.color.rgb = MUTED_INK

    # Remove old middle slides 1..15 cleanly now that new slides use slide18..slide38 (no partname collision!)
    for rm_idx in range(15, 0, -1):
        delete_slide_by_index(prs, rm_idx)

    # Move preserved original 'Thank you' slide (now at index 1) to the end (index 22 -> Slide 23)
    sldIdLst = prs.slides._sldIdLst
    thank_you_el = list(sldIdLst)[1]
    sldIdLst.remove(thank_you_el)
    sldIdLst.append(thank_you_el)

    out_pptx = os.path.abspath("QuizSphere_Review_Presentation.pptx")
    prs.save(out_pptx)
    print(f"Saved {len(prs.slides)}-slide presentation (earlier theme): {out_pptx}")


if __name__ == "__main__":
    build_review_presentation()
