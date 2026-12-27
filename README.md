# 视频测速

每个原片一份 [info.txt](templates/info.txt)，只有七行，可全选复制。完整测速依次执行三步。

1. [选段与提取](.agents/skills/video-frame-extraction/SKILL.md) · 原帧与逐帧数据.csv
2. [运动连续性](.agents/skills/video-motion-continuity/SKILL.md) · 对照运动和时间，出图并回填原表
3. [测速与复核](.agents/skills/video-speed/SKILL.md) · 回填车速，在 [HTML](templates/review.md) 中修点、选段

| 任务 | 入口 |
|---|---|
| 只取视频信息 | `python tools/info.py 原片.mp4 交付目录`（需 FFprobe） |
| 固定监控，已知距离求时间 | [SOP-01 双点过线](methods/monitor/sop-01.md) |
| 固定监控，已知时间求距离 | [SOP-02 帧间位移](methods/monitor/sop-02.md) |
| 行车记录仪 | [本车、目标车与相对运动](methods/dashcam/README.md) · 定量方法待补充 |

[工作流程](.agents/skills/video-speed/SKILL.md) · [交付](shared/delivery.md) · [验收](checks/acceptance.md)

测速页由助手结合原片生成。运行 `python checks/verify.py 交付目录/info.txt` 核对字段与算例。
