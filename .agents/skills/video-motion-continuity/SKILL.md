---
name: video-motion-continuity
description: 怀疑跳帧时，独立复核展示时间和相邻画面运动，按需要修正 OSD 秒内帧序号。
---

# 视频连续性检验

先读仓库根目录 AGENTS.md 及 shared 下全部规范。依次阅读 [参考说明](references/optical-flow.md)、[参考说明](references/anomaly-analysis.md)。

复用基础结果 → 检查严格相邻帧对 → 分别测量画面与时间 → 比较异常 → 回填表格和运动连续性分析.png。无需涉案车辆全程在场，也不依赖车辆状态分析。

上下图共享全局到达帧号。上图运动倍率及 1 倍线，下图相邻 PTS 毫秒差及参照线。分别标异常和帧号，缺测留断点。报告覆盖范围与无法评价位置。