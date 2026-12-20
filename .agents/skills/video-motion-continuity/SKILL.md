---
name: video-motion-continuity
description: 分析指定区间严格相邻画面的运动峰值与展示时间间隔，修正秒内序号。按需检查周期稳定性。
---

# 视频运动连续性复核

先读 references/delivery.md。读取 references/motion-analysis.md、references/anomaly-decision.md 和 references/analysis-data-contract.md。需要跟踪时再读 references/technology-stack.md。

1. 加载基础版和原帧。默认分析已选事故前区间，用户指定的帧、帧对、目标和范围优先。单帧指到达该帧的变化。
2. 独立测量图像运动及展示时间。先检查质量，再判 peak，最后比较两维。仅在要求稳定性分析时启动周期统计。
3. 从基础版计算本阶段字段，更新 info.txt、逐帧数据.csv 和运动连续性分析.png，保留原始帧与基础数据。不凭峰值认定删帧、处理软件或实际车速。

## 执行

在含 vva/ 的仓库根目录调用，先看 README.md 的安装和输入说明。示例坐标、文件名与数值必须替换为本任务数据。先利用已有材料确定参数，缺少必要依据时不得虚构。

```sh
python -m vva continuity cases/video_143215-143220 --points points.csv
python -m vva check cases/video_143215-143220
```

无双点坐标时可用 --box x y w h 在首帧指定紧致目标。确认参照及异常跨度满足修正条件后使用 --correct。只在用户要求周期复核时加 --period k。
