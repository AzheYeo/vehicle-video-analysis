---
name: video-motion-continuity
description: 检验监控或行车记录仪疑似跳帧，独立检查 PTS 与画面运动，支持自动分区光流、指定车辆及固定区域。
---

# 视频连续性检验

读取 references 下 delivery.md、technology-stack.md、motion-analysis.md、anomaly-decision.md、analysis-data-contract.md。复用第一阶段目录，只更新本阶段字段和图。不额外要求涉案车辆覆盖全程。

### 画面连续性 · 独立于指定车辆的速度分析

在仓库根目录运行。CASE 为第一阶段目录。三种入口任选一个。

```sh
python -m vva continuity CASE
python -m vva continuity CASE --roi 80 240 400 220 --roi 650 210 300 200
python -m vva continuity CASE --targets CASE/sources/boxes.json
```

默认 CPU 光流每帧重新分区取点，不必等涉案车出现。--roi 为可重复的固定矩形，按左上角 x y 宽 高。用 --exclude x y 宽 高 排除时钟、遮罩、发动机盖等，可重复。区域编号只代表画面位置。行车记录仪优先路面、静态设施，避开雨刮器、反光与近景遮挡。缺乏稳定运动时保留 PTS 分析。

用户点名参照车辆时，由视觉助手逐帧圈出同一车辆的纹理区域，按全局帧号保存 JSON。看不清则省略该车，禁止跨车复用 ID。可接力，交接处尽可能重合至少三个帧对。示例仅示意格式。

```json
{"101":{"A":[40,70,130,60]},"102":{"A":[45,70,130,60],"B":[600,90,100,50]},"103":{"B":[596,90,100,50]}}
```

单车短片段也可用 --box 指定首帧跟随框，或 --points 导入已有双点表。只有这两个兼容模式接受 --reference 与局部 --window。以上入口均默认只标候选。固定机位在排除遮挡、真实变速、背景干扰后按需 --correct。移动或未知机位禁用该开关。--period k 仅在需要时统计周期相位。

完成后核对有效倍率覆盖率及空白区间，检查 sources/continuity 最新 run 中的 regions.csv 和 pairs.csv。图像缺测不能据此认定连续。运行 python -m vva check CASE。