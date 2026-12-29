# 任务调度

先读 [统一交付规范](shared/delivery.md)，用 [填写样板](templates/output-example.md) 对照输出。除用户明确调整外，沿用固定目录、文件名、字段、控件顺序和答复结构。不要增加报告、教程、第二套表格或自选面板。

- 视频信息、选段或提帧调用 [01](.agents/skills/video-frame-extraction/SKILL.md)。仅查文件信息时只输出七行 info.txt。
- 连续性分析调用 [02](.agents/skills/video-motion-continuity/SKILL.md)，缺少基础数据时先执行 01。
- 完整测速先 01、再 02，监控走 [03](.agents/skills/monitor-speed/SKILL.md)，行车记录仪走 [04](.agents/skills/dashcam-speed/SKILL.md)。多来源分开处理。

各技能可独立调用。核对原片哈希、视频流、全局帧号、范围和时间依据后复用上游结果，只补缺项。按 [字段约定](shared/data-contract.md) 串行更新同一逐帧表。

原片只读，案件材料存放在仓库外，不上传。仅清理本次临时文件。由鉴定人选段和形成意见。答复简列交付链接和影响使用的限制。

完整任务按 [交付规范](shared/delivery.md) 逐阶段更新摘要和同一份主表。连续性图、测速页与信息文件分开。交付前检查衍生文件是否与主表同一版本。

用户明确跳过 02 时直接从 01 进入指定测速技能，仍核查 PTS。真实检材的工作区、缓存、浏览器配置、备份与结果全部隔离在原视频目录内。禁用网络、同步和外部资源。不得把案件名称、路径、帧图、测量值或日志带入仓库。
