import argparse
from pathlib import Path

from .annotate import annotate
from .common import validate
from .continuity import continuity
from .extract import extract
from .motion import motion
from .track import track


def main():
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(required=True)
    e = sub.add_parser("extract")
    e.add_argument("video", type=Path)
    e.add_argument("start")
    e.add_argument("end")
    e.add_argument("--output", default=".")
    e.add_argument("--stream", type=int, default=0)
    e.add_argument("--player", action="store_true")
    e.add_argument("--osd", type=Path)
    e.add_argument("--roi", nargs=4, type=int)
    e.add_argument(
        "--camera", choices=["fixed", "dashcam", "unknown"], default="unknown"
    )
    e.set_defaults(func=extract)
    ann = sub.add_parser("annotate", help="导入 AI 逐帧视觉标注，无本地推理")
    ann.add_argument("root", type=Path)
    ann.add_argument("input", type=Path)
    ann.set_defaults(func=annotate)
    tr = sub.add_parser("track", help="从全局锚帧向两侧跟踪车身双点")
    tr.add_argument("root", type=Path)
    tr.add_argument("--anchor", type=int, required=True)
    tr.add_argument(
        "--xy", nargs=4, type=float, required=True, metavar=("AX", "AY", "BX", "BY")
    )
    tr.add_argument("--window", type=int, default=21)
    tr.add_argument("--fb", type=float, default=0.8)
    tr.set_defaults(func=track)
    c = sub.add_parser("continuity")
    m = sub.add_parser("motion")
    m.add_argument("--road", type=Path, help="逐帧路面控制点及独立检核点 JSON")
    v = sub.add_parser("check")
    for p in (c, m, v):
        p.add_argument("root", type=Path)
    for p in (c, m):
        p.add_argument("--target", default="车辆 A")
    g = c.add_mutually_exclusive_group(required=True)
    g.add_argument("--box", type=int, nargs=4)
    g.add_argument("--points", type=Path)
    for name, default in {
        "window": 5,
        "floor": 0.5,
        "peak": 1.6,
        "prominence": 0.35,
        "spread": 0.35,
        "fb": 0.8,
        "tolerance": 0.25,
        "time_peak": 1.5,
    }.items():
        c.add_argument(
            "--" + name.replace("_", "-"), type=type(default), default=default
        )
    c.add_argument("--interval", type=float)
    c.add_argument("--reference", type=int)
    c.add_argument("--period", type=int)
    c.add_argument("--correct", action="store_true")
    c.set_defaults(func=continuity)
    m.add_argument("--points", type=Path)
    m.add_argument("--verified-pts", action="store_true")
    m.add_argument("--event", type=int, help="事件全局帧，选取此前持续下降前的稳定段")
    m.add_argument("--band", type=float, default=0.05)
    m.add_argument("--drop", type=float, default=0.10)
    m.add_argument("--support", type=int, default=3)
    m.add_argument("--length", type=float)
    m.add_argument("--gates", type=Path)
    m.add_argument("--limit", type=float, default=2.0)
    m.set_defaults(func=motion)
    v.set_defaults(func=lambda a: print("通过", len(validate(a.root))))
    args = cli.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
