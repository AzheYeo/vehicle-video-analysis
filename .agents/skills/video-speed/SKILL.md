---
name: video-speed
description: 提取视频七行信息，按机位和测量对象分析监控或行车记录仪视频，生成可人工修点的离线测速页。
---

# 从原片到复核

1. 每个原片执行 `python tools/info.py 原片路径 新交付目录`，按 [字段约定](../../../shared/data-contract.md) 核对七行。仅需信息时停止。多视频流先确认目标流。
2. 执行 [选段与提取](../video-frame-extraction/SKILL.md)，再执行 [运动连续性](../video-motion-continuity/SKILL.md)。已有同源、同范围且核验通过的结果可复用。先回填连续性，再逐段检查时间依据。
3. 固定监控按 [标点](../../../methods/feature-points.md) 和 [几何](../../../methods/geometry.md) 核验。前后点沿同一路径经过测线用 [01](../../../methods/monitor/sop-01.md)，局部比例稳定用 [02](../../../methods/monitor/sop-02.md)。两法都可用时允许切换，复用标点，独立显示，不合并速度。机位变化则分段判定。行车记录仪走 [独立入口](../../../methods/dashcam/README.md)。
4. 按 [字段约定](../../../shared/data-contract.md) 把主方法结果回填同一逐帧表。按 [页面规范](../../../templates/review.md) 生成离线 HTML，覆盖全部可测帧，保留缺测与原因。实际测试修点联动、撤销、导出和副本重开。按 [质控](../../../shared/quality-control.md) 和 [交付](../../../shared/delivery.md) 签出。
