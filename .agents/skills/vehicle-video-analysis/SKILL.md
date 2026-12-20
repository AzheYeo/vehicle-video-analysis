---
name: vehicle-video-analysis
description: 监控视频和行车记录仪的基础提取、疑似跳帧检验或指定车辆全程运动状态分析。由鉴定人选择测速帧。
---

# 通用入口

先读 README.md 与 VIDEO.md。只调度下列任务。业务类型限监控视频与行车记录仪，机位状态另行核实。不能用机位 unknown 表示第三种视频类型。

先调用 video-frame-extraction，已有同源同区间基础数据可直接复用。提取时明确 --camera fixed 或 dashcam，未确认则 unknown。时间默认按 OSD 闭区间。

用户怀疑跳帧时调用 video-motion-continuity，默认全区间分区光流，允许多目标接力。无需指定涉案车或执行速度分析。

用户要了解指定车辆运动状态或辅助选点时调用 vehicle-linear-motion-analysis。按全区间保留原图像素位置及可测速度，无需事先运行连续性分析。缺少已验证时间或尺度时降级。不得代替鉴定人挑选测速帧或认定事发速度。

两个分析按需分别运行。都需要时依次回填同一张表，不并发。完成后运行 python -m vva check CASE。
## AI 标注复核

每次 annotate 成功后，自动生成 sources/annotations/run-N/特征点复核/特征点复核_001.png 等。每页 5 行 × 5 列，按全局帧号先从上往下排完一列，再向右换列，每 25 帧换页，末页余格留空。青色 A、橙色 B 对应标注定义。逐格显示原图坐标、全局帧号、OSD 和 PTS。缺点显示原画和原因，保持帧序。局部缩放随车变化，只供检查点位，位移须用原始坐标计算。汇报时给出最新复核目录和页数。如发现错位，修正标注后重新导入并用新 points.csv 重算。
