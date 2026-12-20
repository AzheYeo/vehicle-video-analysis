"""Validate visual annotations; never infer missing points."""

import json
import shutil
import tempfile
from pathlib import Path

from PIL import Image

from .common import check, digest, save, validate, write
from .review import render


def annotate(a):
    root = a.root
    rows = validate(root)
    data = json.loads(a.input.read_text(encoding="utf-8-sig"))
    for key in ("target", "a", "b"):
        check(isinstance(data.get(key), str) and data[key].strip(), f"缺少 {key}")
    check(data["a"] != data["b"], "特征点定义重复")
    lookup = {r["图片文件"]: r for r in rows}
    marks = {}
    for item in data["frames"]:
        path = item["file"]
        check(path in lookup and path not in marks, f"未知或重复帧 {path}")
        with Image.open(root / path) as img:
            check(item["size"] == list(img.size), f"标注尺寸与原图不符 {path}")
            for k in ("a", "b"):
                p = item[k]
                if p is None:
                    check(str(item.get("reason", "")).strip(), "缺失点需说明原因")
                    continue
                check(
                    isinstance(p, list)
                    and len(p) == 2
                    and all(
                        type(x) in (float, int) and 0 <= x < n
                        for x, n in zip(p, img.size)
                    ),
                    f"坐标越界 {path}",
                )
            check(item["a"] is None or item["a"] != item["b"], "两点重合")
        marks[path] = item
    check(set(marks) == set(lookup), "标注必须逐帧覆盖，遮挡使用 null")
    parent = root / "sources" / "annotations"
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        work = Path(tmp) / "data"
        work.mkdir()
        shutil.copyfile(a.input, work / "marks.json")
        points = []
        missing = []
        for path, row in lookup.items():
            m = marks[path]
            if m["a"] is None or m["b"] is None:
                missing.append(row["帧序号"])
            points.append(
                dict(
                    zip(
                        ["frame", "ax", "ay", "bx", "by"],
                        [row["帧序号"], *(m["a"] or ["", ""]), *(m["b"] or ["", ""])],
                        strict=True,
                    )
                )
            )
        write(work / "points.csv", points)
        pages = render(root, work, rows, marks, data)
        save(
            work / "run.json",
            {
                "target": data["target"],
                "source": "visual",
                "manifest": digest(root / "sources/extraction/manifest.json"),
                "missing": missing,
                "review": pages,
                "points_hash": digest(work / "points.csv"),
            },
        )
        dest = parent / f"run-{len(list(parent.glob('run-*'))) + 1}"
        work.rename(dest)
    print(dest / "points.csv", f"缺失 {len(missing)} 帧")
    print(dest / "特征点复核", f"{len(pages)} 张")
