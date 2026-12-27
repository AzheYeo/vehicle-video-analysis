---
name: video-speed
description: 提取视频七行信息，按机位和测量对象分析监控或行车记录仪视频，生成可人工修点的离线测速页。
---

# 从原片到复核

1. 每个原片执行 `python tools/info.py 原片路径 新交付目录`，按 [字段约定](../../../shared/data-contract.md) 核对七行。仅需信息时停止。多视频流先确认目标流。
2. 看实际画面，记录目标、机位与有效时段。按 [解码](../../../shared/extraction.md) 和 [时间](../../../shared/timestamp.md) 取帧，检查跳变、慢放、重复及时间依据。异常或专项请求再做 [光流](../../../shared/optical-flow.md) 与 [连续性判断](../../../shared/anomaly-analysis.md)。
3. 固定监控按 [标点](../../../methods/feature-points.md) 和 [几何](../../../methods/geometry.md) 核验。前后点沿同一路径经过测线用 [01](../../../methods/monitor/sop-01.md)，局部比例稳定用 [02](../../../methods/monitor/sop-02.md)。两法都可用时允许切换，复用标点，独立显示，不合并速度。机位变化则分段判定。行车记录仪走 [独立入口](../../../methods/dashcam/README.md)。
4. 按 [页面规范](../../../templates/review.md) 生成离线 HTML，覆盖全部可测帧，保留缺测与原因。实际测试修点联动、撤销、导出和副本重开。按 [质控](../../../shared/quality-control.md) 和 [交付](../../../shared/delivery.md) 签出。
