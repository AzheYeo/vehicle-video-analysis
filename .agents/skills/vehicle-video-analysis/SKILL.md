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