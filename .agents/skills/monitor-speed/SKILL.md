---
name: monitor-speed
description: 监控视频测速。根据同轨迹过线或帧间位移计算区间均速，生成可修点的离线复核页并回填逐帧 CSV。
---

# 03 监控测速

1. 复用 [原帧](../video-frame-extraction/SKILL.md) 和 [连续性结果](../video-motion-continuity/SKILL.md)。核对目标、机位、时基和完整支撑帧。抖动、变焦或移动段未完成校正与检核时暂停定量换算。
2. 按 [标点](../../../methods/feature-points.md) 与 [几何检验](../../../methods/geometry.md) 登记全部可见帧。记录纵向间距、来源和误差，缺测保留原因。
3. 同轨迹前后点用 [SOP-01](../../../methods/monitor/sop-01.md)，逐帧以 A 定线，复核 B 前后帧。短段局部比例稳定用 [SOP-02](../../../methods/monitor/sop-02.md)，复核起止帧及尺度。两法可切换、共享坐标、分开计算。时间或尺度不足时实速留空。
4. 按 [复核页](../../../templates/review.md) 交付测速复核.html，按 [字段](../../../shared/data-contract.md) 回填主方法。逐项检查距离修改、共享点、曲线、选段、撤销、导出和离线重开。按 [质控](../../../shared/quality-control.md) 复算。
