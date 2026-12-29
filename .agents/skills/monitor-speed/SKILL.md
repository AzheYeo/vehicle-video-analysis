---
name: monitor-speed
description: 监控视频测速。仅用双参考点过线法或单应矩阵透视变换法计算区间均速，生成可修点的离线复核页并回填逐帧 CSV。
---

# 03 监控测速

生成文件前读取 [统一交付规范](../../../shared/delivery.md) 和 [填写样板](../../../templates/output-example.md)。按本次执行阶段取用对应部分，不复制样例数值。

1. 复用 [原帧](../video-frame-extraction/SKILL.md) 和已有的 [连续性结果](../video-motion-continuity/SKILL.md)。核对目标、机位、时基和完整支撑帧。抖动、变焦或移动段未完成校正与检核时暂停定量换算。
2. 按 [标点](../../../methods/feature-points.md) 和 [几何检验](../../../methods/geometry.md) 核对条件，仅允许以下两法。
   - [双参考点过线法](../../../methods/monitor/two-point.md)。A（前）定竖线，B（后）允许在线。距离可后填。按指定范围逐帧配对，三帧复核。
   - [SOP-05 单应矩阵透视变换法](../../../methods/monitor/sop-05.md)。路面可标定且检核通过。跟踪同一轮胎接地点，按地面轨迹与时间计算，原片与俯视图联动。
3. 两法均可用时独立计算，分别保存轮心和接地点，禁止混用或平均合并。条件均不足时保留原始观测及缺测原因，实速留空。
4. 按 [复核页](../../../templates/review.md) 交付起帧-末帧_方法名_交互复核.html，按 [字段](../../../shared/data-contract.md) 回填主方法。逐项检查距离修改、共享点、曲线、选段、撤销、导出和离线重开。按 [质控](../../../shared/quality-control.md) 复算。

5. 只显示本次采用的方法，按 [浅色页面规范](../../../templates/review.md) 检查桌面和窄屏。将依据与限制写入 [信息摘要](../../../templates/report.md)。跳过连续性检验时明确记录未执行。写回后重读核对，不更改范围外行及已保存的人工复核信息。
