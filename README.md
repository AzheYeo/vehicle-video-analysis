# 视频测速与运动分析

监控视频与行车记录仪的分析规范。使用能查看原帧、调用本地工具的助手，按 [工作约定](AGENTS.md) 执行。

## 从任务开始

1. [提取基础数据](.agents/skills/video-frame-extraction/SKILL.md) · 核对视频、机位、帧号和时间。已有同源数据可复用。
2. 按需执行 [连续性检验](.agents/skills/video-motion-continuity/SKILL.md) 或 [车辆运动分析](.agents/skills/vehicle-motion-analysis/SKILL.md)，两者独立。
3. [复核交付](shared/delivery.md) · 人工修点、选段，按 [验收清单](checks/acceptance.md) 复算。

## 固定监控测速

| 方法 | 计算依据 | 复核画面 |
|---|---|---|
| [SOP-01 双点过线](methods/sop-01.md) | 定距离，求时间 | A 定线，B 过线前后 |
| [SOP-02 帧间位移](methods/sop-02.md) | 定时间，求距离 | 起止帧与局部比例尺 |

先核对 [标点](methods/feature-points.md) 和 [几何条件](methods/geometry.md)。移动机位单独处理。

## 交付

- [info.txt](templates/info.txt) 前七行必填，随后写分析摘要。
- [逐帧数据.csv](templates/frames.csv) 保留统一表头，按 [字段约定](shared/data-contract.md) 回填。
- [测速复核.html 规范](templates/review.md) 统一查看距离、曲线、参数和复核图。

运行 `python checks/verify.py` 检查规范。追加本地 info.txt 路径可检查首七行。
