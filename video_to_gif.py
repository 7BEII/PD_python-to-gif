#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频/GIF转换工具
支持视频转GIF和GIF压缩，通过配置文件控制参数
"""

import json
import os
import sys
import importlib.util
from pathlib import Path
from PIL import Image, ImageSequence
import cv2
import imageio
import numpy as np


class VideoToGifConverter:
    def __init__(self):
        """
        初始化转换器
        """
        self.config = self.load_config()
        
    def load_config(self):
        """加载简化配置"""
        try:
            # 尝试导入配置文件
            from gif_config import CONFIG
            simple_config = CONFIG
            
            # 转换为内部配置格式
            config = {
                "input_path": simple_config.get("input_file", ""),
                "output_path": simple_config.get("output_file", "output_compressed.gif"),
                "max_size": simple_config.get("target_size", "10M"),
                "resolution_scale": simple_config.get("size_scale", 0.8),
                "fps_reduction_factor": simple_config.get("frame_skip", 2),
                "compression_level": simple_config.get("compression_level", "medium"),
                "default_fps": simple_config.get("default_fps", 10)
            }
            
            # 根据压缩程度设置详细参数
            compression_level = simple_config.get("compression_level", "medium")
            
            if compression_level == "low":
                config.update({"dithering": True, "color_palette_size": 256})
            elif compression_level == "medium":
                config.update({"dithering": True, "color_palette_size": 200})
            elif compression_level == "high":
                config.update({"dithering": False, "color_palette_size": 128})
            
            print("✅ 配置文件加载成功")
            return config
            
        except ImportError:
            print("❌ 未找到 gif_config.py 配置文件")
            sys.exit(1)
        except Exception as e:
            print(f"❌ 配置加载失败: {e}")
            sys.exit(1)

    def get_default_config(self):
        """获取默认配置"""
        return {
            "input_path": "",
            "output_path": "output.gif",
            "max_size": "10M",
            "resolution_scale": 0.8,
            "fps_reduction_factor": 2,
            "quality_priority": "balanced",
            "dithering": True,
            "color_palette_size": 200,
            "optimization_method": "auto",
            "default_fps": 10
        }

    def show_config_explanation(self):
        """显示配置参数说明"""
        print("\n" + "=" * 60)
        print("           配置参数说明")
        print("=" * 60)
        print("📁 文件设置:")
        print("   input_file    - 输入GIF文件路径")
        print("   output_file   - 输出文件路径")
        print()
        print("📏 压缩设置:")
        print("   target_size   - 目标文件大小")
        print("                   例: '5M'=5MB, '500K'=500KB, 'no_limit'=不限制")
        print("   compression_level - 压缩程度")
        print("                   'low'=轻度(高质量), 'medium'=中度, 'high'=重度(小文件)")
        print()
        print("🎬 质量设置:")
        print("   size_scale    - 尺寸缩放比例")
        print("                   1.0=原始大小, 0.8=缩小到80%, 0.5=缩小一半")
        print("   frame_skip    - 跳帧数量")
        print("                   1=不跳帧, 2=保留一半帧, 3=保留1/3帧数")
        print("=" * 60)

    def create_config_interactively(self):
        """交互式创建配置文件"""
        print("\n" + "🛠️" * 20)
        print("  交互式配置生成器")
        print("🛠️" * 20)
        
        config = {}
        
        # 输入文件
        while True:
            input_file = input("\n请输入GIF文件路径 (拖拽文件到这里): ").strip().strip('"')
            if os.path.exists(input_file):
                config["input_file"] = input_file
                break
            else:
                print("❌ 文件不存在，请重新输入")
        
        # 输出文件
        default_output = "output_compressed.gif"
        output_file = input(f"\n输出文件名 (默认: {default_output}): ").strip() or default_output
        config["output_file"] = output_file
        
        # 目标大小
        print("\n📏 选择目标文件大小:")
        print("1. 1MB")
        print("2. 5MB") 
        print("3. 10MB")
        print("4. 不限制")
        print("5. 自定义")
        
        size_choice = input("请选择 (1-5): ").strip()
        size_map = {"1": "1M", "2": "5M", "3": "10M", "4": "no_limit"}
        
        if size_choice == "5":
            custom_size = input("请输入大小 (如: 3M, 500K): ").strip()
            config["target_size"] = custom_size
        else:
            config["target_size"] = size_map.get(size_choice, "10M")
        
        # 压缩程度
        print("\n️ 选择压缩程度:")
        print("1. 轻度压缩 (高质量，文件较大)")
        print("2. 中度压缩 (平衡质量和大小)")
        print("3. 重度压缩 (小文件，质量一般)")
        
        comp_choice = input("请选择 (1-3): ").strip()
        comp_map = {"1": "low", "2": "medium", "3": "high"}
        config["compression_level"] = comp_map.get(comp_choice, "medium")
        
        # 尺寸缩放
        print("\n📐 选择尺寸缩放:")
        print("1. 保持原始大小")
        print("2. 缩小到 80%")
        print("3. 缩小到 50%")
        print("4. 自定义")
        
        scale_choice = input("请选择 (1-4): ").strip()
        scale_map = {"1": 1.0, "2": 0.8, "3": 0.5}
        
        if scale_choice == "4":
            custom_scale = float(input("请输入缩放比例 (如: 0.7): "))
            config["size_scale"] = custom_scale
        else:
            config["size_scale"] = scale_map.get(scale_choice, 0.8)
        
        # 跳帧设置
        print("\n🎬 选择帧率降低:")
        print("1. 不跳帧 (保持原帧率)")
        print("2. 跳帧50% (保留一半帧数)")
        print("3. 跳帧67% (保留1/3帧数)")
        
        frame_choice = input("请选择 (1-3): ").strip()
        frame_map = {"1": 1, "2": 2, "3": 3}
        config["frame_skip"] = frame_map.get(frame_choice, 2)
        
        # 保存配置
        config["simple_mode"] = True
        
        self.save_config_file(config)
        print(f"\n✅ 配置已保存到 gif_config.py")
        return config

    def save_config_file(self, config):
        """保存配置文件"""
        config_content = '''# gif_config.py - 自动生成的GIF压缩配置
CONFIG = {
    # ===== 文件路径设置 =====
    "input_file": r"''' + config['input_file'] + '''",
    "output_file": r"''' + config['output_file'] + '''",
    
    # ===== 压缩设置 =====
    "target_size": "''' + config['target_size'] + '''",
    "compression_level": "''' + config['compression_level'] + '''",
    
    # ===== 质量设置 =====
    "size_scale": ''' + str(config['size_scale']) + ''',
    "frame_skip": ''' + str(config['frame_skip']) + ''',
    
    # ===== 简单模式 =====
    "simple_mode": True
}
'''
        
        with open('gif_config.py', 'w', encoding='utf-8') as f:
            f.write(config_content)
    
    def parse_size_limit(self, size_str):
        """
        解析大小限制字符串
        
        Args:
            size_str (str): 大小限制，如 "10M", "5MB", "none"
            
        Returns:
            int: 字节数，None表示无限制
        """
        if size_str.lower() == "none":
            return None
            
        size_str = size_str.upper().strip()
        multiplier = 1
        
        if size_str.endswith('KB'):
            multiplier = 1024
            size_str = size_str[:-2]
        elif size_str.endswith('MB') or size_str.endswith('M'):
            multiplier = 1024 * 1024
            size_str = size_str[:-2] if size_str.endswith('MB') else size_str[:-1]
        elif size_str.endswith('GB'):
            multiplier = 1024 * 1024 * 1024
            size_str = size_str[:-2]
            
        try:
            return int(float(size_str) * multiplier)
        except ValueError:
            print(f"无法解析大小限制: {size_str}")
            return None
    
    def get_file_size(self, file_path):
        """获取文件大小（字节）"""
        return os.path.getsize(file_path)
    
    def extract_frames_from_video(self, video_path):
        """
        从视频中提取帧
        
        Args:
            video_path (str): 视频文件路径
            
        Returns:
            list: PIL Image对象列表
            float: 原始帧率
        """
        cap = cv2.VideoCapture(video_path)
        frames = []
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        print(f"原始视频帧率: {fps:.2f} FPS")
        
        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # 跳过帧以减少帧率
            if frame_count % self.config['fps_reduction_factor'] == 0:
                # OpenCV使用BGR，PIL使用RGB，需要转换
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(frame_rgb)
                frames.append(pil_image)
                
            frame_count += 1
            
        cap.release()
        new_fps = fps / self.config['fps_reduction_factor']
        print(f"提取了 {len(frames)} 帧，新帧率: {new_fps:.2f} FPS")
        
        return frames, new_fps
    
    def extract_frames_from_gif(self, gif_path):
        """
        从GIF中提取帧
        
        Args:
            gif_path (str): GIF文件路径
            
        Returns:
            list: PIL Image对象列表
            float: 帧间延迟（毫秒）
        """
        gif = Image.open(gif_path)
        frames = []
        durations = []
        
        for i, frame in enumerate(ImageSequence.Iterator(gif)):
            if i % self.config['fps_reduction_factor'] == 0:
                frame = frame.convert('RGB')
                frames.append(frame)
                
                # 获取帧持续时间
                duration = frame.info.get('duration', 100)
                durations.append(duration * self.config['fps_reduction_factor'])
        
        avg_duration = sum(durations) / len(durations) if durations else 100
        fps = 1000 / avg_duration if avg_duration > 0 else 10
        
        print(f"从GIF提取了 {len(frames)} 帧，平均帧率: {fps:.2f} FPS")
        
        return frames, fps
    
    def resize_frames(self, frames, scale_factor):
        """
        调整帧的分辨率
        
        Args:
            frames (list): PIL Image对象列表
            scale_factor (float): 缩放因子
            
        Returns:
            list: 调整大小后的帧列表
        """
        if scale_factor == 1.0:
            return frames
            
        resized_frames = []
        original_size = frames[0].size
        new_size = (int(original_size[0] * scale_factor), 
                   int(original_size[1] * scale_factor))
        
        print(f"调整分辨率: {original_size} -> {new_size}")
        
        for frame in frames:
            # 使用LANCZOS算法获得更好的质量
            resized_frame = frame.resize(new_size, Image.Resampling.LANCZOS)
            resized_frames.append(resized_frame)
            
        return resized_frames
    
    def optimize_gif_quality(self, frames, fps):
        """
        优化GIF质量和大小
        
        Args:
            frames (list): PIL Image对象列表
            fps (float): 帧率
            
        Returns:
            list: 优化后的帧列表
        """
        # 根据压缩程度调整参数
        compression_level = self.config.get('compression_level', 'medium')
        
        if compression_level == "high":
            # 重度压缩 - 优先文件大小
            palette_size = min(self.config.get('color_palette_size', 128), 128)
        elif compression_level == "low":
            # 轻度压缩 - 优先质量
            palette_size = self.config.get('color_palette_size', 256)
        else:  # medium
            # 中度压缩 - 平衡模式
            palette_size = min(self.config.get('color_palette_size', 200), 200)
        
        # 生成全局调色板
        all_colors = []
        sample_step = max(1, len(frames) // 10)  # 采样帧来生成调色板
        
        for i in range(0, len(frames), sample_step):
            frame_array = np.array(frames[i])
            all_colors.extend(frame_array.reshape(-1, 3))
        
        # 使用K-means生成调色板（简化版本）
        all_colors = np.array(all_colors)
        if len(all_colors) > 10000:
            # 随机采样以提高速度
            indices = np.random.choice(len(all_colors), 10000, replace=False)
            all_colors = all_colors[indices]
        
        optimized_frames = []
        for frame in frames:
            # 转换为P模式以减少文件大小
            if self.config.get('dithering', True):
                # 使用抖动获得更好的视觉效果
                quantized_frame = frame.quantize(colors=palette_size, dither=Image.Dither.FLOYDSTEINBERG)
            else:
                quantized_frame = frame.quantize(colors=palette_size)
            
            optimized_frames.append(quantized_frame)
        
        print(f"优化完成，使用 {palette_size} 色调色板")
        return optimized_frames
    
    def save_gif(self, frames, output_path, fps):
        """
        保存GIF文件
        
        Args:
            frames (list): PIL Image对象列表
            output_path (str): 输出路径
            fps (float): 帧率
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        duration = int(1000 / fps)  # 毫秒
        
        # 保存GIF
        frames[0].save(
            output_path,
            save_all=True,
            append_images=frames[1:],
            duration=duration,
            loop=0,
            optimize=True
        )
        
        print(f"GIF已保存到: {output_path}")
        print(f"文件大小: {self.get_file_size(output_path) / 1024 / 1024:.2f} MB")
    
    def iterative_compression(self, frames, output_path, fps, max_size_bytes):
        """
        迭代压缩直到满足大小要求
        """
        current_frames = frames.copy()
        resolution_scale = self.config['resolution_scale']
        frame_skip = 1
        
        attempt = 1
        max_attempts = 10
        
        while attempt <= max_attempts:
            print(f"尝试 {attempt}/{max_attempts}: 分辨率缩放={resolution_scale:.2f}, 帧跳跃={frame_skip}")
            
            # 调整分辨率
            if resolution_scale < 1.0:
                test_frames = self.resize_frames(current_frames, resolution_scale)
            else:
                test_frames = current_frames
            
            # 跳过帧
            if frame_skip > 1:
                test_frames = test_frames[::frame_skip]
                test_fps = fps / frame_skip
            else:
                test_fps = fps
            
            # 优化质量
            optimized_frames = self.optimize_gif_quality(test_frames, test_fps)
            
            # 修复：使用正确的临时文件扩展名
            output_dir = Path(output_path).parent
            output_stem = Path(output_path).stem  # 不包含扩展名的文件名
            temp_path = output_dir / f"{output_stem}_temp_{attempt}.gif"
            
            # 确保输出目录存在
            output_dir.mkdir(parents=True, exist_ok=True)
            
            try:
                self.save_gif(optimized_frames, str(temp_path), test_fps)
                
                file_size = self.get_file_size(temp_path)
                
                if file_size <= max_size_bytes:
                    # 文件大小满足要求，移动到最终位置
                    import shutil
                    shutil.move(str(temp_path), output_path)
                    print(f"压缩成功！最终大小: {file_size / 1024 / 1024:.2f} MB")
                    return
                else:
                    # 删除临时文件
                    temp_path.unlink(missing_ok=True)
                    print(f"文件过大: {file_size / 1024 / 1024:.2f} MB > {max_size_bytes / 1024 / 1024:.2f} MB")
                    
            except Exception as e:
                print(f"保存临时文件失败: {e}")
                if temp_path.exists():
                    temp_path.unlink(missing_ok=True)
            
            # 调整参数
            if attempt <= max_attempts // 2:
                frame_skip += 1
            else:
                resolution_scale *= 0.9
                if resolution_scale < 0.3:
                    frame_skip += 1
                    resolution_scale = 0.3
            
            attempt += 1
        
        print("警告: 无法将文件压缩到指定大小以内，使用当前参数保存")
        # 如果所有尝试都失败，直接保存到目标路径
        try:
            self.save_gif(optimized_frames, output_path, test_fps)
            final_size = self.get_file_size(output_path)
            print(f"最终保存完成，文件大小: {final_size / 1024 / 1024:.2f} MB")
        except Exception as e:
            print(f"最终保存失败: {e}")
    
    def get_input_file(self):
        """
        智能获取输入文件路径
        按优先级检查：reduce_input文件夹 -> 配置文件路径 -> input文件夹
        
        Returns:
            str: 输入文件路径，如果未找到则返回None
        """
        # 1. 检查reduce_input文件夹
        reduce_input_folder = "reduce_input"
        if os.path.exists(reduce_input_folder):
            print(f"✓ 检测到 {reduce_input_folder} 文件夹")
            return reduce_input_folder
        
        # 2. 检查配置文件中的路径
        config_input = self.config.get('input_path', '')
        if config_input and os.path.exists(config_input):
            print(f"✓ 使用配置文件中的输入路径: {config_input}")
            return config_input
        
        # 3. 检查input文件夹
        input_folder = "input"
        if os.path.exists(input_folder):
            # 在input文件夹中查找视频文件
            video_files = self.find_video_files_in_folder(input_folder)
            if video_files:
                print(f"✓ 在 {input_folder} 文件夹中找到视频文件: {video_files[0]}")
                return video_files[0]
        
        return None
    
    def find_video_files_in_folder(self, folder_path):
        """
        在指定文件夹中查找视频文件
        
        Args:
            folder_path (str): 文件夹路径
            
        Returns:
            list: 找到的视频文件路径列表
        """
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.webm', '.gif']
        video_files = []
        
        try:
            for file_path in Path(folder_path).iterdir():
                if file_path.is_file() and file_path.suffix.lower() in video_extensions:
                    video_files.append(str(file_path))
        except Exception as e:
            print(f"扫描文件夹 {folder_path} 时出错: {e}")
        
        return sorted(video_files)
    
    def get_output_path(self):
        """
        智能获取输出路径
        
        Returns:
            str: 输出文件路径
        """
        # 如果输入是reduce_input文件夹，使用特殊输出路径
        input_path = self.get_input_file()
        if input_path == "reduce_input":
            output_path = os.path.join("output", "result_from_images.gif")
            print(f"✓ 图片序列模式，输出路径: {output_path}")
            return output_path
        
        # 使用配置文件中的输出路径
        config_output = self.config.get('output_path', 'output.gif')
        
        # 如果是相对路径，确保放在output文件夹中
        if not os.path.isabs(config_output):
            output_dir = "output"
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, os.path.basename(config_output))
        else:
            output_path = config_output
        
        print(f"✓ 输出路径: {output_path}")
        return output_path
    
    def process_images_from_folder(self, folder_path, output_path):
        """
        从文件夹中的图片序列创建GIF
        
        Args:
            folder_path (str): 包含图片的文件夹路径
            output_path (str): 输出GIF文件路径
        """
        # 支持的图片格式
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp']
        
        # 获取文件夹中的所有图片文件
        image_files = []
        folder = Path(folder_path)
        
        if not folder.exists():
            print(f"错误: 文件夹不存在 - {folder_path}")
            return
        
        for file_path in folder.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in image_extensions:
                image_files.append(file_path)
        
        if not image_files:
            print(f"错误: 在文件夹 {folder_path} 中未找到支持的图片文件")
            return
        
        # 按文件名排序
        image_files.sort(key=lambda x: x.name)
        
        print(f"找到 {len(image_files)} 张图片，开始处理...")
        
        # 加载所有图片
        frames = []
        for i, image_path in enumerate(image_files):
            try:
                img = Image.open(image_path)
                # 转换为RGB模式以确保兼容性
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                frames.append(img)
                if (i + 1) % 10 == 0 or i == len(image_files) - 1:
                    print(f"已加载图片 {i+1}/{len(image_files)}")
            except Exception as e:
                print(f"加载图片失败 {image_path.name}: {e}")
                continue
        
        if not frames:
            print("错误: 未能加载任何图片")
            return
        
        # 使用配置中的帧率，如果没有则使用默认值
        fps = self.config.get('default_fps', 10)
        print(f"使用帧率: {fps} FPS")
        
        # 解析大小限制
        max_size_bytes = self.parse_size_limit(self.config['max_size'])
        
        if max_size_bytes is None:
            print("无大小限制，直接转换...")
            # 调整分辨率
            if self.config['resolution_scale'] != 1.0:
                frames = self.resize_frames(frames, self.config['resolution_scale'])
            
            # 优化质量
            optimized_frames = self.optimize_gif_quality(frames, fps)
            
            # 保存GIF
            self.save_gif(optimized_frames, output_path, fps)
        else:
            print(f"目标大小限制: {self.config['max_size']}")
            # 使用迭代压缩
            self.iterative_compression(frames, output_path, fps, max_size_bytes)

    def convert(self):
        """主转换函数"""
        print("=" * 50)
        print("视频/GIF转换工具启动")
        print("=" * 50)
        
        # 智能获取输入文件
        input_path = self.get_input_file()
        
        if not input_path:
            print("错误: 未找到输入文件")
            print("请检查以下位置:")
            print("1. 配置文件中指定的input_path")
            print("2. reduce_input文件夹")
            print("3. input文件夹")
            return
        
        # 智能获取输出路径
        output_path = self.get_output_path()
        
        print(f"输入文件: {input_path}")
        print(f"输出文件: {output_path}")
        print("-" * 50)
        
        # 如果是图片文件夹，直接处理
        if input_path == "reduce_input":
            self.process_images_from_folder(input_path, output_path)
            return
        
        # 检查输入文件类型
        file_ext = Path(input_path).suffix.lower()
        
        if file_ext == '.gif':
            print("检测到GIF文件，开始处理...")
            frames, fps = self.extract_frames_from_gif(input_path)
        elif file_ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.webm']:
            print("检测到视频文件，开始处理...")
            frames, fps = self.extract_frames_from_video(input_path)
        else:
            print(f"不支持的文件格式: {file_ext}")
            return
        
        if not frames:
            print("错误: 未能提取到任何帧")
            return
        
        # 解析大小限制
        max_size_bytes = self.parse_size_limit(self.config['max_size'])
        
        if max_size_bytes is None:
            print("无大小限制，直接转换...")
            # 调整分辨率
            if self.config['resolution_scale'] != 1.0:
                frames = self.resize_frames(frames, self.config['resolution_scale'])
            
            # 优化质量
            optimized_frames = self.optimize_gif_quality(frames, fps)
            
            # 保存GIF
            self.save_gif(optimized_frames, output_path, fps)
        else:
            print(f"目标大小限制: {self.config['max_size']}")
            # 使用迭代压缩
            self.iterative_compression(frames, output_path, fps, max_size_bytes)


def main():
    """主程序入口"""
    try:
        print("正在启动视频/GIF转换工具...")
        
        # 检查是否存在配置文件
        if not os.path.exists("gif_config.py") and not os.path.exists("gif_config.json"):
            print("\n" + "=" * 50)
            print("未找到配置文件")
            print("=" * 50)
            print("1. 使用交互式配置生成器")
            print("2. 使用默认配置直接运行")
            print("3. 退出程序")
            
            choice = input("\n请选择 (1-3): ").strip()
            
            if choice == "1":
                converter = VideoToGifConverter()
                converter.create_config_interactively()
                print("\n配置创建完成，开始转换...")
                converter = VideoToGifConverter()  # 重新加载配置
                converter.convert()
            elif choice == "2":
                converter = VideoToGifConverter()
                converter.convert()
            else:
                print("程序退出")
                return
        else:
            # 检查配置文件类型，选择相应的处理方式
            if os.path.exists("gif_config.py"):
                # 尝试导入配置来检查是否是简化配置
                from gif_config import CONFIG
                if CONFIG.get("simple_mode", False):
                    # 使用简化GIF压缩器
                    print("检测到简化配置，使用GIF压缩模式...")
                    compressor = VideoToGifConverter()  # 使用现有的转换器
                    compressor.convert()
                else:
                    # 使用完整转换器
                    print("检测到完整配置，使用视频转换模式...")
                    converter = VideoToGifConverter()
                    converter.convert()
            else:
                # JSON配置文件，使用完整转换器
                converter = VideoToGifConverter()
                converter.convert()
        
        print("\n✅ 程序执行完成！")
        
    except Exception as e:
        print(f"\n❌ 程序发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 跨平台的暂停 - 简化版本
        print("\n按回车键退出...")
        try:
            input()
        except:
            pass


if __name__ == "__main__":
    main()
