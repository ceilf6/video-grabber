#!/usr/bin/env python3
"""
视频下载脚本
支持从 target/target 文件读取视频列表，下载 hasGrabbed 为 false 的视频到 output 目录
支持的视频格式：m3u8, mp4, flv, mov, avi, mkv, webm 等
"""

import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

# 项目根目录
ROOT_DIR = Path(__file__).parent
TARGET_FILE = ROOT_DIR / "target" / "target"
OUTPUT_DIR = ROOT_DIR / "output"


def parse_target_file(filepath: Path) -> dict:
    """
    解析 target 文件，格式示例：
    { 视频名称: { hasGrabbed: true, URL: https://... }}
    { 视频名称2: { hasGrabbed: false, URL: https://... }}
    """
    videos = {}
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 匹配每个视频条目
    # 格式: { 名称: { hasGrabbed: true/false, URL: 链接 }}
    pattern = r'\{\s*([^:]+?):\s*\{\s*hasGrabbed:\s*(true|false),\s*URL:\s*([^\s\}]+)\s*\}\s*\}'
    
    for match in re.finditer(pattern, content):
        name = match.group(1).strip()
        has_grabbed = match.group(2).lower() == 'true'
        url = match.group(3).strip()
        videos[name] = {
            'hasGrabbed': has_grabbed,
            'URL': url
        }
    
    return videos


def save_target_file(filepath: Path, videos: dict):
    """保存更新后的 target 文件"""
    lines = []
    for name, info in videos.items():
        grabbed = 'true' if info['hasGrabbed'] else 'false'
        lines.append(f"{{ {name}: {{ hasGrabbed: {grabbed}, URL: {info['URL']} }}}}")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def get_video_type(url: str) -> str:
    """根据 URL 判断视频类型"""
    parsed = urlparse(url)
    path = parsed.path.lower()
    
    if '.m3u8' in path or 'm3u8' in url.lower():
        return 'm3u8'
    elif '.mp4' in path:
        return 'mp4'
    elif '.flv' in path:
        return 'flv'
    elif '.mov' in path:
        return 'mov'
    elif '.avi' in path:
        return 'avi'
    elif '.mkv' in path:
        return 'mkv'
    elif '.webm' in path:
        return 'webm'
    elif '.ts' in path:
        return 'ts'
    else:
        # 默认当作 m3u8 流处理（很多流媒体 URL 没有明显后缀）
        return 'stream'


def download_with_ffmpeg(url: str, output_path: Path) -> bool:
    """使用 ffmpeg 下载视频（支持 m3u8 和其他流媒体）"""
    print(f"  使用 ffmpeg 下载...")
    
    cmd = [
        'ffmpeg',
        '-i', url,
        '-c', 'copy',  # 直接复制，不重新编码
        '-y',  # 覆盖已存在文件
        str(output_path)
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=7200  # 2小时超时
        )
        
        if result.returncode == 0 and output_path.exists():
            return True
        else:
            print(f"  ffmpeg 错误: {result.stderr[-500:] if result.stderr else '未知错误'}")
            return False
    except subprocess.TimeoutExpired:
        print("  下载超时（超过2小时）")
        return False
    except Exception as e:
        print(f"  下载异常: {e}")
        return False


def download_with_curl(url: str, output_path: Path) -> bool:
    """使用 curl 下载直链视频"""
    print(f"  使用 curl 下载...")
    
    cmd = [
        'curl',
        '-L',  # 跟随重定向
        '-o', str(output_path),
        '--progress-bar',
        url
    ]
    
    try:
        result = subprocess.run(cmd, timeout=7200)
        
        if result.returncode == 0 and output_path.exists():
            return True
        else:
            return False
    except Exception as e:
        print(f"  下载异常: {e}")
        return False


def download_video(name: str, url: str, output_dir: Path) -> bool:
    """
    下载视频
    根据 URL 类型选择合适的下载方式
    """
    video_type = get_video_type(url)
    
    # 确定输出文件名
    if video_type in ['m3u8', 'stream', 'ts']:
        output_path = output_dir / f"{name}.mp4"
    else:
        output_path = output_dir / f"{name}.{video_type}"
    
    print(f"\n📥 正在下载: {name}")
    print(f"  类型: {video_type}")
    print(f"  URL: {url[:80]}{'...' if len(url) > 80 else ''}")
    print(f"  输出: {output_path}")
    
    # 检查是否已存在
    if output_path.exists():
        print(f"  ⚠️  文件已存在，将覆盖")
    
    # 根据类型选择下载方式
    if video_type in ['m3u8', 'stream', 'ts']:
        success = download_with_ffmpeg(url, output_path)
    elif video_type in ['mp4', 'flv', 'mov', 'avi', 'mkv', 'webm']:
        # 先尝试 curl，如果失败再用 ffmpeg
        success = download_with_curl(url, output_path)
        if not success:
            print("  curl 失败，尝试 ffmpeg...")
            success = download_with_ffmpeg(url, output_path)
    else:
        success = download_with_ffmpeg(url, output_path)
    
    if success:
        size_mb = output_path.stat().st_size / (1024 * 1024)
        print(f"  ✅ 下载完成! 文件大小: {size_mb:.2f} MB")
    else:
        print(f"  ❌ 下载失败!")
    
    return success


def main():
    """主函数"""
    print("=" * 60)
    print("🎬 视频下载脚本")
    print("=" * 60)
    
    # 检查 target 文件是否存在
    if not TARGET_FILE.exists():
        print(f"❌ 找不到目标文件: {TARGET_FILE}")
        sys.exit(1)
    
    # 创建输出目录
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # 解析目标文件
    videos = parse_target_file(TARGET_FILE)
    
    if not videos:
        print("❌ 未找到任何视频条目")
        sys.exit(1)
    
    print(f"\n📋 共找到 {len(videos)} 个视频条目")
    
    # 筛选未下载的视频
    to_download = {name: info for name, info in videos.items() if not info['hasGrabbed']}
    
    if not to_download:
        print("✅ 所有视频都已下载完成!")
        return
    
    print(f"📥 待下载: {len(to_download)} 个")
    
    # 下载视频
    success_count = 0
    fail_count = 0
    
    for name, info in to_download.items():
        url = info['URL']
        
        if download_video(name, url, OUTPUT_DIR):
            success_count += 1
            videos[name]['hasGrabbed'] = True
            # 每次成功下载后保存状态
            save_target_file(TARGET_FILE, videos)
        else:
            fail_count += 1
    
    # 打印统计
    print("\n" + "=" * 60)
    print("📊 下载统计")
    print("=" * 60)
    print(f"  ✅ 成功: {success_count}")
    print(f"  ❌ 失败: {fail_count}")
    print(f"  📁 输出目录: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()

