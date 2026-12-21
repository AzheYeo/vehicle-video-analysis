# 监控视频与行车记录仪分析

本仓库仅提供工作规范。让能查看原始帧、调用本地工具的模型在完整仓库内工作。先读 [工作约定](AGENTS.md)，按检材选择工具并临时实现，无固定程序或安装入口。

| 任务 | 直接给模型的例子 |
|---|---|
| [基础提取](.agents/skills/video-frame-extraction/SKILL.md) | 提取监控画面 14:32:15 至 14:32:20，含首尾两秒 |
| [连续性检验](.agents/skills/video-motion-continuity/SKILL.md) | 复核这段画面是否跳帧，比较不同车辆的运动峰和 PTS |
| [车辆运动状态](.agents/skills/vehicle-motion-analysis/SKILL.md) | 标注白车全程位置，绘制速度变化，保留全部可测位置供我选帧 |

```mermaid
flowchart TD
 A[原视频和时间范围] --> B[核对机位与画面时钟]
 B --> C[基础表与帧图]
 C --> D[按需检验采样连续性]
 C --> E[按需分析指定车辆]
 D --> F[同表回填与校验]
 E --> F
 F --> G[鉴定人复核与选帧]
```

详见 [交付目录](shared/delivery.md)、[逐帧字段](shared/data-contract.md)、[试片检查](examples/acceptance.md)。旧入口 vehicle-linear-motion-analysis 改为 vehicle-motion-analysis，通用调度由 AGENTS.md 承担。