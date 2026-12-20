# 探测和定位

vva/extract.py 以视频流序号 --stream 选择视频，默认第 0 路。禁止用封面流。ffprobe 分别保存 format、streams 与显示帧，DTS 等留在原始 JSON。需要检查原始包时再执行 ffprobe -show_packets，按数据包顺序解释 DTS，输出存 sources/extraction。不得用显示帧 pkt_dts 代替包顺序。

FFmpeg 禁用自动旋转，按原编码方向全片解码，-fps_mode passthrough 输出 rgb24，不加 -r、fps 或补帧。核对帧数和尺寸，再按全局索引选取 PNG。SHA-256 比较同一解码配置下完整 RGB 字节，像素不同仍有可能只改变了 OSD。

OSD 的 --roi 为未旋转原始画面左上角 x y 宽 高。默认本地 Tesseract 单行时分秒 OCR，保留原文及采用值。也可提供 PaddleOCR 或人工校对后的 UTF-8 CSV，列 frame,osd。两者同时传入时指定帧读数优先。应覆盖目标全部帧和前后至少一帧，先检查跳秒画面，禁止用帧率生成读数。重复区段、边界缺失、倒退或跳秒须定位原因。跨午夜分段。截断边界标记不完整。

相对展示时间 = 当前 PTS − 首个显示帧 PTS，按整数 time_base 计算，缺失只用 best_effort_timestamp 辅助定位。绝不覆盖原始 PTS。播放器偏移时回到 OSD 定位。
