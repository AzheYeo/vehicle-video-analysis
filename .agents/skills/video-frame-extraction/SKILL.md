---
name: video-frame-extraction
description: 按画面 OSD 起止秒闭区间提取视频帧、文件摘要和逐帧时间数据，也支持明确指定播放器时间。
---

# 视频帧与基础数据提取

先读 references/delivery.md。读取 references/output-schema.md 和 references/technology-stack.md。

1. 接收原视频和起止时间。时间默认指画面 OSD，明确说进度条时才按播放器定位。两端都包含，同秒即取整秒。只在文件、范围缺失或存在多段同名时刻无法消歧时询问。
2. 核对视频流、全片显示序号和时间来源。解码边界外的必要帧，确认起止秒。不得用标称帧率换算帧号。OSD 不可靠时说明缺口，未经指定不静默切换时钟。
3. 执行探测、帧提取、像素校验和统计，冻结基础版。只交付 info.txt、逐帧数据.csv、frames/、sources/。此阶段不判断运动异常或实际车速。

## 机位与选点

先读仓库 VIDEO.md。默认 unknown。监控确认固定后用 fixed，行车记录仪用 dashcam。移动机位不得照搬固定双点测速。对指定车辆先逐帧定位，再选区间。几何不合格时可保留像素轨迹，不给实际速度。

## 执行

在含 vva/ 的仓库根目录调用，先看 README.md 的安装和输入说明。示例坐标、文件名与数值必须替换为本任务数据。先利用已有材料确定参数，缺少必要依据时不得虚构。

```sh
python -m vva extract video.mp4 14:32:15 14:32:20 --camera fixed --roi 20 30 200 40 --output cases
python -m vva check cases/video_143215-143220
```

查看原始解码截图，框住时分秒，排除日期。已有逐帧读数时用 --osd osd.csv。若用户明确指定播放器区间，传相对秒数和 --player。
