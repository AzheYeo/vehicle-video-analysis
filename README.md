# 车辆视频分析

按画面时间提取事故片段，在同一张逐帧表中复核视频连续性和车辆直线运动状态。三个入口位于 .agents/skills，使用同一套 Python 程序。请保留完整仓库并在仓库根目录执行。

## 交付目录

```text
事故现场监控_143215-143220/
├── info.txt
├── 逐帧数据.csv
├── 运动连续性分析.png
├── 车辆运动状态分析.png
├── frames/
└── sources/
```

第一步只出 TXT、CSV 和两个目录。其余两步按需各出一张图，顺序可换。每次回填原表，保留其他阶段的字段。原始数据和复算材料在 sources 下，工作文件和坐标输入也放在其中或任务目录外。一个任务一次只处理一辆目标车，避免并发写同一目录。

## 环境

Python 3.10+，PATH 中可调用 ffmpeg 和 ffprobe（支持 -fps_mode），绘图需中文字体如 Noto Sans CJK 或微软雅黑。自动读秒另装 Tesseract 和 eng 语言数据。可直接导入现成 OSD 结果。示例坐标及尺寸均需按画面替换。

```sh
python -m pip install -r requirements.txt
python -m vva --help
```

### 1 · video-frame-extraction

```sh
python -m vva extract 事故现场监控.mp4 14:32:15 14:32:20 --roi 20 30 200 40
```

ROI 是未旋转原始图像时钟的左上角 x y 宽 高。按显示秒闭区间提取，包含 15 秒到 20 秒共六个秒值。--osd osd.csv 可替代或逐帧覆盖 OCR，列为 frame,osd，例如 1001,14:32:15。提供区间外前后边界读数。--stream 选择第几路视频，从 0 计。明确按进度条秒数提取时用 python -m vva extract video.mp4 80 85 --player。输出位置由 --output 指定，默认当前目录，已有任务不覆盖。

### 2 · video-motion-continuity

```sh
python -m vva continuity 事故现场监控_143215-143220 --box 630 410 110 60
```

首帧车身纹理框用 x y 宽 高。也可以用 --points points.csv 代替 --box。默认局部最小有效投影位移为参照。--reference 1012 以全局第 1011→1012 帧为参照。仅在复核峰值跨度后加 --correct 做整数间隔修正，按需加 --period 8 查看候选周期。门槛是可调工程参数，运动峰不能单独认定删帧。

### 3 · vehicle-linear-motion-analysis

输入为已定位的逐帧同侧前后轮心或其他符合条件的特征点。第一列为全局帧号，后四列为前点与后点的原图像素坐标。下例仅示意格式。

```csv
frame,ax,ay,bx,by
1001,520.3,610.2,410.2,604.1
1002,531.6,610.8,421.4,604.7
```

```sh
python -m vva motion 事故现场监控_143215-143220 --points points.csv --verified-pts --length 2.70
python -m vva check 事故现场监控_143215-143220
```

只有核实展示时间可用后才传 --verified-pts。省略间距时按几何中点绘制 px/s，时间未核实时只给 px/帧。间距用米，km/h 为同位置先后通过法得到的区间平均速度。只处理固定机位、同向直线平移和共同轨迹。无可靠数据时不给出实际车速。更换分析车辆前保存已有任务或另建任务。

## 验证

```sh
python -m unittest discover -s tests -v
```

测试使用合成视频，需 FFmpeg 提供 libx264、FFV1。实读 OSD 测试需 Tesseract 和 DejaVuSansMono。参考 [交付字段](.agents/skills/video-frame-extraction/references/delivery.md)、[峰值判定](.agents/skills/video-motion-continuity/references/anomaly-decision.md)、[直线运动模型](.agents/skills/vehicle-linear-motion-analysis/references/linear.md)。
