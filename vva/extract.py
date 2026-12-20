"""Closed intervals in OSD seconds or relative presentation time."""

import hashlib
import json
import platform
import re
import shutil
import statistics
import subprocess as sp
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageOps

from .common import FIELDS, TABLE, check, digest, fmt, read, save, validate, write


def hms(s):
    check(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d", s or ""), f"无效 OSD {s}")
    return sum(int(v) * b for v, b in zip(s.split(":"), (3600, 60, 1)))


def ocr(img, box):
    x, y, w, h = box
    check(
        min(x, y) >= 0 and min(w, h) > 0 and x + w <= img.width and y + h <= img.height,
        "OSD 区域越界",
    )
    crop = ImageOps.autocontrast(img.crop((x, y, x + w, y + h)).convert("L")).resize(
        (w * 4, h * 4)
    )
    raw = (
        sp.run(
            [
                "tesseract",
                "stdin",
                "stdout",
                "--psm",
                "7",
                "-c",
                "tessedit_char_whitelist=0123456789:",
            ],
            input=bytes(f"P5\n{w * 4} {h * 4}\n255\n", "ascii") + crop.tobytes(),
            capture_output=True,
            check=True,
        )
        .stdout.decode()
        .strip()
    )
    return raw


def probe(args, folder):
    commands = []

    def run(*flags):
        cmd = ["ffprobe", "-v", "error", "-of", "json", *flags, str(args.video)]
        commands.append(cmd)
        return json.loads(sp.check_output(cmd))

    data = run("-show_format", "-show_streams")
    save(folder / "streams.json", data)
    streams = [s for s in data["streams"] if s["codec_type"] == "video"]
    check(0 <= args.stream < len(streams), "视频流序号无效")
    s = streams[args.stream]
    check(not s.get("disposition", {}).get("attached_pic"), "请选择实际视频流")
    v = "v:" + str(args.stream)
    frames = run("-select_streams", v, "-show_frames")["frames"]
    save(folder / "frames.json", frames)
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-noautorotate",
        "-i",
        str(args.video),
        "-map",
        "0:" + str(v),
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    save(
        folder / "run.json",
        {
            "args": sys.argv,
            "python": platform.python_version(),
            "commands": commands + [cmd],
            "versions": {
                n: sp.check_output([n, "--version" if n == "tesseract" else "-version"])
                .decode()
                .splitlines()[0]
                for n in ["ffmpeg", "ffprobe"] + (["tesseract"] if args.roi else [])
            },
        },
    )
    return data["format"], s, frames, cmd


def build(a, root):
    out = root / "sources/extraction"
    out.mkdir(parents=True)
    (root / "frames").mkdir()
    video = Path(a.video)
    sha = digest(video)
    meta, s, fs, cmd = probe(a, out)
    w, h = s["width"], s["height"]
    tb = Fraction(s["time_base"])

    def stamp(f):
        return f.get("pts", f.get("best_effort_timestamp"))

    player = a.player
    lo, hi = map(Fraction if player else hms, [a.start, a.end])
    check(0 <= lo <= hi, "起止时间倒序，跨午夜请分段处理")
    check(player or a.osd or a.roi, "OSD 定位需要 --osd 或 --roi")
    times = {}
    if a.osd:
        shutil.copyfile(a.osd, out / "osd-input.csv")
        for r in read(a.osd):
            n = int(r["frame"])
            check(1 <= n <= len(fs) and n not in times, "OSD 帧号重复或越界")
            times[n] = r["osd"]
    rows = []
    images = []
    trace = []
    labels = []
    prev_hash = None
    prev_time = None
    ordinal = None
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            for n, f in enumerate(fs, 1):
                buf = proc.stdout.read(w * h * 3)
                check(
                    len(buf) == w * h * 3 and (f["width"], f["height"]) == (w, h),
                    "解码不一致或分辨率变化",
                )
                img = Image.frombytes("RGB", (w, h), buf)
                raw = ocr(img, a.roi) if a.roi else ""
                label = times.get(n, raw)
                if label:
                    try:
                        hms(label)
                    except ValueError:
                        if n in times:
                            raise
                        label = ""
                labels.append(label)
                if label and prev_time:
                    if prev_time != label:
                        ordinal = 1
                    elif ordinal:
                        ordinal += 1
                else:
                    ordinal = None
                pts = f.get("pts")
                before = fs[n - 2].get("pts") if n > 1 else None
                delta = (
                    fmt(float((pts - before) * tb))
                    if pts is not None and before is not None
                    else ""
                )
                moment = stamp(f)
                if player:
                    check(
                        moment is not None and stamp(fs[0]) is not None,
                        "没有可用定位时间戳",
                    )
                tick = (
                    (moment - stamp(fs[0])) * tb
                    if player
                    else (hms(label) if label else -1)
                )
                sig = hashlib.sha256(buf).hexdigest()
                trace.append(
                    {
                        "frame": n,
                        "raw": raw,
                        "osd": label,
                        "source": "input" if n in times else ("ocr" if a.roi else ""),
                        "rgb_sha256": sig,
                    }
                )
                if lo <= tick <= hi:
                    path = f"frames/frame_{n}.png"
                    img.save(root / path)
                    images.append(sig)
                    rows.append(
                        dict(
                            zip(
                                FIELDS,
                                [
                                    n,
                                    f.get("pts_time", ""),
                                    delta,
                                    label,
                                    ordinal or "",
                                    ordinal or "",
                                    f.get("pict_type", ""),
                                    "",
                                    "",
                                    "",
                                    1,
                                    ("是" if prev_hash == sig else "否")
                                    if n > 1
                                    else "",
                                    "",
                                    path,
                                    "",
                                    "",
                                    "",
                                    "",
                                ],
                                strict=True,
                            )
                        )
                    )
                prev_time = label
                prev_hash = sig
            check(not proc.stdout.read(1) and proc.wait() == 0, "多余帧或解码失败")
        finally:
            if proc.poll() is None:
                proc.kill()
    check(rows, "区间没有画面")
    first, last = rows[0]["帧序号"], rows[-1]["帧序号"]
    check(last - first + 1 == len(rows), "有缺帧、OSD 读数缺失或重复时段，需核对")
    if not player:
        check(
            hms(labels[first - 1]) == lo and hms(labels[last - 1]) == hi, "缺少起止秒"
        )
        for k in range(max(first - 1, 1), min(last + 1, len(fs))):
            check(
                labels[k]
                and labels[k - 1]
                and 0 <= hms(labels[k]) - hms(labels[k - 1]) <= 1,
                "OSD 边界缺失、跳秒或回退，请校对",
            )
    width = len(str(last))
    for row in rows:
        name = f"frames/frame_{row['帧序号']:0{width}d}.png"
        if row["图片文件"] != name:
            (root / row["图片文件"]).rename(root / name)
        row["图片文件"] = name
    write(out / "osd-hash.csv", trace)
    write(root / TABLE, rows, FIELDS)
    shutil.copyfile(root / TABLE, out / TABLE)
    check(sha == digest(video), "源文件在处理时改变")
    save(
        out / "manifest.json",
        {
            "sha256": sha,
            "camera": a.camera,
            "index": s["index"],
            "start": first,
            "images": images,
            "base_hash": digest(out / TABLE),
        },
    )
    size = video.stat().st_size
    duration = meta.get("duration")
    length = "未提供"
    if duration:
        t = int(float(duration) + 0.5)
        length = f"{t // 3600:02}h{t // 60 % 60:02}min{t % 60:02}s（{duration} s）"
    r, avg = s.get("r_frame_rate", "未提供"), s.get("avg_frame_rate", "未提供")
    rate = f"r_frame_rate={r}，avg_frame_rate={avg}"
    if r == avg and r not in ("0/0", "未提供"):
        rate = f"{float(Fraction(r)):g} fps（{rate}）"
    lines = [
        f"文件名称：{video.name}",
        f"SHA-256：{sha}",
        f"MD5：{digest(video, 'md5')}",
        f"文件大小：{size / 1e6:.2f}MB（{size} bytes）",
        f"播放时长：{length}",
        f"分辨率：{w}×{h}",
        f"帧频率：{rate}",
        "",
        "一、OSD 秒表（全局起止帧 / 帧数 / 边界 / 跳秒到达帧 PTS）",
    ]
    i = first - 1
    while i < last:
        j = i + 1
        while j < last and labels[j] == labels[i]:
            j += 1
        left = bool(i and labels[i - 1] and labels[i] and labels[i] != labels[i - 1])
        right = bool(j < len(fs) and labels[j] and labels[j] != labels[i])
        title = (labels[i - 1] + " → " if left else "") + (labels[i] or "无 OSD")
        lines.append(
            f"{title}  {i + 1}–{j} / {j - i} / {'完整' if left and right else '不完整'} / {fs[i].get('pts_time', '缺失') if left else '—'}"
        )
        i = j
    dt = [float(q[FIELDS[2]]) for q in rows[1:] if q[FIELDS[2]] != ""]
    lines += [
        "",
        "二、展示时间",
        f"{len(rows)} 帧，首末 PTS（s） {rows[0][FIELDS[1]]} 至 {rows[-1][FIELDS[1]]}，有效帧对 {len(dt)}",
    ]
    if dt:
        counts = Counter(dt)
        lines += [
            "最小 / 中位 / 平均 / 最大（s） "
            + " / ".join(
                map(fmt, [min(dt), statistics.median(dt), statistics.mean(dt), max(dt)])
            ),
            "相邻差分布（前 8 项） "
            + "，".join(f"{fmt(k)} s × {v}" for k, v in counts.most_common(8)),
            f"重复 {dt.count(0)}，倒退 {sum(t < 0 for t in dt)}",
        ]
        save(out / "distribution.json", counts)
    lines += [
        f"PTS 缺失 {sum(q[FIELDS[1]] == '' for q in rows)}",
        "",
        "三、画面及编码",
        f"{s['codec_name']}，time_base={tb}，关键帧 {sum(f['key_frame'] for f in fs[first - 1 : last])}",
        "，".join(f"{k} 帧 {v}" for k, v in Counter(q["帧类型"] for q in rows).items()),
        f"区间内相邻 RGB 完全一致 {sum(q[FIELDS[11]] == '是' for q in rows[1:])} 对",
        "",
        "四、校验",
        "帧号、帧图与像素哈希一致。",
    ]
    lines.append("机位：" + a.camera)
    (root / "info.txt").write_text("\n".join(lines), encoding="utf8")
    shutil.copyfile(root / "info.txt", out / "summary.txt")
    validate(root)
    save(out / "validation.json", {"count": len(rows), "start": first, "end": last})


def extract(a):
    dest = Path(a.output)
    dest.mkdir(parents=True, exist_ok=True)
    tag = (f"{a.start}-{a.end}").replace(":", "")
    check(re.fullmatch("[0-9.]+-[0-9.]+", tag), "时间格式错误")
    target = dest / (Path(a.video).stem + "_" + ("player_" if a.player else "") + tag)
    check(not target.exists(), "目录已存在，请换输出位置")
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        root = Path(tmp) / "work"
        build(a, root)
        root.rename(target)
    print(target)
