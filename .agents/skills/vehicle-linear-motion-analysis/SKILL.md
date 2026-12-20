---
name: vehicle-linear-motion-analysis
description: 根据同侧等高特征点的逐帧坐标，匹配前后轮心通过同一位置的时间，绘制直线平移车辆的平均速度曲线。
---

# 车辆直线运动分析

先读 references/delivery.md。读取 references/linear.md。输入为用户指定车辆的逐帧坐标、时间依据及可选实际纵向间距。坐标定位独立于本模块，已有可靠坐标时直接计算。

1. 自动检查共同轨迹和有效片段，按直线平移建模。匀速是可检验假设，允许变速。无需常规人工逐帧确认。
2. 对共同覆盖区逐点匹配，记录到达时刻和插值误差指标。时间未验证时仅输出帧间隔趋势。转弯、侧翻、明显形变等片段标记不适用，留给空间重建。
3. 生成车辆运动状态分析.png，更新 info.txt。在逐帧数据.csv 的到达帧行写像素速度，前点起始帧行写通过时间和实际平均速度。模型不适用时不出图并说明原因。

## 执行

在含 vva/ 的仓库根目录调用，先看 README.md 的安装和输入说明。示例坐标、文件名与数值必须替换为本任务数据。先利用已有材料确定参数，缺少必要依据时不得虚构。

```sh
python -m vva motion cases/video_143215-143220 --points points.csv
python -m vva check cases/video_143215-143220
```

坐标输入格式和计时等级见 references/linear.md。只有时间依据已核实才带 --verified-pts。用户提供实际间距且适用时另加 --length 米数。
