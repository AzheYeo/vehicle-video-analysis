# 车辆视频分析

**统一入口** [视频分析与测速选点](VIDEO.md)。先看指定车辆全部帧位置和运动变化，再定测速区间。旧任务无机位字段按未知处理。以下固定机位示例需明确传 --camera fixed。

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
python -m vva extract 事故现场监控.mp4 14:32:15 14:32:20 --camera fixed --roi 20 30 200 40
```

ROI 是未旋转原始图像时钟的左上角 x y 宽 高。按显示秒闭区间提取，包含 15 秒到 20 秒共六个秒值。--osd osd.csv 可替代或逐帧覆盖 OCR，列为 frame,osd，例如 1001,14:32:15。提供区间外前后边界读数。--stream 选择第几路视频，从 0 计。明确按进度条秒数提取时用 python -m vva extract video.mp4 80 85 --player。输出位置由 --output 指定，默认当前目录，已有任务不覆盖。

## 仅车辆运动状态分析默认由 AI 标点

先复用同任务、同车辆的可靠坐标。否则由能看图的助手按全局帧序逐张查看 frames/ 原图，执行标注，不把点选任务交给用户。无需在电脑运行视觉模型或开启光流。只处理用户指定的事故片段。不自行调用外部识别服务。看不到图像时报告限制，不伪造坐标。

固定同一辆车及两个明确的车身位置。用户指定优先，直线匹配须同侧等高、沿行驶方向排列，A 在前、B 在后。角点可用车窗边缘与腰线的交点等。不要跟随轮辋纹理。小目标可逐帧放大裁切，按裁切偏移和缩放比例还原原图左上角像素坐标。看不清时用 null 并写 reason。不得以插值冒充实测。分批核对点位身份、首尾帧与突变帧，合并为 sources/marks.json，每张图对应一条。以下仅示意一条。

```json
{"target":"白色轿车","a":"前轮心","b":"后轮心","frames":[{"file":"frames/frame_1001.png","size":[1920,1080],"a":[520,610],"b":[410,604]}]}
```

运行 python -m vva annotate 任务目录 任务目录/sources/marks.json。将打印的 points.csv 路径传给 motion 的 --points，并用 --target 指定相同车名。导入器只检查完整性、尺寸、越界、来源及坐标文件哈希，不能证明视觉定位精度。坐标不可靠时不作实际速度推断。默认依赖已含 CPU OpenCV，备选命令 python -m vva track 任务目录 --anchor 1001 --xy 520 610 410 604。

### 画面连续性 · 独立于指定车辆的速度分析

在仓库根目录运行。CASE 为第一阶段目录。三种入口任选一个。

```sh
python -m vva continuity CASE
python -m vva continuity CASE --roi 80 240 400 220 --roi 650 210 300 200
python -m vva continuity CASE --targets CASE/sources/boxes.json
```

默认 CPU 光流每帧重新分区取点，不必等涉案车出现。--roi 为可重复的固定矩形，按左上角 x y 宽 高。用 --exclude x y 宽 高 排除时钟、遮罩、发动机盖等，可重复。区域编号只代表画面位置。行车记录仪优先路面、静态设施，避开雨刮器、反光与近景遮挡。缺乏稳定运动时保留 PTS 分析。

用户点名参照车辆时，由视觉助手逐帧圈出同一车辆的纹理区域，按全局帧号保存 JSON。看不清则省略该车，禁止跨车复用 ID。可接力，交接处尽可能重合至少三个帧对。示例仅示意格式。

```json
{"101":{"A":[40,70,130,60]},"102":{"A":[45,70,130,60],"B":[600,90,100,50]},"103":{"B":[596,90,100,50]}}
```

单车短片段也可用 --box 指定首帧跟随框，或 --points 导入已有双点表。只有这两个兼容模式接受 --reference 与局部 --window。以上入口均默认只标候选。固定机位在排除遮挡、真实变速、背景干扰后按需 --correct。移动或未知机位禁用该开关。--period k 仅在需要时统计周期相位。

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

## AI 标注复核

每次 annotate 成功后，自动生成 sources/annotations/run-N/特征点复核/特征点复核_001.png 等。每页 5 行 × 5 列，按全局帧号先从上往下排完一列，再向右换列，每 25 帧换页，末页余格留空。青色 A、橙色 B 对应标注定义。逐格显示原图坐标、全局帧号、OSD 和 PTS。缺点显示原画和原因，保持帧序。局部缩放随车变化，只供检查点位，位移须用原始坐标计算。汇报时给出最新复核目录和页数。如发现错位，修正标注后重新导入并用新 points.csv 重算。
