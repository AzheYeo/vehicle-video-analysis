"""Column-major visual audit of imported feature coordinates."""

from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

W, H, TOP = 600, 390, 104
COLORS = ("#00eaff", "#ffb01f")


def font(size):
    for name in (
        "Noto Sans CJK SC",
        "Noto Sans CJK JP",
        "Microsoft YaHei",
        "PingFang SC",
        "SimHei",
        "Source Han Sans SC",
    ):
        for f in font_manager.fontManager.ttflist:
            if f.name == name:
                return ImageFont.truetype(f.fname, size)
    raise ValueError("复核拼图需要中文字体，例如 Noto Sans CJK")


def label(draw, x, y, text, face, width, color="white"):
    text = str(text).replace("\n", " ")
    while text and draw.textlength(text, font=face) > width:
        text = text[:-2] + "…" if len(text) > 1 else ""
    draw.text((x, y), text, font=face, fill=color, anchor="lm")


def tile(sheet, root, row, m, x, y, face):
    d = ImageDraw.Draw(sheet)
    d.rectangle((x + 4, y + 4, x + W - 5, y + H - 5), fill="#193045")
    label(d, x + 16, y + 23, "F" + str(row["帧序号"]), face, 205)
    label(
        d,
        x + 230,
        y + 23,
        row["OSD时间"] + "    PTS " + (row["PTS时间_s"] or "—"),
        face,
        W - 250,
        "#ddedf5",
    )
    points = [m["a"], m["b"]]
    with Image.open(root / row["图片文件"]) as im:
        iw, ih = im.size
        left, top, right, bottom = 0, 0, iw, ih
        if all(points):
            (a, b), (c, e) = points
            span = max(abs(a - c), abs(b - e) * 2, 64)
            cw = min(iw, round(1.7 * span))
            ch = min(ih, round(0.9 * span))
            left = max(0, min(iw - cw, round((a + c - cw) / 2)))
            top = max(0, min(ih - ch, round((b + e - ch) / 2)))
            right, bottom = left + cw, top + ch
        cw, ch = right - left, bottom - top
        scale = min((W - 16) / cw, 298 / ch)
        nw, nh = max(1, round(cw * scale)), max(1, round(ch * scale))
        ox, oy = x + (W - nw) // 2, y + 43 + (298 - nh) // 2
        sheet.paste(
            im.crop((left, top, right, bottom)).resize(
                (nw, nh), Image.Resampling.LANCZOS
            ),
            (ox, oy),
        )
    for j, p in enumerate(points):
        name = "AB"[j]
        color = COLORS[j]
        if p:
            u = round(ox + (p[0] - left + 0.5) * nw / cw - 0.5)
            v = round(oy + (p[1] - top + 0.5) * nh / ch - 0.5)
            for ink, width in [("black", 5), (color, 2)]:
                d.ellipse((u - 10, v - 10, u + 10, v + 10), outline=ink, width=width)
                for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    d.line(
                        (u + dx * 4, v + dy * 4, u + dx * 16, v + dy * 16),
                        fill=ink,
                        width=width,
                    )
            d.text(
                (u + (-30 if j else 18), v - 12),
                name,
                font=face,
                anchor="lm",
                fill=color,
                stroke_width=2,
                stroke_fill="black",
            )
            desc = f"{name}  ({p[0]:.1f}, {p[1]:.1f})"
        else:
            desc = name + " 缺失 · " + str(m["reason"])
        label(d, x + 16 + j * 293, y + 362, desc, face, 274, color)


def render(root, work, rows, marks, data):
    folder = work / "特征点复核"
    folder.mkdir()
    face, title = font(20), font(30)
    names = []
    for start in range(0, len(rows), 25):
        page = Image.new("RGB", (5 * W, TOP + 5 * H), "#091925")
        d = ImageDraw.Draw(page)
        group = rows[start : start + 25]
        label(d, 20, 30, "特征点复核  /  " + data["target"], title, 1750)
        label(
            d,
            1950,
            30,
            f"F{group[0]['帧序号']} – F{group[-1]['帧序号']}     ↓ 先纵后横 →     {start // 25 + 1} / {(len(rows) + 24) // 25}",
            title,
            1030,
        )
        for j, key in enumerate(("a", "b")):
            label(
                d, 20 + 1050 * j, 76, "AB"[j] + "   " + data[key], face, 1020, COLORS[j]
            )
        label(d, 2120, 76, "原图坐标（px） · 局部缩放仅用于核对点位", face, 850)
        for k, row in enumerate(group):
            col, line = divmod(k, 5)
            tile(page, root, row, marks[row["图片文件"]], col * W, TOP + line * H, face)
        name = f"特征点复核_{start // 25 + 1:03d}.png"
        page.save(folder / name)
        page.close()
        names.append("特征点复核/" + name)
    return names
