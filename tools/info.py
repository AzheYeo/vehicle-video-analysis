"""Extract the seven copyable lines without decoding or modifying the video."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stream", type=int, help="absolute stream index")
    args = parser.parse_args()
    src = args.video.resolve(strict=True)
    before = src.stat()
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(src)
    ]))
    videos = [s for s in data["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")
              and args.stream in (None, s["index"])]
    if len(videos) != 1:
        parser.error("请用 --stream 指定唯一有效视频流索引")
    stream = videos[0]
    sha = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    with src.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(chunk)
            md5.update(chunk)
    after = src.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        parser.error("读取期间文件发生变化")
    missing = "未提供"
    duration = data.get("format", {}).get("duration", stream.get("duration"))
    time = missing
    if duration not in (None, "N/A"):
        seconds = Decimal(duration)
        hours, rem = divmod(int(seconds.to_integral_value(rounding=ROUND_HALF_UP)), 3600)
        time = f"{hours:02}h{rem//60:02}min{rem%60:02}s（{seconds:.6f} s）"
    rates = []
    for key in ("r_frame_rate", "avg_frame_rate"):
        raw = stream.get(key)
        rates.append(raw if raw and raw not in ("0/0", "N/A") and Fraction(raw) > 0 else missing)
    rate = next((v for v in reversed(rates) if v != missing), None)
    fps = f"{float(Fraction(rate)):.6f}".rstrip("0").rstrip(".") + " fps" if rate else missing
    resolution = f"{stream['width']}×{stream['height']}" if stream.get("width") and stream.get("height") else missing
    lines = [
        f"文件名称：{src.name}",
        f"SHA-256：{sha.hexdigest().upper()}",
        f"MD5：{md5.hexdigest().upper()}",
        f"文件大小：{before.st_size / 1000000:.2f}MB（{before.st_size} bytes）",
        f"播放时长：{time}",
        f"分辨率：{resolution}",
        f"帧频率：{fps}（r_frame_rate={rates[0]}，avg_frame_rate={rates[1]}）",
    ]
    if len("\n".join(lines).splitlines()) != 7:
        parser.error("文件名包含换行符")
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "info.txt").open("x", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
