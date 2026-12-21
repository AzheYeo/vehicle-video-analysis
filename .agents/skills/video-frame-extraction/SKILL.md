---
name: video-frame-extraction
description: 按监控或行车记录仪画面 OSD 闭区间提取帧图、摘要和逐帧表。
---

# 视频基础数据提取

先读仓库根目录 AGENTS.md 及 shared 下全部规范。依次阅读 [参考说明](references/timestamp.md)、[参考说明](references/extraction.md)。

确认视频和区间 → 核对视频流和实际机位 → 建立全局显示顺序 → 校准画面时间 → 导出帧图和原始读数 → 生成报告摘要和唯一基础表。

仅执行提取时不生成分析图，不判断跳帧、删帧或车速。