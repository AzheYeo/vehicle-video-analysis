# 统一交付规范

在原片目录下按 `原视频主名_HHMMSS-HHMMSS` 建目录，保留完整主名，取 OSD 首末秒，含首尾。只有帧号时用 `原视频主名_帧起号-帧末号`。播放器区间显式标记 player。未指定范围且只取信息时用原视频主名。按下表累积，已有成果核验后复用。

| 条件 | 固定输出 |
|---|---|
| 只取信息 | info.txt，恰好七行 |
| 01 提取 | [info.txt](../templates/report.md)、[逐帧数据.csv](../templates/frames.csv)、frames/frame_全局帧号.png、sources/视频流原始数据.json、sources/逐帧原始数据.json。有 OSD 时加 sources/OSD边界复核.png |
| 02 执行 | 运动连续性分析.png、sources/光流测量记录.json。跳过则标记未执行，不造图或填假数据 |
| 03 或 04 | 起帧-末帧_方法名_交互复核.html。使用当前测速范围，不改变原提取范围 |
| 用户导出 | 起帧-末帧_方法名_复核_A帧号.png、起帧-末帧_方法名_交互副本.html |

帧图用本段最大帧号位数补零。原片只读。全流程只有根目录一份逐帧数据.csv，读取 [字段契约](data-contract.md)。先保留原记录，修订按帧号合并。源证据和必要备份归入 sources/。临时文件、浏览器缓存与运行日志不交付。

双参考点页面复用 [结构骨架](../templates/two-point.html)，遵守 [页面与 PNG 规范](../templates/review.md)。参照 [填写样板](../templates/output-example.md) 排版。样例参数、抽帧范围、距离和结论都不能作为缺省值。其他方法只替换方法专用面板。

交付前核对 [验收清单](../checks/acceptance.md)。回复只给已生成的本地链接、实际区间和帧数、必要限制。没有核实的条件不声称通过。
