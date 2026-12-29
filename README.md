# 视频测速技能库

[固定输出结构](shared/delivery.md) · [弱透视交付样板](templates/output-example.md) · [63 列主表](templates/frames.csv) · [三图页面骨架](templates/two-point.html)

仓库维护四个技能及配套模板、参考资料和校验工具。案件和生成结果留在本地。

完整测速先提取数据，再检查连续性，最后按视频来源选择 03 或 04。四个技能均可独立调用。

| 技能 | 任务 | 交付 |
|---|---|---|
| [01 视频信息提取](.agents/skills/video-frame-extraction/SKILL.md) | 文件信息、选段、提帧、PTS 与 OSD | info.txt（前七行固定）、原帧、逐帧数据.csv |
| [02 视频连续性分析](.agents/skills/video-motion-continuity/SKILL.md) | 同点稀疏光流、PTS 校正、全区间单曲线 | 运动连续性分析.png、回填原表 |
| [03 监控测速](.agents/skills/monitor-speed/SKILL.md) | [双参考点过线法](methods/monitor/two-point.md)、[单应矩阵透视变换法](methods/monitor/sop-05.md) | 交互复核 HTML、回填原表 |
| [04 行车记录仪测速](.agents/skills/dashcam-speed/SKILL.md) | [本车、目标车与相对运动](methods/dashcam/README.md)，[道路标线过线法](methods/dashcam/道路标线过线法.md) | 交互复核 HTML、时间与参照依据 |

只取七行信息可运行 `python tools/info.py 原片.mp4 新交付目录`，需 FFprobe。

[调度](AGENTS.md) · [交付](shared/delivery.md) · [字段](shared/data-contract.md) · [验收](checks/acceptance.md)

完整分析按 [信息模板](templates/report.md) 追加摘要。用 `python checks/verify.py 交付目录/info.txt` 检查文件头，用 `python checks/check_delivery.py 交付目录` 核对提帧、倍率与逐帧主表。
