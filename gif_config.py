# gif_config.py - 简化版GIF压缩配置
CONFIG = {
    # ===== 文件路径设置 =====
    "input_file": r"E:\pandy_work\github\PD_python to gif\input\9d0b6a4f628521edd6ed8328e66365d5.mp4",
    "output_file": r"output\result_3.gif",
    
    # ===== 压缩设置 =====
    "target_size": "10M",          # 目标文件大小: 如 "5M", "500K", "1G" 或 "no_limit"
    "compression_level": "low", # 压缩程度: "low"轻度 "medium"中度 "high"重度
    
    # ===== 清晰度设置 =====
    "size_scale": 1.0,            # 尺寸缩放: 1.0保持原始, 0.8缩小到80%, 0.5缩小一半
    "frame_skip": 2,              # 跳帧数量: 1不跳帧, 2保留一半帧数, 3保留1/3帧数
}
