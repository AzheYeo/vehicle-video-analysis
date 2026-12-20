---
name: video-motion-continuity
description: 分析指定区间严格相邻画面的运动峰值与展示时间间隔，修正秒内序号。按需检查周期稳定性。
---

# 视频运动连续性复核

先读 references/delivery.md。读取 references/motion-analysis.md、references/anomaly-decision.md 和 references/analysis-data-contract.md。需要跟踪时再读 references/technology-stack.md。

1. 加载基础版和原帧。默认分析已选事故前区间，用户指定的帧、帧对、目标和范围优先。单帧指到达该帧的变化。
2. 独立测量图像运动及展示时间。先检查质量，再判 peak，最后比较两维。仅在要求稳定性分析时启动周期统计。
3. 从基础版计算本阶段字段，更新 info.txt、逐帧数据.csv 和运动连续性分析.png，保留原始帧与基础数据。不凭峰值认定删帧、处理软件或实际车速。

## 默认由当前 AI 看图标注

先复用同任务、同车辆的可靠坐标。否则由能看图的助手按全局帧序逐张查看 frames/ 原图，执行标注，不把点选任务交给用户。无需在电脑运行视觉模型或开启光流。只处理用户指定的事故片段。不自行调用外部识别服务。看不到图像时报告限制，不伪造坐标。

固定同一辆车及两个明确的车身位置。用户指定优先，直线匹配须同侧等高、沿行驶方向排列，A 在前、B 在后。角点可用车窗边缘与腰线的交点等。不要跟随轮辋纹理。小目标可逐帧放大裁切，按裁切偏移和缩放比例还原原图左上角像素坐标。看不清时用 null 并写 reason。不得以插值冒充实测。分批核对点位身份、首尾帧与突变帧，合并为 sources/marks.json，每张图对应一条。以下仅示意一条。

```json
{"target":"白色轿车","a":"前轮心","b":"后轮心","frames":[{"file":"frames/frame_1001.png","size":[1920,1080],"a":[520,610],"b":[410,604]}]}
```

运行 python -m vva annotate 任务目录 任务目录/sources/marks.json。将打印的 points.csv 路径传给 continuity 和 motion 的 --points，并用 --target 指定相同车名。导入器只检查完整性、尺寸、越界、来源及坐标文件哈希，不能证明视觉定位精度。坐标不可靠时不作实际速度推断。只有明确选择光流才安装 opencv-python-headless，备选命令 python -m vva track 任务目录 --anchor 1001 --xy 520 610 410 604。

## 机位与选点

先读仓库 VIDEO.md。默认 unknown。监控确认固定后用 fixed，行车记录仪用 dashcam。移动机位不得照搬固定双点测速。对指定车辆先逐帧定位，再选区间。几何不合格时可保留像素轨迹，不给实际速度。

## 执行

在含 vva/ 的仓库根目录调用，先看 README.md 的安装和输入说明。示例坐标、文件名与数值必须替换为本任务数据。先利用已有材料确定参数，缺少必要依据时不得虚构。

```sh
python -m vva continuity cases/video_143215-143220 --points points.csv
python -m vva check cases/video_143215-143220
```

明确选择光流时可用 --box x y w h 在首帧指定紧致目标。确认参照及异常跨度满足修正条件后使用 --correct。只在用户要求周期复核时加 --period k。
