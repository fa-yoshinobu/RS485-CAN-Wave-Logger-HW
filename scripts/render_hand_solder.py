"""Build the hand-solder drawing of the current Rev from the KiCad PCB and Hand-BOM CSV."""
import csv
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

from render_images import BOARD, KICAD, ROOT, plot_svg, rasterize_svg

PRODUCT = "RS-485/CAN Wave Logger"
REV = "2"
DATE = "2026-12-23"
STEM = f"{BOARD.stem}-Rev{REV}"
BOM = ROOT / "manufacturing" / f"Rev{REV}" / f"{STEM}-Hand-BOM.csv"
OUTPUT = ROOT / "enclosure" / "drawings" / f"{STEM}-Hand-Solder-Assembly.pdf"
BOM_COLUMNS = ("参照番号", "メーカー型番・定数", "数量／台", "設計・取付メモ")
RESISTORS_100K = "R1 R2 R3 R4 R55 R56 R57 R58".split()
RESISTORS_10K = "R5 R6 R7 R8 R59 R60 R61 R62".split()
PRECISION_RESISTORS = RESISTORS_100K + RESISTORS_10K
VIEWS = (
    ("front", "表面の挿入部品", "部品を挿す側。端子台側が上、J1が左上。",
     "J1 J2 J4 J6 J7 J8 U1 U6 U7 F1 F2 PS1 PS2 C18 C26 C27 C32 R39 R40 R41 R42 R43 R44 R63 R64".split(), (
        "電源・USB・測定線を外す。裏面の精密抵抗とSMD部品を実装してから、表面の挿入部品を取り付ける。",
        "300 Ω・1 WはR40/R41/R43/R44。240 Ω・0.25 WはR39/R42/R63/R64。抵抗8本はJ2の液晶を挿す前に横置きし、裏面のリード突出を1.0 mm以内にそろえる。",
        "C32の長い脚（＋）は左の角パッド。C26の極性、PS1・PS2とU6・U7の1番をシルクに合わせる。",
        "J1・J6の口を基板背面に向ける。U1とJ2はソケットに装着する。U1上のP5は部品表の端子指定を参照。",
    ), False),
    ("back", "裏面の手はんだ実装", "基板を裏返して見た図。端子台側が上、J1が右上。",
     ["U8", "C15", "SW1", "SW2"] + PRECISION_RESISTORS, (
        "右上の丸印は精密抵抗16個。赤紫は100 kΩ、青は10 kΩ。参照番号は次ページの拡大図で照合する。",
        "U8の1番端子、C15の＋極、SW1・SW2のON方向を基板の表示に合わせる。",
        "通常観測時はSW1・SW2を全OFF。設定を変えるときは電源・USB・測定線を外す。",
    ), False),
    ("detail", "精密抵抗16個の拡大図", "裏面右上の拡大。引出線の先は左右のランドの中央。", PRECISION_RESISTORS, (
        "赤紫は100 kΩ。R1〜R4・R55〜R58。各0.125 W。",
        "青は10 kΩ。R5〜R8・R59〜R62。各0.125 W。",
        "いずれも0805・±0.1%。位置は基板裏面のINPUT RESISTOR MAPと照合する。",
    ), True),
)


def board_data():
    import pcbnew as k

    board = k.LoadBoard(str(BOARD))
    title = board.GetTitleBlock()
    if (title.GetRevision(), title.GetDate()) != (REV, DATE):
        raise ValueError("The board title block must match the hand-solder drawing")
    bounds = board.GetBoardEdgesBoundingBox()
    footprints = {
        f.GetReference(): [f.IsFlipped(), k.ToMM(f.GetPosition()),
                           [k.ToMM(p.GetPosition()) for p in f.Pads()]]
        for f in board.GetFootprints() if not f.IsDNP()
    }
    return {"center": k.ToMM(bounds.GetCenter()), "footprints": footprints}


def drawing(output, geometry, rows, temp):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph, Table, TableStyle

    font = "MS-Gothic"
    pdfmetrics.registerFont(TTFont(font, "C:/Windows/Fonts/msgothic.ttc"))
    width, height = landscape(A4)
    ink = colors.HexColor("#172d3d")
    accent = colors.HexColor("#9b2655")
    second = colors.HexColor("#006079")
    rule = colors.HexColor("#a3b1bb")
    pdf = Canvas(str(output), pagesize=(width, height), invariant=True)
    pdf.setTitle(f"{PRODUCT} Rev{REV} - Hand-solder assembly")
    pdf.setAuthor("FA Labo")
    style = ParagraphStyle("ja", fontName=font, fontSize=10, leading=15, wordWrap="CJK",
                           textColor=ink)
    footprints = geometry["footprints"]

    grouped_refs = set()
    for row in rows:
        grouped_refs.update(re.findall(r"\b[A-Z]+\d+\b", row[0].split()[0]))
    plotted_refs = {ref for _, _, _, refs, _, _ in VIEWS for ref in refs}
    if grouped_refs != plotted_refs or grouped_refs - footprints.keys():
        raise ValueError(f"Hand BOM/drawing/PCB reference mismatch: {grouped_refs ^ plotted_refs}, "
                         f"{grouped_refs - footprints.keys()}")

    def header(title, subtitle, key):
        pdf.bookmarkPage(key)
        pdf.addOutlineEntry(title, key)
        pdf.setFillColor(ink)
        pdf.setFont("Helvetica-Bold", 19)
        pdf.drawString(32, height - 41, PRODUCT)
        pdf.setFont(font, 16)
        pdf.drawRightString(width - 32, height - 41, title)
        pdf.setStrokeColor(rule)
        pdf.line(32, height - 52, width - 32, height - 52)
        pdf.setFont(font, 11)
        pdf.drawString(32, height - 72, subtitle)

    links = [("表面", "front"), ("裏面", "back")]
    if any(key == "detail" for key, *_ in VIEWS):
        links.append(("抵抗拡大", "detail"))
    links.append(("部品表", "bom"))

    def footer(index):
        x = 32
        for label, key in links:
            pdf.setFont(font, 9)
            pdf.setFillColor(second)
            pdf.drawString(x, 36, label)
            link_width = pdfmetrics.stringWidth(label, font, 9)
            pdf.linkRect("", key, (x, 33, x + link_width, 46), thickness=0)
            x += link_width + 18
        x = width - 280
        pdf.setStrokeColor(rule)
        pdf.rect(x, 24, 248, 32)
        pdf.setFillColor(ink)
        pdf.setFont("Helvetica", 9.5)
        pdf.drawString(x + 10, 36, f"Rev {REV}  |  {DATE}  |  Designed by FA Labo")
        pdf.drawRightString(width - 40, 36, f"{index}/{len(VIEWS) + len(bom_pages)}")
        pdf.showPage()

    def view(index, key, title, subtitle, refs, notes, zoom):
        back = key != "front"
        side = "B" if back else "F"
        svg = temp / f"{key}.svg"
        flags = ["--black-and-white", "--sketch-pads-on-fab-layers"]
        if back:
            flags.append("--mirror")
        plot_svg(svg, f"{side}.Silkscreen,{side}.Fab,Edge.Cuts", *flags)
        # KiCad's fit-to-board SVG is centred on the Edge.Cuts bounding box.
        svg_text = svg.read_text(encoding="utf-8")
        _, _, vw, vh = map(float, ET.fromstring(svg_text).attrib["viewBox"].split())
        cx, cy = geometry["center"]

        def position(point):
            px, py = point
            return vw / 2 + (cx - px if back else px - cx), vh / 2 + py - cy

        if zoom:
            points = [position(pad) for ref in refs for pad in footprints[ref][2]]
            xs, ys = zip(*points)
            crop = min(xs) - 7, min(ys) - 7, max(xs) - min(xs) + 14, max(ys) - min(ys) + 14
        else:
            crop = 0, 0, vw, vh
        ox, oy, dw, dh = crop
        # Use the same viewBox for the KiCad image and the vector callouts.
        svg_text = re.sub(r'width="[\d.]+mm" height="[\d.]+mm" viewBox="[^"]+"',
                          f'width="{dw}mm" height="{dh}mm" viewBox="{ox} {oy} {dw} {dh}"',
                          svg_text, count=1)
        svg.write_text(svg_text, encoding="utf-8")
        png = svg.with_suffix(".png")
        iw, ih = round(dw * 15), round(dh * 15)
        rasterize_svg(svg, png, iw, ih)

        header(title, subtitle, key)
        scale = min(515 / dw, 421 / dh)
        left, bottom = 32 + (515 - dw * scale) / 2, 77 + (421 - dh * scale) / 2
        pdf.setFillAlpha(0.58)
        pdf.drawImage(str(png), left, bottom, dw * scale, dh * scale)
        pdf.setFillAlpha(1)

        def drawing_point(point):
            x, y = position(point)
            return left + (x - ox) * scale, bottom + (dh - y + oy) * scale

        marked = []
        for ref in refs:
            flipped, origin, pads = footprints[ref]
            if (not back and flipped) or (zoom and not flipped):
                raise ValueError(f"Incorrect assembly face: {ref}")
            color = second if ref in RESISTORS_10K else accent
            pdf.setStrokeColor(color)
            pdf.setLineWidth(0.75)
            for pad in pads:
                pdf.circle(*drawing_point(pad), min(3.2, scale * 0.43))
            if not zoom and ref in PRECISION_RESISTORS:
                continue
            # Locate the callout at the centre of the marked pads, not the footprint origin.
            centre = [sum(axis) / len(pads) for axis in zip(*pads)] if pads else origin
            marked.append((ref, color, *drawing_point(centre)))

        used = []
        anchors = [(x, y) for _, _, x, y in marked]
        for ref, color, x, y in marked:
            size = 9 if zoom else 8
            half = pdfmetrics.stringWidth(ref, "Helvetica-Bold", size) / 2 + 3
            for dx, dy in ((0, 13), (0, -13), (18, 9), (-18, 9), (18, -9), (-18, -9),
                           (28, 3), (-28, 3), (0, 26), (0, -26), (36, 18), (-36, -18)):
                xx, yy = x + dx, y + dy
                rect = xx - half, yy - 6, xx + half, yy + 6
                if (rect[0] >= 33 and rect[2] <= 545 and rect[1] >= 74 and rect[3] <= 506
                        and not any(rect[0] - 3 < a < rect[2] + 3 and rect[1] - 3 < b < rect[3] + 3
                                    for a, b in anchors)
                        and not any(rect[0] < r[2] and rect[2] > r[0] and rect[1] < r[3] and rect[3] > r[1]
                                    for r in used)):
                    break
            else:
                raise ValueError(f"Could not place label {ref}")
            used.append(rect)
            pdf.setStrokeColor(color)
            pdf.setLineWidth(0.55)
            pdf.line(x, y, xx, yy)
            pdf.setFillColor(colors.white)
            pdf.roundRect(rect[0], rect[1], 2 * half, 12, 2, fill=1)
            pdf.setFont("Helvetica-Bold", size)
            pdf.setFillColor(color)
            pdf.drawCentredString(xx, yy - size * 0.34, ref)

        x, y = 560, height - 113
        pdf.setFillColor(ink)
        pdf.setFont(font, 13)
        pdf.drawString(x, y, "組立手順")
        y -= 14
        for n, note in enumerate(notes, 1):
            paragraph = Paragraph(f"{n}. {escape(note)}", style)
            _, h = paragraph.wrap(width - x - 32, 360)
            y -= h
            paragraph.drawOn(pdf, x, y)
            y -= 12
        footer(index)

    def bom_table(chunk):
        table_data = [["位置", "型番・品名", "数量", "取付条件"]]
        table_data.extend([Paragraph(escape(cell), style) for cell in row] for row in chunk)
        table = Table(table_data, colWidths=[112, 226, 72, width - 64 - 410])
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), font),
            ("BACKGROUND", (0, 0), (-1, 0), ink),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f6")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return table

    bom_pages = []
    chunk = []
    for row in rows:
        if bom_table(chunk + [row]).wrap(width, height)[1] > height - 163:
            if not chunk:
                raise ValueError("A Hand BOM row is too tall to fit on one page")
            bom_pages.append(chunk)
            chunk = []
        chunk.append(row)
    bom_pages.append(chunk)

    for index, spec in enumerate(VIEWS, 1):
        view(index, *spec)
    for index, chunk in enumerate(bom_pages, 1):
        header(f"手はんだ部品表 {index}/{len(bom_pages)}",
               f"基板1枚分　{BOM.name}", "bom" if index == 1 else f"bom-{index}")
        table = bom_table(chunk)
        _, table_height = table.wrap(width, height)
        table.drawOn(pdf, 32, height - 93 - table_height)
        footer(len(VIEWS) + index)
    pdf.save()


def main():
    if sys.argv[1:] == ["--board-data"]:
        print(json.dumps(board_data()))
        return
    data = subprocess.run([KICAD / "python.exe", __file__, "--board-data"],
                          check=True, capture_output=True).stdout
    geometry = json.loads(data)
    with BOM.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        rows = [[row[key] for key in BOM_COLUMNS] for row in reader]
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as directory:
        temporary = Path(directory)
        output = temporary / OUTPUT.name
        drawing(output, geometry, rows, temporary)
        output.replace(OUTPUT)


if __name__ == "__main__":
    main()
