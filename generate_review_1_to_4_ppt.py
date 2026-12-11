"""
Generate Review 1, 2, 3 & 4 Comprehensive PowerPoint Presentation (.pptx)
and High-DPI Visual Charts (FMEA RPN Chart + House of Quality Diagram)
for Online Quiz System (QuizSphere Pro).

Outputs:
- docs/assets/fmea_rpn_chart.png
- docs/assets/hoq_diagram.png
- QuizSphere_Review_Presentation.pptx (22 widescreen 16:9 slides)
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
    """Render clean high-DPI grouped bar chart for Module Initial vs Revised RPN."""
    W, H = 1520, 560
    img = Image.new("RGB", (W, H), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    f_title = load_font(26, bold=True)
    f_sub = load_font(16, bold=False)
    f_lbl = load_font(15, bold=True)
    f_val = load_font(15, bold=True)
    f_axis = load_font(14, bold=False)

    draw.text((38, 18), "Avg Initial RPN vs. Revised RPN Across Project Modules (M1–M9)", fill=(255, 255, 255), font=f_title)
    draw.text((38, 52), "Portfolio Avg RPN dropped 171.1 -> 19.4 (-88.6%) | Every module reduced below RPN = 50 safe threshold", fill=(148, 163, 184), font=f_sub)

    # Legend (top-right, no overlap with plot)
    draw.rectangle([975, 22, 998, 42], fill=(239, 68, 68))
    draw.text((1006, 20), "Avg Initial RPN", fill=(226, 232, 240), font=f_lbl)
    draw.rectangle([1145, 22, 1168, 42], fill=(16, 185, 129))
    draw.text((1176, 20), "Avg Revised RPN", fill=(226, 232, 240), font=f_lbl)
    draw.line([(1325, 32), (1355, 32)], fill=(245, 158, 11), width=3)
    draw.text((1362, 20), "Action (100)", fill=(245, 158, 11), font=f_axis)
    draw.line([(1325, 56), (1355, 56)], fill=(16, 185, 129), width=3)
    draw.text((1362, 44), "Target (50)", fill=(16, 185, 129), font=f_axis)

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

    # Grid lines
    for tick in [0, 50, 100, 150, 200, 250, 300, 350]:
        y = int(plot_b - (tick / max_rpn) * (plot_b - plot_t))
        col = (51, 65, 85)
        if tick == 100:
            col = (245, 158, 11)
        elif tick == 50:
            col = (16, 185, 129)
        draw.line([(plot_l, y), (plot_r, y)], fill=col, width=2 if tick in (50, 100) else 1)
        draw.text((30, y - 9), str(tick), fill=(203, 213, 225), font=f_axis)
        if tick == 100:
            draw.text((plot_r + 10, y - 9), "Threshold 100", fill=(245, 158, 11), font=f_axis)
        elif tick == 50:
            draw.text((plot_r + 10, y - 9), "Safe Target 50", fill=(16, 185, 129), font=f_axis)

    draw.line([(plot_l, plot_t), (plot_l, plot_b)], fill=(148, 163, 184), width=2)
    draw.line([(plot_l, plot_b), (plot_r, plot_b)], fill=(148, 163, 184), width=2)

    n = len(modules)
    slot_w = (plot_r - plot_l) / n
    bar_w = 40

    for idx, (mlbl, v_init, v_rev) in enumerate(modules):
        cx = plot_l + slot_w * (idx + 0.5)
        h_init = (v_init / max_rpn) * (plot_b - plot_t)
        h_rev = (v_rev / max_rpn) * (plot_b - plot_t)

        x1_l, x1_r = int(cx - bar_w - 4), int(cx - 4)
        y1_t = int(plot_b - h_init)
        draw.rectangle([x1_l, y1_t, x1_r, plot_b], fill=(239, 68, 68))
        lbl_i = f"{v_init:.0f}" if v_init.is_integer() else f"{v_init:.1f}"
        draw.text((x1_l + 4, y1_t - 22), lbl_i, fill=(254, 202, 202), font=f_val)

        x2_l, x2_r = int(cx + 4), int(cx + bar_w + 4)
        y2_t = int(plot_b - h_rev)
        draw.rectangle([x2_l, y2_t, x2_r, plot_b], fill=(16, 185, 129))
        lbl_r = f"{v_rev:.0f}" if v_rev.is_integer() else f"{v_rev:.1f}"
        draw.text((x2_l + 6, y2_t - 22), lbl_r, fill=(167, 243, 208), font=f_val)

        # X label centered under pair
        lines = mlbl.split("\n")
        for li, ln in enumerate(lines):
            bbox = draw.textbbox((0, 0), ln, font=f_lbl)
            tw = bbox[2] - bbox[0]
            draw.text((int(cx - tw / 2), plot_b + 10 + li * 20), ln, fill=(226, 232, 240), font=f_lbl)

    img.save(out_path)
    print(f"Saved chart: {out_path}")


def generate_hoq_diagram(out_path):
    """Render high-DPI House of Quality (QFD) visual diagram including Roof, Matrix, Priorities & Benchmark."""
    W, H = 1760, 960
    img = Image.new("RGB", (W, H), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    f_h1 = load_font(22, bold=True)
    f_bold = load_font(15, bold=True)
    f_reg = load_font(14, bold=False)
    f_sm = load_font(13, bold=True)
    f_xs = load_font(12, bold=False)

    # Geometry constants
    left_w_x0 = 30
    left_w_x1 = 445
    wt_x1 = 505
    n_hows = 8
    col_w = 104
    mat_x0 = wt_x1
    mat_x1 = mat_x0 + n_hows * col_w  # 505 + 832 = 1337
    bench_x0 = mat_x1 + 16
    bench_x1 = 1730

    roof_base_y = 210
    how_hdr_y0 = 210
    how_hdr_y1 = 315
    mat_y0 = how_hdr_y1
    n_whats = 10
    row_h = 44
    mat_y1 = mat_y0 + n_whats * row_h  # 315 + 440 = 755
    bot_y1 = 925

    # Title area top-left
    draw.text((30, 20), "HOUSE OF QUALITY (QFD)", fill=(56, 189, 248), font=f_h1)
    draw.text((30, 52), "Customer WHATs -> Technical HOWs", fill=(203, 213, 225), font=f_bold)
    draw.text((30, 82), "Relationships:  [9] Strong (Green)   [3] Moderate (Blue)   [1] Weak (Amber)", fill=(226, 232, 240), font=f_reg)
    draw.text((30, 108), "Roof Synergies:  ++ Strong Positive   + Positive   - Trade-off", fill=(226, 232, 240), font=f_reg)

    # Draw Roof triangle & lattice cleanly contained inside the roof
    mid_x = (mat_x0 + mat_x1) / 2
    roof_h = 192.0  # apex sits nicely at y=18
    apex_y = roof_base_y - roof_h
    draw.polygon([(mat_x0, roof_base_y), (mid_x, apex_y), (mat_x1, roof_base_y)], fill=(30, 41, 59), outline=(59, 130, 246), width=2)

    # Roof correlation grid centers for (i, j) where 0 <= i < j < 8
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
    # Slope magnitude: vertical rise per unit half-span horizontal distance
    slope = roof_h / ((mat_x1 - mat_x0) / 2.0)
    for k in range(1, n_hows):
        xk = mat_x0 + k * col_w
        # line going up-right from xk meets right edge of roof triangle
        x_end_r = (xk + mat_x1) / 2.0
        y_end_r = roof_base_y - (x_end_r - xk) * slope
        draw.line([(xk, roof_base_y), (x_end_r, y_end_r)], fill=(51, 65, 85), width=1)
        # line going up-left from xk meets left edge of roof triangle
        x_end_l = (mat_x0 + xk) / 2.0
        y_end_l = roof_base_y - (xk - x_end_l) * slope
        draw.line([(xk, roof_base_y), (x_end_l, y_end_l)], fill=(51, 65, 85), width=1)

    for (i, j), sym in corr_pairs.items():
        xi = mat_x0 + (i + 0.5) * col_w
        xj = mat_x0 + (j + 0.5) * col_w
        cx = (xi + xj) / 2.0
        cy = roof_base_y - ((xj - xi) / 2.0) * slope
        col = (16, 185, 129) if sym == "++" else ((56, 189, 248) if sym == "+" else (245, 158, 11))
        draw.ellipse([cx - 12, cy - 10, cx + 12, cy + 10], fill=(15, 23, 42), outline=col, width=2)
        tw = draw.textbbox((0, 0), sym, font=f_sm)[2]
        draw.text((cx - tw / 2, cy - 8), sym, fill=col, font=f_sm)

    # HOW Headers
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
    draw.rectangle([left_w_x0, how_hdr_y0, wt_x1, how_hdr_y1], fill=(30, 58, 138), outline=(71, 85, 105), width=2)
    draw.text((left_w_x0 + 14, how_hdr_y0 + 38), "Customer Requirements (WHATs)", fill=(255, 255, 255), font=f_bold)
    draw.text((left_w_x1 + 14, how_hdr_y0 + 38), "Wt", fill=(255, 255, 255), font=f_bold)

    for j, (hid, hname) in enumerate(hows):
        x0 = mat_x0 + j * col_w
        draw.rectangle([x0, how_hdr_y0, x0 + col_w, how_hdr_y1], fill=(30, 58, 138), outline=(71, 85, 105), width=2)
        draw.text((x0 + 26, how_hdr_y0 + 10), hid, fill=(147, 197, 253), font=f_sm)
        for li, line in enumerate(hname.split("\n")):
            tw = draw.textbbox((0, 0), line, font=f_xs)[2]
            draw.text((x0 + (col_w - tw) / 2, how_hdr_y0 + 34 + li * 20), line, fill=(255, 255, 255), font=f_xs)

    # Competitive benchmark header
    draw.rectangle([bench_x0, how_hdr_y0, bench_x1, how_hdr_y1], fill=(30, 58, 138), outline=(71, 85, 105), width=2)
    draw.text((bench_x0 + 48, how_hdr_y0 + 16), "Competitive Benchmark (1–5)", fill=(255, 255, 255), font=f_bold)
    draw.text((bench_x0 + 22, how_hdr_y0 + 52), "● QuizSphere Pro (5.0)", fill=(16, 185, 129), font=f_sm)
    draw.text((bench_x0 + 185, how_hdr_y0 + 52), "◆ Google Forms (2.8)", fill=(245, 158, 11), font=f_sm)
    draw.text((bench_x0 + 22, how_hdr_y0 + 76), "▲ Paper Exam (2.3)", fill=(239, 68, 68), font=f_sm)

    # Scale markers 1..5 in benchmark box
    for s in range(1, 6):
        sx = int(bench_x0 + 35 + (s - 1) * ((bench_x1 - bench_x0 - 70) / 4.0))
        draw.line([(sx, mat_y0), (sx, mat_y1)], fill=(51, 65, 85), width=1)
        draw.text((sx - 4, mat_y1 + 6), str(s), fill=(148, 163, 184), font=f_xs)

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
        rbg = (22, 32, 50) if i % 2 == 0 else (30, 41, 59)
        draw.rectangle([left_w_x0, y0, left_w_x1, y1], fill=rbg, outline=(51, 65, 85), width=1)
        draw.text((left_w_x0 + 12, y0 + 12), wtxt, fill=(241, 245, 249), font=f_reg)

        draw.rectangle([left_w_x1, y0, wt_x1, y1], fill=rbg, outline=(51, 65, 85), width=1)
        draw.text((left_w_x1 + 24, y0 + 12), str(wt), fill=(56, 189, 248), font=f_bold)

        for j, rv in enumerate(rels):
            x0 = mat_x0 + j * col_w
            draw.rectangle([x0, y0, x0 + col_w, y1], fill=rbg, outline=(51, 65, 85), width=1)
            if rv > 0:
                cx, cy = x0 + col_w / 2, y0 + row_h / 2
                bcol = (16, 185, 129) if rv == 9 else ((59, 130, 246) if rv == 3 else (245, 158, 11))
                draw.ellipse([cx - 14, cy - 13, cx + 14, cy + 13], fill=bcol)
                txt_c = str(rv)
                draw.text((cx - 4, cy - 9), txt_c, fill=(255, 255, 255), font=f_sm)

        # Benchmark plot background row
        draw.rectangle([bench_x0, y0, bench_x1, y1], fill=rbg, outline=(51, 65, 85), width=1)
        cy = y0 + row_h / 2
        for val, arr in [(bq, pts_qs), (bg, pts_gf), (bp, pts_pp)]:
            px = int(bench_x0 + 35 + (val - 1) * ((bench_x1 - bench_x0 - 70) / 4.0))
            arr.append((px, cy))

    # Draw benchmark polylines & markers
    draw.line(pts_pp, fill=(239, 68, 68), width=3)
    draw.line(pts_gf, fill=(245, 158, 11), width=3)
    draw.line(pts_qs, fill=(16, 185, 129), width=4)
    for px, py in pts_pp:
        draw.polygon([(px, py - 7), (px - 7, py + 6), (px + 7, py + 6)], fill=(239, 68, 68))
    for px, py in pts_gf:
        draw.polygon([(px, py - 7), (px + 7, py), (px, py + 7), (px - 7, py)], fill=(245, 158, 11))
    for px, py in pts_qs:
        draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(16, 185, 129), outline=(255, 255, 255), width=1)

    # Bottom Engineering Summary (Raw Score, Rel %, Rank)
    raw_scores = [192, 114, 99, 96, 90, 80, 141, 177]
    rel_pcts = ["19.4%", "11.5%", "10.0%", "9.7%", "9.1%", "8.1%", "14.3%", "17.9%"]
    ranks = ["#1", "#4", "#5", "#6", "#7", "#8", "#3", "#2"]

    bot_rows = [
        ("Raw Importance Score", [str(s) for s in raw_scores], (30, 58, 138), (147, 197, 253)),
        ("Relative Weight %", rel_pcts, (30, 41, 59), (226, 232, 240)),
        ("Priority Rank (1 = Top)", ranks, (15, 23, 42), (16, 185, 129)),
    ]
    for r_i, (r_lbl, r_vals, r_bg, r_fg) in enumerate(bot_rows):
        ry0 = mat_y1 + r_i * 42 + 12
        ry1 = ry0 + 40
        draw.rectangle([left_w_x0, ry0, wt_x1, ry1], fill=r_bg, outline=(71, 85, 105), width=1)
        draw.text((left_w_x0 + 20, ry0 + 10), r_lbl, fill=(255, 255, 255), font=f_bold)
        for j, v in enumerate(r_vals):
            x0 = mat_x0 + j * col_w
            draw.rectangle([x0, ry0, x0 + col_w, ry1], fill=r_bg, outline=(71, 85, 105), width=1)
            tw = draw.textbbox((0, 0), v, font=f_bold)[2]
            draw.text((x0 + (col_w - tw) / 2, ry0 + 10), v, fill=r_fg, font=f_bold)

    img.save(out_path)
    print(f"Saved chart: {out_path}")


def build_review_presentation():
    os.makedirs("docs/assets", exist_ok=True)
    fmea_chart_path = os.path.abspath("docs/assets/fmea_rpn_chart.png")
    hoq_chart_path = os.path.abspath("docs/assets/hoq_diagram.png")
    generate_fmea_rpn_chart(fmea_chart_path)
    generate_hoq_diagram(hoq_chart_path)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    TOTAL_SLIDES = 22

    # Dark Slate Corporate Theme
    BG_COLOR = RGBColor(15, 23, 42)         # #0f172a
    CARD_BG = RGBColor(30, 41, 59)          # #1e293b
    CARD_BORDER = RGBColor(51, 65, 85)      # #334155
    ACCENT_BLUE = RGBColor(59, 130, 246)    # #3b82f6
    ACCENT_GREEN = RGBColor(16, 185, 129)   # #10b981
    ACCENT_AMBER = RGBColor(245, 158, 11)   # #f59e0b
    ACCENT_PURPLE = RGBColor(139, 92, 246)  # #8b5cf6
    ACCENT_CYAN = RGBColor(14, 165, 233)    # #0ea5e9
    ACCENT_RED = RGBColor(239, 68, 68)      # #ef4444
    TEXT_LIGHT = RGBColor(255, 255, 255)
    TEXT_MUTED = RGBColor(203, 213, 225)
    TEXT_DIM = RGBColor(148, 163, 184)

    def apply_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_COLOR
        bg.line.fill.background()
        return bg

    def add_header(slide, title_text, category_text, slide_num):
        # Strictly bounded header (y: 0.30" .. 1.38") so body cards start safely at y >= 1.58"
        sub_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.28), Inches(11.0), Inches(0.3))
        tf_sub = sub_box.text_frame
        tf_sub.margin_top = tf_sub.margin_bottom = tf_sub.margin_left = tf_sub.margin_right = 0
        tf_sub.word_wrap = True
        p_sub = tf_sub.paragraphs[0]
        p_sub.text = category_text.upper()
        p_sub.font.size = Pt(10)
        p_sub.font.bold = True
        p_sub.font.color.rgb = ACCENT_CYAN

        title_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.60), Inches(11.5), Inches(0.68))
        tf = title_box.text_frame
        tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = TEXT_LIGHT

        # Subtle accent rule under header
        rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(1.36), Inches(11.83), Inches(0.025))
        rule.fill.solid()
        rule.fill.fore_color.rgb = CARD_BORDER
        rule.line.fill.background()

        num_box = slide.shapes.add_textbox(Inches(12.0), Inches(0.28), Inches(0.6), Inches(0.32))
        num_box.text_frame.margin_top = num_box.text_frame.margin_left = 0
        p_n = num_box.text_frame.paragraphs[0]
        p_n.text = f"{slide_num}/{TOTAL_SLIDES}"
        p_n.font.size = Pt(10.5)
        p_n.font.bold = True
        p_n.font.color.rgb = TEXT_DIM
        p_n.alignment = PP_ALIGN.RIGHT

    def add_card(slide, left, top, width, height, stripe_color=None, fill_rgb=CARD_BG):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.adjustments[0] = 0.03
        card.fill.solid()
        card.fill.fore_color.rgb = fill_rgb
        card.line.color.rgb = CARD_BORDER
        card.line.width = Pt(1)
        if stripe_color:
            stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.07))
            stripe.fill.solid()
            stripe.fill.fore_color.rgb = stripe_color
            stripe.line.fill.background()
        return card

    def style_table_cell(cell, text, font_size=9.5, bold=False, color=TEXT_LIGHT, bg_color=CARD_BG, align=PP_ALIGN.LEFT):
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
        p.font.size = Pt(font_size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.alignment = align

    # =========================================================================
    # SLIDE 1: Title Slide (Clean non-overlapping spacing)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    apply_background(s1)

    banner = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.85), Inches(5.1), Inches(0.38))
    banner.adjustments[0] = 0.3
    banner.fill.solid()
    banner.fill.fore_color.rgb = ACCENT_BLUE
    banner.line.fill.background()
    p_b = banner.text_frame.paragraphs[0]
    p_b.text = "BBAT104 TQM · REVIEWS 1, 2, 3 & 4 MASTER PRESENTATION"
    p_b.font.size = Pt(10.5)
    p_b.font.bold = True
    p_b.font.color.rgb = TEXT_LIGHT
    p_b.alignment = PP_ALIGN.CENTER

    t_box = s1.shapes.add_textbox(Inches(0.75), Inches(1.42), Inches(11.8), Inches(1.6))
    tf1 = t_box.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "Online Quiz System (QuizSphere Pro)"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_LIGHT

    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Full-Stack Cloud Quiz Platform · Stakeholders, Module-Mapped FMEA & House of Quality (HOQ)"
    p1_sub.font.size = Pt(17)
    p1_sub.font.color.rgb = ACCENT_CYAN
    p1_sub.space_before = Pt(10)

    pres_box = s1.shapes.add_textbox(Inches(0.75), Inches(3.05), Inches(11.8), Inches(0.55))
    pres_tf = pres_box.text_frame
    pres_p = pres_tf.paragraphs[0]
    pres_p.text = "Presenter: Vanshika Malik   |   Release: v4.13 (Web PWA + Desktop 1:1 Parity)   |   Live Firebase RTDB Sync"
    pres_p.font.size = Pt(12)
    pres_p.font.bold = True
    pres_p.font.color.rgb = ACCENT_GREEN

    cards_data_s1 = [
        ("Course & Baseline", "BBAT104: Fundamentals of TQM\nBaseline System 9: Online Quiz\nAssigned Goal: Q20 Quality", ACCENT_BLUE),
        ("Working Repository", "github.com/Vanshika071417/\nOnline_Quiz_System (main)\nLive GitHub Pages PWA", ACCENT_GREEN),
        ("Review 3 & 4 TQM", "Stakeholder Register (10 roles)\nModule FMEA (14 modes, -88.6%)\nHouse of Quality (10×8 QFD)", ACCENT_AMBER),
        ("Core Platforms", "Responsive Mobile Web PWA\nCustomTkinter Desktop App\nFirebase RTDB + SQLite ACID", ACCENT_PURPLE),
    ]
    for i, (head, val, col) in enumerate(cards_data_s1):
        c_left = Inches(0.75 + i * 3.0)
        add_card(s1, c_left, Inches(3.85), Inches(2.83), Inches(2.65), stripe_color=col)
        box = s1.shapes.add_textbox(c_left + Inches(0.18), Inches(4.08), Inches(2.47), Inches(2.2))
        tf = box.text_frame
        tf.word_wrap = True
        ph = tf.paragraphs[0]
        ph.text = head.upper()
        ph.font.size = Pt(10.5)
        ph.font.bold = True
        ph.font.color.rgb = col
        ph.space_after = Pt(10)
        pv = tf.add_paragraph()
        pv.text = val
        pv.font.size = Pt(11.5)
        pv.font.color.rgb = TEXT_LIGHT
        pv.line_spacing = 1.25

    # =========================================================================
    # SLIDE 2: Review 1 & 2 Incorporation & Post-Review Upgrades (Notice Req #1)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_background(s2)
    add_header(s2, "Review 1 & 2 Corrections Incorporated + Platform Upgrades (v4.13)", "NOTICE COMPLIANCE · CONTINUOUS IMPROVEMENT LOG", 2)

    add_card(s2, Inches(0.75), Inches(1.62), Inches(5.7), Inches(5.35), stripe_color=ACCENT_AMBER)
    b2l = s2.shapes.add_textbox(Inches(0.95), Inches(1.82), Inches(5.3), Inches(4.95))
    tf2l = b2l.text_frame
    tf2l.word_wrap = True
    p = tf2l.paragraphs[0]
    p.text = "REVIEW 1 & 2 CORRECTIONS & SLIDE FIXES"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_AMBER
    p.space_after = Pt(8)
    fixes_r12 = [
        ("Slide Layout & Overlap Cleanup", "Fixed overlapping titles (Slides 1, 2, 4, 11) and enlarged KPI boxes so '100.0%' fits cleanly on 1 line."),
        ("Duplicate KPI & Typo Resolution", "Corrected 'records stock attempts' -> 'records student attempts' and removed duplicate Grading Accuracy card."),
        ("Test Metric Traceability", "Updated test reporting to exact executable scope: 7/7 pytest (test_quiz_system.py) + live E2E checks."),
        ("Module-Level FMEA Granularity", "Upgraded 5-row summary FMEA into 14 failure modes mapped across all 9 system modules with Excel formulas."),
        ("Complete Review 3 & 4 Additions", "Added Working GitHub & Live Pages proof, Stakeholder Sheet, Module FMEA Workbook & House of Quality (HOQ)."),
    ]
    for title, desc in fixes_r12:
        pt = tf2l.add_paragraph()
        pt.text = f"✔ {title}:"
        pt.font.bold = True
        pt.font.size = Pt(10.5)
        pt.font.color.rgb = TEXT_LIGHT
        pt.space_before = Pt(5)
        pd = tf2l.add_paragraph()
        pd.text = f"   {desc}"
        pd.font.size = Pt(9.5)
        pd.font.color.rgb = TEXT_MUTED

    add_card(s2, Inches(6.7), Inches(1.62), Inches(5.88), Inches(5.35), stripe_color=ACCENT_GREEN)
    b2r = s2.shapes.add_textbox(Inches(6.9), Inches(1.82), Inches(5.48), Inches(4.95))
    tf2r = b2r.text_frame
    tf2r.word_wrap = True
    p = tf2r.paragraphs[0]
    p.text = "NEW PRODUCTION FEATURES BUILT (v4.1 → v4.13)"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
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
        pt.font.bold = True
        pt.font.size = Pt(10.5)
        pt.font.color.rgb = ACCENT_CYAN
        pt.space_before = Pt(5)
        pd = tf2r.add_paragraph()
        pd.text = f"   {desc}"
        pd.font.size = Pt(9.5)
        pd.font.color.rgb = TEXT_LIGHT

    # =========================================================================
    # SLIDE 3: Problem Statement & Baseline Understanding (Fixed layout)
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    apply_background(s3)
    add_header(s3, "Problem Statement & Baseline Understanding", "REVIEW 1 · PROBLEM DEFINITION & SOLUTION", 3)

    add_card(s3, Inches(0.75), Inches(1.62), Inches(5.7), Inches(5.35), stripe_color=ACCENT_RED)
    b3l = s3.shapes.add_textbox(Inches(0.95), Inches(1.82), Inches(5.3), Inches(4.95))
    tf3l = b3l.text_frame
    tf3l.word_wrap = True
    p = tf3l.paragraphs[0]
    p.text = "TRADITIONAL SYSTEM PAIN POINTS"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_RED
    p.space_after = Pt(10)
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
        pt.font.bold = True
        pt.font.size = Pt(11)
        pt.font.color.rgb = TEXT_LIGHT
        pt.space_before = Pt(6)
        pd = tf3l.add_paragraph()
        pd.text = f"  {desc}"
        pd.font.size = Pt(10)
        pd.font.color.rgb = TEXT_MUTED

    add_card(s3, Inches(6.7), Inches(1.62), Inches(5.88), Inches(5.35), stripe_color=ACCENT_GREEN)
    b3r = s3.shapes.add_textbox(Inches(6.9), Inches(1.82), Inches(5.48), Inches(4.95))
    tf3r = b3r.text_frame
    tf3r.word_wrap = True
    p = tf3r.paragraphs[0]
    p.text = "QUIZSPHERE PRO ARCHITECTURAL SOLUTION"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
    p.space_after = Pt(10)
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
        pt.font.bold = True
        pt.font.size = Pt(11)
        pt.font.color.rgb = ACCENT_GREEN
        pt.space_before = Pt(6)
        pd = tf3r.add_paragraph()
        pd.text = f"  {desc}"
        pd.font.size = Pt(10)
        pd.font.color.rgb = TEXT_LIGHT

    # =========================================================================
    # SLIDE 4: Vision, Mission & Quality Objectives O1-O5 (Fixed typo & contrast)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    apply_background(s4)
    add_header(s4, "Vision, Mission & Measurable Quality Objectives (O1–O5)", "REVIEW 1 · QUALITY CHARTER", 4)

    add_card(s4, Inches(0.75), Inches(1.62), Inches(11.83), Inches(1.48), stripe_color=ACCENT_BLUE)
    b4t = s4.shapes.add_textbox(Inches(0.98), Inches(1.78), Inches(11.35), Inches(1.2))
    tf4t = b4t.text_frame
    tf4t.word_wrap = True
    p = tf4t.paragraphs[0]
    p.text = "VISION: An examination ecosystem where zero unrecorded answers, zero grading latency, and zero undetected infractions occur."
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_CYAN
    p2 = tf4t.add_paragraph()
    p2.text = "MISSION: Deliver a 1:1 synchronized Web PWA & Desktop platform that records student attempts atomically, monitors exam integrity via active proctoring, auto-grades in <250ms, and enforces strict RBAC traceability."
    p2.font.size = Pt(11)
    p2.font.color.rgb = TEXT_LIGHT
    p2.space_before = Pt(6)

    objs = [
        ("O1", "Zero lost submissions on any student attempt via offline local cache + atomic Firebase RTDB / SQLite flush.", ACCENT_BLUE),
        ("O2", "100% transactional atomicity: every submission either saves completely with question breakdown or fails safely.", ACCENT_GREEN),
        ("O3", "100% audit traceability: unique STU/TCH/ADM IDs, proctor violations, and activity timestamps logged.", ACCENT_AMBER),
        ("O4", "Automated timestamped database backups stored in backups/ plus RFC-4180 CSV gradebook & roster exports.", ACCENT_PURPLE),
        ("O5", "Poka-Yoke validation & scheduled window guards prevent blank inputs, malformed MCQs, and out-of-window joins.", ACCENT_CYAN),
    ]
    for i, (code, desc, col) in enumerate(objs):
        top_pos = Inches(3.32 + i * 0.72)
        add_card(s4, Inches(0.75), top_pos, Inches(1.15), Inches(0.60), stripe_color=col)
        bl = s4.shapes.add_textbox(Inches(0.75), top_pos + Inches(0.14), Inches(1.15), Inches(0.38))
        p = bl.text_frame.paragraphs[0]
        p.text = code
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = col
        p.alignment = PP_ALIGN.CENTER

        add_card(s4, Inches(2.05), top_pos, Inches(10.53), Inches(0.60))
        br = s4.shapes.add_textbox(Inches(2.25), top_pos + Inches(0.14), Inches(10.1), Inches(0.38))
        p = br.text_frame.paragraphs[0]
        p.text = desc
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT

    # =========================================================================
    # SLIDE 5: Three Quality Ideas & Feature-to-Quality Mapping (Fixed title spacing)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    apply_background(s5)
    add_header(s5, "Three Quality Ideas & Feature-to-Quality Mapping", "REVIEW 1 · CORE TQM PRINCIPLES", 5)

    add_card(s5, Inches(0.75), Inches(1.62), Inches(5.7), Inches(5.35), stripe_color=ACCENT_BLUE)
    bl5 = s5.shapes.add_textbox(Inches(0.95), Inches(1.82), Inches(5.3), Inches(4.95))
    tfl5 = bl5.text_frame
    tfl5.word_wrap = True
    p = tfl5.paragraphs[0]
    p.text = "THREE QUALITY IDEAS BEHIND QUIZSPHERE PRO"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE
    p.space_after = Pt(10)
    q_ideas = [
        ("1. Error Prevention at Source (Poka-Yoke)", "Blank questions, missing answer keys, out-of-range durations, and malformed Join/Group codes are hard-blocked before save."),
        ("2. Controlled Assessment Workflow", "Teacher Authors -> Optional Live/End Window -> Code/QR Issued -> Student Focus Exam -> Atomic Auto-Grade. Steps cannot be bypassed."),
        ("3. Continuous Telemetry & SQC Loop", "Violation counters, gradebook breakdowns, and error logs feed directly into FMEA, Pareto 80/20, and Fishbone audits."),
    ]
    for q_t, q_d in q_ideas:
        pt = tfl5.add_paragraph()
        pt.text = f"• {q_t}:"
        pt.font.bold = True
        pt.font.size = Pt(11)
        pt.font.color.rgb = TEXT_LIGHT
        pt.space_before = Pt(8)
        pd = tfl5.add_paragraph()
        pd.text = f"  {q_d}"
        pd.font.size = Pt(10)
        pd.font.color.rgb = TEXT_MUTED

    add_card(s5, Inches(6.7), Inches(1.62), Inches(5.88), Inches(5.35), stripe_color=ACCENT_GREEN)
    br5 = s5.shapes.add_textbox(Inches(6.9), Inches(1.82), Inches(5.48), Inches(4.95))
    tfr5 = br5.text_frame
    tfr5.word_wrap = True
    p = tfr5.paragraphs[0]
    p.text = "FEATURE → TQM QUALITY MECHANISM MAPPING"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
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
        pf.font.bold = True
        pf.font.size = Pt(10.5)
        pf.font.color.rgb = ACCENT_AMBER
        pf.space_before = Pt(7)
        pq = tfr5.add_paragraph()
        pq.text = f"  → {q_idea}"
        pq.font.size = Pt(10)
        pq.font.color.rgb = TEXT_LIGHT

    # =========================================================================
    # SLIDE 6: Process Map, Embedded Controls & SIPOC Matrix
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    apply_background(s6)
    add_header(s6, "Process Map, Embedded Controls & SIPOC Matrix", "REVIEW 1 · PROCESS ENGINEERING", 6)

    p_steps = ["1. Teacher", "2. Author/Schedule", "3. Code / QR / Group", "4. Candidate Scan", "5. Proctored Exam", "6. Grade & Sync"]
    for i, step in enumerate(p_steps):
        s_left = Inches(0.75 + i * 1.98)
        box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, s_left, Inches(1.62), Inches(1.86), Inches(0.55))
        box.adjustments[0] = 0.2
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_BG
        box.line.color.rgb = ACCENT_BLUE
        box.line.width = Pt(1.5)
        p = box.text_frame.paragraphs[0]
        p.text = step
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_LIGHT
        p.alignment = PP_ALIGN.CENTER

    c_boxes = [
        ("On Authoring & Schedule", "4 options + key required; optional liveFrom / liveUntil windows validated.", ACCENT_BLUE),
        ("On Code / QR Share", "Uppercase normalized QZ/GRP code; Student Scan QR decodes quiz & group URLs.", ACCENT_GREEN),
        ("On Exam Execution", "FocusOut / visibility tracking, Focus Mode, & countdown capped at liveUntil.", ACCENT_RED),
        ("On Grade & Cloud Sync", "Atomic <25ms grading, breakdown modal, & Firebase RTDB 5-node sync.", ACCENT_PURPLE),
    ]
    for i, (cn, cd, col) in enumerate(c_boxes):
        c_left = Inches(0.75 + i * 3.0)
        add_card(s6, c_left, Inches(2.35), Inches(2.83), Inches(1.55), stripe_color=col)
        box = s6.shapes.add_textbox(c_left + Inches(0.14), Inches(2.5), Inches(2.55), Inches(1.3))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = cn
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(4)
        pd = tf.add_paragraph()
        pd.text = cd
        pd.font.size = Pt(9.5)
        pd.font.color.rgb = TEXT_LIGHT

    add_card(s6, Inches(0.75), Inches(4.1), Inches(11.83), Inches(2.85), stripe_color=ACCENT_CYAN)
    bs = s6.shapes.add_textbox(Inches(0.98), Inches(4.25), Inches(11.35), Inches(2.55))
    tfs = bs.text_frame
    tfs.word_wrap = True
    p = tfs.paragraphs[0]
    p.text = "SIPOC MODEL OF THE ASSESSMENT PROCESS"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_CYAN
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
        ps.font.size = Pt(10)
        ps.font.color.rgb = TEXT_LIGHT
        ps.space_before = Pt(3)

    # =========================================================================
    # SLIDE 7: Scope & Role-Based Access Control (RBAC + Unique IDs)
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    apply_background(s7)
    add_header(s7, "Scope, Unique Member IDs & Role-Based Access Control (RBAC)", "REVIEW 1 · GOVERNANCE & SECURITY BOUNDARIES", 7)

    roles = [
        ("STUDENT / CANDIDATE", "ID Format: STU-XXXX · Candidate Arena", [
            "Join quizzes via 6-char code or Camera/Image Scan QR",
            "Join Classroom Groups (GRP-XXXX) for notices, chat & polls",
            "Enforced schedule windows (Upcoming / Live / Ended) & timer cap",
            "Focus Mode & Active Anti-Cheat tab/window blur detection",
            "Restricted: Examiner Studio, Admin & Cloud Settings hidden"
        ], ACCENT_BLUE),
        ("FACULTY / EXAMINER", "ID Format: TCH-XXXX · Examiner Studio", [
            "Create/Edit/Delete quizzes manually or with AI Generator",
            "Set optional Go-Live (liveFrom) & End-At (liveUntil) schedules",
            "Create Classroom Groups, Group QRs & in-chat quick quizzes",
            "Gradebook: Marks, Attempted, Wrong & Question Breakdown",
            "Clean Studio UI: Admin Console & Cloud Settings restricted"
        ], ACCENT_GREEN),
        ("ADMINISTRATOR", "ID Format: ADM-XXXX · Platform Control Center", [
            "Exclusive access to Firebase Cloud Settings & Sync Now controls",
            "Global KPIs (users, active quizzes, avg score, proctor flags)",
            "Filterable User Governance roster & candidate drill-down modal",
            "One-click RFC-4180 CSV exports for rosters & audit trails",
            "SQLite database health checks & timestamped DB backups"
        ], ACCENT_PURPLE),
    ]
    for i, (rname, portal, perms, col) in enumerate(roles):
        c_left = Inches(0.75 + i * 4.0)
        add_card(s7, c_left, Inches(1.62), Inches(3.83), Inches(5.35), stripe_color=col)
        box = s7.shapes.add_textbox(c_left + Inches(0.2), Inches(1.82), Inches(3.43), Inches(4.95))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = rname
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = col
        ps = tf.add_paragraph()
        ps.text = portal
        ps.font.size = Pt(10)
        ps.font.bold = True
        ps.font.color.rgb = TEXT_LIGHT
        ps.space_after = Pt(10)
        for perm in perms:
            pp = tf.add_paragraph()
            pp.text = f"• {perm}"
            pp.font.size = Pt(10)
            pp.font.color.rgb = TEXT_MUTED
            pp.space_before = Pt(6)

    # =========================================================================
    # SLIDE 8: SRS & Measurable Requirements
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    apply_background(s8)
    add_header(s8, "Software Requirements Specification (IEEE 830) & CTQ Metrics", "REVIEW 1 · MEASURABLE TARGETS", 8)

    add_card(s8, Inches(0.75), Inches(1.62), Inches(5.7), Inches(5.35), stripe_color=ACCENT_BLUE)
    bl8 = s8.shapes.add_textbox(Inches(0.95), Inches(1.82), Inches(5.3), Inches(4.95))
    tfl8 = bl8.text_frame
    tfl8.word_wrap = True
    p = tfl8.paragraphs[0]
    p.text = "FORMAL SRS SPECIFICATION (IEEE 830)"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE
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
        pt.font.bold = True
        pt.font.size = Pt(10.5)
        pt.font.color.rgb = TEXT_LIGHT
        pt.space_before = Pt(6)
        pd = tfl8.add_paragraph()
        pd.text = f"  {sd}"
        pd.font.size = Pt(10)
        pd.font.color.rgb = TEXT_MUTED

    add_card(s8, Inches(6.7), Inches(1.62), Inches(5.88), Inches(5.35), stripe_color=ACCENT_GREEN)
    br8 = s8.shapes.add_textbox(Inches(6.9), Inches(1.82), Inches(5.48), Inches(4.95))
    tfr8 = br8.text_frame
    tfr8.word_wrap = True
    p = tfr8.paragraphs[0]
    p.text = "CRITICAL-TO-QUALITY (CTQ) TARGETS vs ACHIEVED"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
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
        pn.font.bold = True
        pn.font.size = Pt(10.5)
        pn.font.color.rgb = ACCENT_AMBER
        pn.space_before = Pt(5)
        pnd = tfr8.add_paragraph()
        pnd.text = f"   {num}"
        pnd.font.size = Pt(9.5)
        pnd.font.color.rgb = TEXT_LIGHT

    # =========================================================================
    # SLIDE 9: Modular Dual-Platform Architecture & Firebase Cloud Sync
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    apply_background(s9)
    add_header(s9, "Dual-Platform Modular Architecture (Web PWA + Desktop 1:1 Parity)", "REVIEW 2 · SYSTEM DESIGN & CLOUD SYNC", 9)

    add_card(s9, Inches(0.75), Inches(1.62), Inches(11.83), Inches(1.05), stripe_color=ACCENT_RED)
    bgold = s9.shapes.add_textbox(Inches(0.98), Inches(1.75), Inches(11.35), Inches(0.82))
    tfg = bgold.text_frame
    p = tfg.paragraphs[0]
    p.text = "ARCHITECTURAL RULE: Strict separation of Presentation, Service Logic, and Persistence (UI -> Service -> Local DB / Firebase RTDB)"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_RED
    p2 = tfg.add_paragraph()
    p2.text = "Every feature behaves identically across GitHub Pages Mobile/Desktop Web PWA (HTML/CSS/JS) and Python CustomTkinter Desktop App."
    p2.font.size = Pt(10.5)
    p2.font.color.rgb = TEXT_LIGHT
    p2.space_before = Pt(4)

    f_cols = [
        ("WEB PWA (GITHUB PAGES)", ACCENT_BLUE, [
            "index.html + sw.js (v17 offline cache)",
            "assets/js/app.js: Arena, Scan QR, Focus Mode",
            "assets/js/examiner.js: Studio, Schedule, Breakdown",
            "assets/js/groups.js: Class Groups, Chat & Polls",
            "assets/js/firebase-config.js: Live 5-node RTDB sync",
            "assets/css/*: Responsive 360px/390px mobile UI"
        ]),
        ("PYTHON DESKTOP & BACKEND", ACCENT_GREEN, [
            "desktop_app.py: Native CustomTkinter App",
            "firebase_sync.py: Pure-stdlib RTDB REST client",
            "server.py: FastAPI API, WebSockets & QR endpoint",
            "ai_quiz_generator.py: Curriculum synthesizer",
            "backend/: Decoupled services & SQLite ORM",
            "tqm_sqc_tools.py: SQC charts & DB snapshots"
        ]),
        ("TQM REPORTS & QUALITY DOCS", ACCENT_AMBER, [
            "docs/Stakeholder_Analysis.xlsx (Review 3 & 4)",
            "docs/FMEA_Risk_Analysis.xlsx (Review 3 & 4)",
            "docs/House_of_Quality_HOQ.xlsx (Review 3 & 4)",
            "sqc_charts/: Pareto 80/20 & Fishbone PNGs",
            "backups/: Timestamped SQLite DB snapshots",
            "test_quiz_system.py: 7 automated integration checks"
        ]),
    ]
    for i, (title, col, items) in enumerate(f_cols):
        c_left = Inches(0.75 + i * 4.0)
        add_card(s9, c_left, Inches(2.85), Inches(3.83), Inches(4.1), stripe_color=col)
        box = s9.shapes.add_textbox(c_left + Inches(0.18), Inches(3.05), Inches(3.47), Inches(3.75))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(8)
        for it in items:
            pi = tf.add_paragraph()
            pi.text = f"• {it}"
            pi.font.size = Pt(10)
            pi.font.color.rgb = TEXT_LIGHT
            pi.space_before = Pt(5)

    # =========================================================================
    # SLIDE 10: Core 9 System Modules Breakdown (M1–M9 mapped directly to FMEA!)
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    apply_background(s10)
    add_header(s10, "Nine Core Functional Modules (Mapped 1:1 to FMEA & Stakeholders)", "REVIEW 2 · COMPLETE SYSTEM CAPABILITIES (v4.13)", 10)

    modules_s10 = [
        ("M1: Identity & Auth", "Student/Faculty/Admin login, RBAC tabs, & unique STU/TCH/ADM-XXXX IDs.", ACCENT_BLUE),
        ("M2: Examiner Studio & AI", "Manual MCQ authoring, AI topic synthesis, & Poka-Yoke validation.", ACCENT_GREEN),
        ("M3: Timed Quiz Scheduling", "Optional liveFrom / liveUntil windows with Upcoming/Live/Ended badges.", ACCENT_AMBER),
        ("M4: Student Arena & Scan QR", "Quiz search, 6-char Join Code & Camera/Image/Link QR Scanner.", ACCENT_CYAN),
        ("M5: Anti-Cheat Proctoring", "FocusOut & visibilitychange listeners plus distraction-free Focus Mode.", ACCENT_RED),
        ("M6: Auto-Grading & Breakdown", "Sub-25ms scoring, Confirm modal fix & Question-by-Question review.", ACCENT_PURPLE),
        ("M7: Classroom Groups & Chat", "GRP-XXXX invite codes, Group QR, pinned notices, live polls & quizzes.", ACCENT_BLUE),
        ("M8: Firebase Cloud Sync", "Bidirectional RTDB sync across 5 nodes; settings restricted to Admin.", ACCENT_GREEN),
        ("M9: Admin & DB Persistence", "Global KPIs, user roster governance, CSV exports & backups/ snapshots.", ACCENT_AMBER),
    ]
    for i, (mtitle, mdesc, col) in enumerate(modules_s10):
        row = i // 3
        col_idx = i % 3
        c_left = Inches(0.75 + col_idx * 4.0)
        c_top = Inches(1.62 + row * 1.82)
        add_card(s10, c_left, c_top, Inches(3.83), Inches(1.65), stripe_color=col)
        box = s10.shapes.add_textbox(c_left + Inches(0.16), c_top + Inches(0.16), Inches(3.5), Inches(1.35))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = mtitle
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(5)
        pd = tf.add_paragraph()
        pd.text = mdesc
        pd.font.size = Pt(10)
        pd.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 11: Database Schema, Firebase RTDB & CRUD Alignment (Fixed title overlap)
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    apply_background(s11)
    add_header(s11, "Hybrid Database Schema, Firebase RTDB & CRUD Alignment", "REVIEW 2 · DATA ENGINEERING & ATOMICITY", 11)

    cruds_s11 = [
        ("USERS & MEMBER IDS (users)", ACCENT_BLUE, [
            "CREATE: Register with auto STU/TCH/ADM-XXXX ID & role",
            "READ: Auth verify + Admin filterable user governance roster",
            "UPDATE: Sync profile & role changes to Firebase /users node",
            "DELETE: Deactivate test accounts safely without losing history"
        ]),
        ("QUIZZES & SCHEDULING (quizzes)", ACCENT_GREEN, [
            "CREATE: Studio / AI Wizard with optional liveFrom & liveUntil",
            "READ: Join Code / Scan QR resolver + Upcoming/Live/Ended check",
            "UPDATE: Edit questions, timer, passing %, or schedule window",
            "DELETE: Clean quiz deletion across local cache, SQLite & RTDB"
        ]),
        ("ATTEMPTS & PROCTORING (attempts)", ACCENT_AMBER, [
            "CREATE: Atomic <25ms submit saving score, attempted & answers_json",
            "READ: Teacher Gradebook Breakdown modal & Leaderboard History",
            "UPDATE: Real-time exam progress autosave prevents mid-test loss",
            "DELETE: Controlled admin cleanup & audit trail retention"
        ]),
        ("GROUPS CHAT & BACKUPS (groups / audit)", ACCENT_PURPLE, [
            "CREATE: GRP-XXXX groups, live chat, polls, backups/ snapshots",
            "READ: Group QR join, pinned notices, RFC-4180 CSV exports",
            "UPDATE: Bidirectional RTDB merge across group_messages node",
            "DELETE: Clean Admin-only Cloud sync reset & rolling backups"
        ]),
    ]
    for i, (title, col, ops) in enumerate(cruds_s11):
        row = i // 2
        col_idx = i % 2
        c_left = Inches(0.75 + col_idx * 6.0)
        c_top = Inches(1.62 + row * 2.75)
        add_card(s11, c_left, c_top, Inches(5.82), Inches(2.55), stripe_color=col)
        box = s11.shapes.add_textbox(c_left + Inches(0.2), c_top + Inches(0.18), Inches(5.42), Inches(2.2))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(6)
        for op in ops:
            po = tf.add_paragraph()
            po.text = f"• {op}"
            po.font.size = Pt(10)
            po.font.color.rgb = TEXT_LIGHT
            po.space_before = Pt(3)

    # =========================================================================
    # SLIDE 12: End-to-End System Workflow (How a Click Travels)
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    apply_background(s12)
    add_header(s12, "End-to-End System Workflow (How a Submission Click Travels)", "REVIEW 2 · EXECUTION PIPELINE", 12)

    click_steps = [
        ("1. SCREEN / QR", "Candidate joins via Scan QR or QZ-XXXX, checks schedule window (Live Now), & clicks Confirm & Submit.", ACCENT_BLUE),
        ("2. FOCUS & PROCTOR", "proctor_service attaches exact focus-loss / visibilitychange violation count & Focus Mode session status.", ACCENT_RED),
        ("3. VALIDATION", "Poka-Yoke guard enforces submit lock (preventing double clicks) and validates candidate & quiz payload.", ACCENT_AMBER),
        ("4. GRADING (<25ms)", "O(1) deterministic grading evaluates marks scored, attempted count, skipped items & per-question explanations.", ACCENT_GREEN),
        ("5. LOCAL PERSISTENCE", "Instant Confirm modal close; atomic commit writes attempt + answers_json to SQLite / localStorage.", ACCENT_CYAN),
        ("6. CLOUD RTDB SYNC", "firebase_sync / firebase-config pushes attempt record to Asia-Southeast1 Firebase RTDB (~390ms).", ACCENT_PURPLE),
        ("7. GRADEBOOK & SQC", "Teacher Breakdown modal, CSV exports, Pareto 80/20, Fishbone & FMEA telemetry update automatically.", ACCENT_GREEN),
    ]
    for i, (lbl, desc, col) in enumerate(click_steps):
        top_pos = Inches(1.62 + i * 0.76)
        add_card(s12, Inches(0.75), top_pos, Inches(2.5), Inches(0.66), stripe_color=col)
        bl = s12.shapes.add_textbox(Inches(0.9), top_pos + Inches(0.16), Inches(2.2), Inches(0.38))
        p = bl.text_frame.paragraphs[0]
        p.text = lbl
        p.font.size = Pt(10.5)
        p.font.bold = True
        p.font.color.rgb = col

        add_card(s12, Inches(3.4), top_pos, Inches(9.18), Inches(0.66))
        br = s12.shapes.add_textbox(Inches(3.6), top_pos + Inches(0.16), Inches(8.8), Inches(0.38))
        p = br.text_frame.paragraphs[0]
        p.text = desc
        p.font.size = Pt(10.5)
        p.font.color.rgb = TEXT_LIGHT

    # =========================================================================
    # SLIDE 13: [REVIEW 3 & 4] Working GitHub Repository & Live Deployment
    # =========================================================================
    s13 = prs.slides.add_slide(blank_layout)
    apply_background(s13)
    add_header(s13, "Working GitHub Repository, Live Website & Cloud Infrastructure", "REVIEW 3 & 4 · DELIVERABLE 1 (GITHUB & DEPLOYMENT PROOF)", 13)

    add_card(s13, Inches(0.75), Inches(1.62), Inches(6.25), Inches(5.35), stripe_color=ACCENT_BLUE)
    b13l = s13.shapes.add_textbox(Inches(0.98), Inches(1.82), Inches(5.8), Inches(4.95))
    tf13l = b13l.text_frame
    tf13l.word_wrap = True
    p = tf13l.paragraphs[0]
    p.text = "LIVE PRODUCTION ENDPOINTS & REPOSITORY"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE
    p.space_after = Pt(10)
    endpoints = [
        ("GitHub Repository (Public)", "https://github.com/Vanshika071417/Online_Quiz_System"),
        ("Live Web App (GitHub Pages)", "https://vanshika071417.github.io/Online_Quiz_System/"),
        ("Firebase Realtime DB", "https://quiz-40602-default-rtdb.asia-southeast1.firebasedatabase.app/"),
        ("Synced RTDB Collections", "/quizzes, /attempts, /users, /groups, /group_messages"),
        ("Release Progression", "v4.8 Timed Schedule -> v4.9 Firebase -> v4.10 QR Scan -> v4.11 Role Cleanup -> v4.12 Mobile & Focus -> v4.13 UI Polish"),
    ]
    for et, ed in endpoints:
        pe = tf13l.add_paragraph()
        pe.text = f"▸ {et}:"
        pe.font.bold = True
        pe.font.size = Pt(10.5)
        pe.font.color.rgb = ACCENT_AMBER
        pe.space_before = Pt(6)
        ped = tf13l.add_paragraph()
        ped.text = f"   {ed}"
        ped.font.size = Pt(9.8)
        ped.font.color.rgb = TEXT_LIGHT

    add_card(s13, Inches(7.2), Inches(1.62), Inches(5.38), Inches(5.35), stripe_color=ACCENT_GREEN)
    b13r = s13.shapes.add_textbox(Inches(7.42), Inches(1.82), Inches(4.95), Inches(4.95))
    tf13r = b13r.text_frame
    tf13r.word_wrap = True
    p = tf13r.paragraphs[0]
    p.text = "VERIFIED ARTIFACTS IN REPOSITORY"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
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
        pr.font.bold = True
        pr.font.size = Pt(10.5)
        pr.font.color.rgb = TEXT_LIGHT
        pr.space_before = Pt(5)
        prd = tf13r.add_paragraph()
        prd.text = f"   {rd}"
        prd.font.size = Pt(9.5)
        prd.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 14: [REVIEW 3 & 4] Stakeholder Analysis & Power-Interest Matrix
    # =========================================================================
    s14 = prs.slides.add_slide(blank_layout)
    apply_background(s14)
    add_header(s14, "Stakeholder Analysis & Power-Interest Grid (10 Key Stakeholders)", "REVIEW 3 & 4 · DELIVERABLE 2 (docs/Stakeholder_Analysis.xlsx)", 14)

    # Left: 2x2 Power-Interest Quadrant Matrix
    quad_data = [
        ("KEEP SATISFIED (2)\nHigh Power · Moderate Interest", "• SH-04 Academic HOD (P:5, I:3)\n• SH-06 IT & Cloud Ops (P:4, I:3)\nStrategy: Compliance KPIs & clean RTDB schemas.", ACCENT_AMBER),
        ("MANAGE CLOSELY (4)\nHigh Power · High Interest", "• SH-02 Faculty / Teachers (P:5, I:5)\n• SH-03 System Admins (P:5, I:5)\n• SH-05 TQM Reviewers (P:5, I:4)\n• SH-08 Batch Coordinators (P:4, I:4)", ACCENT_RED),
        ("MONITOR (2)\nLow/Med Power · Mod Interest", "• SH-09 Parents / Guardians (P:2, I:3)\n• SH-10 QA Auditors (P:3, I:3)\nStrategy: Transparent scorecards & audit trails.", ACCENT_GREEN),
        ("KEEP INFORMED (2)\nModerate Power · High Interest", "• SH-01 Students / Candidates (P:3, I:5)\n• SH-07 Exam Proctors (P:3, I:4)\nStrategy: Scan QR UX, Groups & Proctor alerts.", ACCENT_BLUE),
    ]
    for i, (q_title, q_body, col) in enumerate(quad_data):
        row = i // 2
        col_i = i % 2
        q_left = Inches(0.75 + col_i * 3.22)
        q_top = Inches(1.62 + row * 2.72)
        add_card(s14, q_left, q_top, Inches(3.08), Inches(2.55), stripe_color=col)
        box = s14.shapes.add_textbox(q_left + Inches(0.14), q_top + Inches(0.14), Inches(2.8), Inches(2.3))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = q_title
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(6)
        pb = tf.add_paragraph()
        pb.text = q_body
        pb.font.size = Pt(9.5)
        pb.font.color.rgb = TEXT_LIGHT
        pb.line_spacing = 1.2

    # Right: Compact Stakeholder CTQ Table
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
    tbl_shape = s14.shapes.add_table(len(sh_rows), 4, Inches(7.25), Inches(1.62), Inches(5.33), Inches(5.3))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(0.68)
    tbl.columns[1].width = Inches(1.30)
    tbl.columns[2].width = Inches(0.55)
    tbl.columns[3].width = Inches(2.80)
    for r_i, row_vals in enumerate(sh_rows):
        for c_i, val in enumerate(row_vals):
            is_hdr = (r_i == 0)
            bg = RGBColor(30, 58, 138) if is_hdr else (CARD_BG if r_i % 2 == 1 else RGBColor(22, 32, 50))
            style_table_cell(
                tbl.cell(r_i, c_i), val,
                font_size=9 if not is_hdr else 9.5,
                bold=is_hdr or (c_i == 0),
                color=ACCENT_CYAN if is_hdr else TEXT_LIGHT,
                bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 2) else PP_ALIGN.LEFT,
            )

    # =========================================================================
    # SLIDE 15: [REVIEW 3 & 4] Module-Mapped FMEA (Part 1: Modules M1–M5)
    # =========================================================================
    s15 = prs.slides.add_slide(blank_layout)
    apply_background(s15)
    add_header(s15, "Module-Mapped FMEA Risk Matrix — Modules M1 to M5", "REVIEW 3 & 4 · DELIVERABLE 3 (docs/FMEA_Risk_Analysis.xlsx)", 15)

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
    t15_shape = s15.shapes.add_table(len(fmea_p1), 10, Inches(0.6), Inches(1.62), Inches(12.13), Inches(5.35))
    t15 = t15_shape.table
    col_ws15 = [0.68, 1.55, 2.35, 0.42, 0.42, 0.42, 0.72, 3.85, 0.72, 1.00]
    for ci, w in enumerate(col_ws15):
        t15.columns[ci].width = Inches(w)

    for r_i, row_vals in enumerate(fmea_p1):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg = RGBColor(30, 58, 138) if is_hdr else (CARD_BG if r_i % 2 == 1 else RGBColor(22, 32, 50))
            fg = TEXT_LIGHT
            if is_hdr:
                fg = ACCENT_CYAN
            elif c_i == 6:
                fg = ACCENT_RED if int(val) >= 200 else ACCENT_AMBER
            elif c_i in (8, 9):
                fg = ACCENT_GREEN
            style_table_cell(
                t15.cell(r_i, c_i), val,
                font_size=9.2 if not is_hdr else 9.5,
                bold=is_hdr or (c_i in (0, 6, 8, 9)),
                color=fg, bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 3, 4, 5, 6, 8, 9) else PP_ALIGN.LEFT,
            )

    # =========================================================================
    # SLIDE 16: [REVIEW 3 & 4] Module FMEA (M6–M9) + RPN Reduction Chart
    # =========================================================================
    s16 = prs.slides.add_slide(blank_layout)
    apply_background(s16)
    add_header(s16, "Module-Mapped FMEA (Modules M6–M9) & RPN Reduction Chart", "REVIEW 3 & 4 · PORTFOLIO RPN DROP: 171.1 -> 19.4 (-88.6%)", 16)

    fmea_p2 = [
        ("ID", "Module", "Failure Mode", "Init", "Mitigation / Poka-Yoke Action", "Rev", "Red."),
        ("FM-09", "M6: Grading", "Confirm & Submit modal freeze / duplicate", "96", "O(1) key scoring (~25ms), modal close & lock", "10", "-89.6%"),
        ("FM-10", "M6: Grading", "Wi-Fi drop / crash loses exam progress", "270", "Incremental localStorage + SQLite autosave", "36", "-86.7%"),
        ("FM-11", "M7: Groups", "Wrong student joins / missed group quiz", "140", "GRP-XXXX invite, Group QR & in-chat quiz launch", "15", "-89.3%"),
        ("FM-12", "M8: Firebase", "Stale cache overwrites live Firebase data", "200", "Bidirectional 5-node RTDB merge + Admin lock", "24", "-88.0%"),
        ("FM-13", "M9: Admin/DB", "SQLite write lock or DB file corruption", "150", "ACID commits + automated backups/ snapshots", "30", "-80.0%"),
        ("FM-14", "M9: Admin/DB", "CSV omits question breakdown / UTF-8 bug", "96", "RFC-4180 CSV + Question Breakdown modal", "8", "-91.7%"),
    ]
    t16_shape = s16.shapes.add_table(len(fmea_p2), 7, Inches(0.65), Inches(1.62), Inches(12.03), Inches(2.55))
    t16 = t16_shape.table
    col_ws16 = [0.72, 1.35, 2.75, 0.72, 4.77, 0.72, 1.00]
    for ci, w in enumerate(col_ws16):
        t16.columns[ci].width = Inches(w)
    for r_i, row_vals in enumerate(fmea_p2):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg = RGBColor(30, 58, 138) if is_hdr else (CARD_BG if r_i % 2 == 1 else RGBColor(22, 32, 50))
            fg = ACCENT_CYAN if is_hdr else (ACCENT_AMBER if c_i == 3 else (ACCENT_GREEN if c_i in (5, 6) else TEXT_LIGHT))
            style_table_cell(
                t16.cell(r_i, c_i), val,
                font_size=9.2 if not is_hdr else 9.5,
                bold=is_hdr or (c_i in (0, 3, 5, 6)),
                color=fg, bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 3, 5, 6) else PP_ALIGN.LEFT,
            )

    # Bottom left: Embedded High-DPI RPN Chart; Bottom right: Portfolio KPI Card
    s16.shapes.add_picture(fmea_chart_path, Inches(0.65), Inches(4.28), width=Inches(7.75), height=Inches(2.85))

    add_card(s16, Inches(8.6), Inches(4.28), Inches(4.08), Inches(2.85), stripe_color=ACCENT_GREEN)
    b16r = s16.shapes.add_textbox(Inches(8.8), Inches(4.46), Inches(3.7), Inches(2.5))
    tf16r = b16r.text_frame
    tf16r.word_wrap = True
    p = tf16r.paragraphs[0]
    p.text = "FMEA AUDIT SUMMARY (M1–M9)"
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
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
        pk.font.size = Pt(10)
        pk.font.color.rgb = TEXT_LIGHT
        pk.space_before = Pt(3)

    # =========================================================================
    # SLIDE 17: [REVIEW 3 & 4] House of Quality (HOQ / QFD) Full Diagram
    # =========================================================================
    s17 = prs.slides.add_slide(blank_layout)
    apply_background(s17)
    add_header(s17, "House of Quality (HOQ / QFD) — Voice of Customer to Engineering", "REVIEW 3 & 4 · DELIVERABLE 4 (docs/House_of_Quality_HOQ.xlsx)", 17)

    # Place crisp high-DPI HOQ diagram cleanly centered inside slide bounds
    s17.shapes.add_picture(hoq_chart_path, Inches(1.30), Inches(1.52), height=Inches(5.78))

    # =========================================================================
    # SLIDE 18: [REVIEW 3 & 4] HOQ Engineering Priorities, Trade-Offs & Benchmark
    # =========================================================================
    s18 = prs.slides.add_slide(blank_layout)
    apply_background(s18)
    add_header(s18, "HOQ Technical Priorities, Roof Trade-Offs & Competitive Benchmark", "REVIEW 3 & 4 · QFD ENGINEERING DECISIONS", 18)

    # Left: Ranked Engineering Priorities Table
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
    t18_shape = s18.shapes.add_table(len(hoq_ranks), 5, Inches(0.65), Inches(1.62), Inches(7.75), Inches(5.35))
    t18 = t18_shape.table
    for ci, w in enumerate([0.65, 3.35, 0.72, 0.78, 2.25]):
        t18.columns[ci].width = Inches(w)
    for r_i, row_vals in enumerate(hoq_ranks):
        is_hdr = (r_i == 0)
        for c_i, val in enumerate(row_vals):
            bg = RGBColor(30, 58, 138) if is_hdr else (CARD_BG if r_i % 2 == 1 else RGBColor(22, 32, 50))
            fg = ACCENT_CYAN if is_hdr else (ACCENT_GREEN if c_i == 0 else (ACCENT_AMBER if c_i == 2 else TEXT_LIGHT))
            style_table_cell(
                t18.cell(r_i, c_i), val,
                font_size=9.5, bold=is_hdr or (c_i in (0, 2)),
                color=fg, bg_color=bg,
                align=PP_ALIGN.CENTER if c_i in (0, 2, 3) else PP_ALIGN.LEFT,
            )

    # Right Top: Roof Synergies & Trade-Offs
    add_card(s18, Inches(8.6), Inches(1.62), Inches(3.98), Inches(2.55), stripe_color=ACCENT_BLUE)
    b18t = s18.shapes.add_textbox(Inches(8.78), Inches(1.78), Inches(3.62), Inches(2.28))
    tf18t = b18t.text_frame
    tf18t.word_wrap = True
    p = tf18t.paragraphs[0]
    p.text = "ROOF SYNERGIES & TRADE-OFFS"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE
    p.space_after = Pt(5)
    for item, col in [
        ("++ Firebase Sync ↔ RBAC IDs: Multi-device login & group chat stay unified.", TEXT_LIGHT),
        ("++ QR Scanner ↔ Mobile PWA: Touch UI powers instant classroom joining.", TEXT_LIGHT),
        ("-  Sync Frequency vs Proctor Focus: Solved via debounced async RTDB saves.", ACCENT_AMBER),
    ]:
        pi = tf18t.add_paragraph()
        pi.text = f"• {item}"
        pi.font.size = Pt(9.5)
        pi.font.color.rgb = col
        pi.space_before = Pt(4)

    # Right Bottom: Competitive Benchmark
    add_card(s18, Inches(8.6), Inches(4.35), Inches(3.98), Inches(2.62), stripe_color=ACCENT_GREEN)
    b18b = s18.shapes.add_textbox(Inches(8.78), Inches(4.50), Inches(3.62), Inches(2.35))
    tf18b = b18b.text_frame
    tf18b.word_wrap = True
    p = tf18b.paragraphs[0]
    p.text = "COMPETITIVE BENCHMARK (AVG / 5.0)"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
    p.space_after = Pt(6)
    for b_line, b_col in [
        ("★ QuizSphere Pro: 5.00 / 5.00", ACCENT_GREEN),
        ("   Only solution with offline cache + Firebase RTDB + Proctoring + Scan QR + Groups + Schedule", TEXT_MUTED),
        ("◆ Google Forms: 2.80 / 5.00", ACCENT_AMBER),
        ("   Lacks offline exam resilience, Focus proctoring, QR scanner & class groups", TEXT_MUTED),
        ("▲ Paper Exams: 2.30 / 5.00", ACCENT_RED),
        ("   Zero auto-grading, manual tabulation & no real-time analytics", TEXT_MUTED),
    ]:
        pb = tf18b.add_paragraph()
        pb.text = b_line
        pb.font.size = Pt(9.5 if "5.00" in b_line else 8.8)
        pb.font.bold = ("5.00" in b_line)
        pb.font.color.rgb = b_col
        pb.space_before = Pt(3 if "5.00" in b_line else 1)

    # =========================================================================
    # SLIDE 19: TQM Quality Dashboard, Pareto 80/20 & Fishbone (Fixed duplicate KPI & wrap!)
    # =========================================================================
    s19 = prs.slides.add_slide(blank_layout)
    apply_background(s19)
    add_header(s19, "TQM Quality Dashboard, Pareto 80/20 & Ishikawa Fishbone", "REVIEW 4 · STATISTICAL QUALITY CONTROL (SQC)", 19)

    q_metrics_s19 = [
        ("Grading Accuracy", "100.0%", ACCENT_GREEN),
        ("Average Latency", "24.8 ms", ACCENT_BLUE),
        ("Proctor Violation Rate", "0.4%", ACCENT_AMBER),
        ("Portfolio RPN Drop", "-88.6%", ACCENT_CYAN),
    ]
    for i, (mname, mval, col) in enumerate(q_metrics_s19):
        c_left = Inches(0.75 + i * 3.0)
        add_card(s19, c_left, Inches(1.62), Inches(2.83), Inches(1.18), stripe_color=col)
        box = s19.shapes.add_textbox(c_left + Inches(0.15), Inches(1.75), Inches(2.53), Inches(0.95))
        tf = box.text_frame
        tf.margin_left = tf.margin_right = 0
        p = tf.paragraphs[0]
        p.text = mname
        p.font.size = Pt(10.5)
        p.font.color.rgb = TEXT_MUTED
        pv = tf.add_paragraph()
        pv.text = mval
        pv.font.size = Pt(22)
        pv.font.bold = True
        pv.font.color.rgb = col
        pv.space_before = Pt(3)

    # Bottom Left: Embed actual Pareto Chart image + callout
    add_card(s19, Inches(0.75), Inches(3.0), Inches(5.78), Inches(4.02), stripe_color=ACCENT_BLUE)
    bp_hdr = s19.shapes.add_textbox(Inches(0.95), Inches(3.12), Inches(5.38), Inches(0.32))
    p = bp_hdr.text_frame.paragraphs[0]
    p.text = "PARETO 80/20 ROOT CAUSES (sqc_charts/pareto_analysis.png)"
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE
    pareto_img = os.path.abspath("sqc_charts/pareto_analysis.png")
    if os.path.exists(pareto_img):
        s19.shapes.add_picture(pareto_img, Inches(0.92), Inches(3.48), width=Inches(5.44), height=Inches(3.40))

    # Bottom Right: Embed actual Ishikawa Fishbone image + callout
    add_card(s19, Inches(6.75), Inches(3.0), Inches(5.83), Inches(4.02), stripe_color=ACCENT_PURPLE)
    bf_hdr = s19.shapes.add_textbox(Inches(6.95), Inches(3.12), Inches(5.43), Inches(0.32))
    p = bf_hdr.text_frame.paragraphs[0]
    p.text = "ISHIKAWA FISHBONE DIAGRAM (sqc_charts/ishikawa_fishbone.png)"
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = ACCENT_PURPLE
    fish_img = os.path.abspath("sqc_charts/ishikawa_fishbone.png")
    if os.path.exists(fish_img):
        s19.shapes.add_picture(fish_img, Inches(6.92), Inches(3.48), width=Inches(5.49), height=Inches(3.40))

    # =========================================================================
    # SLIDE 20: Working Application Demo Guide — Setup & Credentials
    # =========================================================================
    s20 = prs.slides.add_slide(blank_layout)
    apply_background(s20)
    add_header(s20, "Working Application Demo Guide — Live URLs, Setup & Credentials", "DEMO READINESS · WEB PWA + DESKTOP APP", 20)

    add_card(s20, Inches(0.75), Inches(1.62), Inches(5.7), Inches(5.35), stripe_color=ACCENT_BLUE)
    bl20 = s20.shapes.add_textbox(Inches(0.95), Inches(1.82), Inches(5.3), Inches(4.95))
    tfl20 = bl20.text_frame
    tfl20.word_wrap = True
    p = tfl20.paragraphs[0]
    p.text = "LAUNCH CHANNELS & TEST SUITE"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE
    p.space_after = Pt(8)
    demo_cmds = [
        ("1. Live Cloud Web PWA (GitHub Pages)", "https://vanshika071417.github.io/Online_Quiz_System/\nWorks directly in Desktop & Mobile Chrome; synced via Firebase RTDB."),
        ("2. Native Windows Desktop App", "py desktop_app.py\nCustomTkinter GUI with 1:1 Web parity & pure-stdlib Firebase sync."),
        ("3. Local FastAPI + WebSocket Server", "py server.py\nRuns SQLite API + WebSockets + /api/quizzes/code/{code}/qr."),
        ("4. Automated Verification Suite", "py -m pytest test_quiz_system.py -v\nExecutes 7 core integration tests (grading, codes, DB, API)."),
    ]
    for ct, cd in demo_cmds:
        pc = tfl20.add_paragraph()
        pc.text = f"▶ {ct}:"
        pc.font.bold = True
        pc.font.size = Pt(10.5)
        pc.font.color.rgb = TEXT_LIGHT
        pc.space_before = Pt(6)
        pcd = tfl20.add_paragraph()
        pcd.text = f"   {cd}"
        pcd.font.size = Pt(9.5)
        pcd.font.color.rgb = TEXT_MUTED

    add_card(s20, Inches(6.7), Inches(1.62), Inches(5.88), Inches(5.35), stripe_color=ACCENT_GREEN)
    br20 = s20.shapes.add_textbox(Inches(6.9), Inches(1.82), Inches(5.48), Inches(4.95))
    tfr20 = br20.text_frame
    tfr20.word_wrap = True
    p = tfr20.paragraphs[0]
    p.text = "READY-TO-USE DEMO ACCOUNTS"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
    p.space_after = Pt(8)
    demo_accs = [
        ("STUDENT (STU-1001)", "student", "student123", "Search quizzes, Scan QR (Quiz & Group), take timed Focus exam, instant scorecard."),
        ("FACULTY (TCH-1001)", "faculty", "faculty123", "Examiner Studio, AI Wizard, optional Go-Live/End-At schedule, Group chat/polls & Gradebook Breakdown."),
        ("ADMIN (ADM-1001)", "admin", "admin123", "Platform Control Center, Firebase Cloud Sync Settings, user governance & CSV exports."),
    ]
    for rh, un, pwd, purp in demo_accs:
        pa = tfr20.add_paragraph()
        pa.text = f"👤 {rh}:"
        pa.font.bold = True
        pa.font.size = Pt(11)
        pa.font.color.rgb = ACCENT_AMBER
        pa.space_before = Pt(8)
        pad = tfr20.add_paragraph()
        pad.text = f"   Username: {un}  |  Password: {pwd}"
        pad.font.size = Pt(10.5)
        pad.font.bold = True
        pad.font.color.rgb = TEXT_LIGHT
        pad2 = tfr20.add_paragraph()
        pad2.text = f"   {purp}"
        pad2.font.size = Pt(9.5)
        pad2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 21: Live Demonstration Walkthroughs
    # =========================================================================
    s21 = prs.slides.add_slide(blank_layout)
    apply_background(s21)
    add_header(s21, "Live Demonstration Walkthroughs (Student · Faculty · Admin)", "LIVE SYSTEM VIVA FLOW", 21)

    flows_s21 = [
        ("STUDENT ARENA & SCAN QR FLOW", ACCENT_BLUE, [
            "1. Sign in as student (assigned STU-1001)",
            "2. Search quizzes or click 'Scan QR' (Camera / Image / Link)",
            "3. Join Classroom Group (GRP-XXXX) via Group QR or code",
            "4. Launch live quiz & toggle distraction-free Focus Mode",
            "5. Switch tabs briefly to verify Anti-Cheat violation counter",
            "6. Click Confirm & Submit -> Scorecard & Review in ~25ms"
        ]),
        ("FACULTY STUDIO & SCHEDULE FLOW", ACCENT_GREEN, [
            "1. Sign in as faculty (assigned TCH-1001)",
            "2. Create quiz via AI Generator or Manual Studio",
            "3. Set optional Go-Live & End-At schedule window",
            "4. Share scannable QR code or launch directly in Group Chat",
            "5. Open Class Gradebook -> inspect Marks, Attempted & Breakdown modal + export CSV"
        ]),
        ("ADMIN TELEMETRY & CLOUD SYNC", ACCENT_PURPLE, [
            "1. Sign in as admin (assigned ADM-1001)",
            "2. Verify Cloud Sync settings appear ONLY in Admin view",
            "3. Click Sync Now / Test Firebase RTDB connectivity",
            "4. Filter User Roster by Student/Faculty ID & inspect card",
            "5. Export Users & Submissions CSVs & verify backups/"
        ]),
    ]
    for i, (title, col, steps) in enumerate(flows_s21):
        c_left = Inches(0.75 + i * 4.0)
        add_card(s21, c_left, Inches(1.62), Inches(3.83), Inches(5.35), stripe_color=col)
        box = s21.shapes.add_textbox(c_left + Inches(0.2), Inches(1.82), Inches(3.43), Inches(4.95))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = col
        p.space_after = Pt(10)
        for st in steps:
            ps = tf.add_paragraph()
            ps.text = st
            ps.font.size = Pt(10)
            ps.font.color.rgb = TEXT_LIGHT
            ps.space_before = Pt(7)

    # =========================================================================
    # SLIDE 22: Conclusion, Review 1–4 Checklist & Viva One-Liner
    # =========================================================================
    s22 = prs.slides.add_slide(blank_layout)
    apply_background(s22)
    add_header(s22, "Reviews 1–4 Checklist, Viva Summary & Thank You", "PROJECT COMPLETION SUMMARY", 22)

    add_card(s22, Inches(0.75), Inches(1.62), Inches(5.7), Inches(5.35), stripe_color=ACCENT_GREEN)
    bl22 = s22.shapes.add_textbox(Inches(0.98), Inches(1.82), Inches(5.25), Inches(4.95))
    tfl22 = bl22.text_frame
    tfl22.word_wrap = True
    p = tfl22.paragraphs[0]
    p.text = "ALL REVIEW 1–4 DELIVERABLES VERIFIED"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN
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
        pc.font.size = Pt(10.5)
        pc.font.color.rgb = TEXT_LIGHT
        pc.space_before = Pt(6)

    add_card(s22, Inches(6.7), Inches(1.62), Inches(5.88), Inches(5.35), stripe_color=ACCENT_AMBER)
    br22 = s22.shapes.add_textbox(Inches(6.92), Inches(1.85), Inches(5.45), Inches(4.9))
    tfr22 = br22.text_frame
    tfr22.word_wrap = True
    p = tfr22.paragraphs[0]
    p.text = "VIVA DEFENSE SUMMARY · THANK YOU!"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT_AMBER
    p.space_after = Pt(12)
    viva_lines = [
        ("Voice of Customer drives code:", "HOQ ranks Firebase Sync (#1) & Poka-Yoke (#2).", ACCENT_CYAN),
        ("Errors stopped at the source:", "Poka-Yoke, QR scan & time windows prevent faults.", ACCENT_BLUE),
        ("Risks measured by module:", "FMEA reduced RPN from 171.1 to 19.4 (-88.6%).", ACCENT_GREEN),
        ("Zero lost answers anywhere:", "Offline cache + SQLite + Firebase RTDB 1:1 parity.", ACCENT_PURPLE),
        ("Questions & Live Demo Ready!", "Presented by Vanshika Malik · BBAT104 TQM.", TEXT_LIGHT),
    ]
    for lead, tail, col in viva_lines:
        pv = tfr22.add_paragraph()
        pv.text = f"• {lead}"
        pv.font.size = Pt(11.5)
        pv.font.bold = True
        pv.font.color.rgb = col
        pv.space_before = Pt(7)
        pt = tfr22.add_paragraph()
        pt.text = f"  {tail}"
        pt.font.size = Pt(10)
        pt.font.color.rgb = TEXT_MUTED

    out_pptx = os.path.abspath("QuizSphere_Review_Presentation.pptx")
    prs.save(out_pptx)
    print(f"Saved {len(prs.slides)}-slide presentation: {out_pptx}")


if __name__ == "__main__":
    build_review_presentation()
