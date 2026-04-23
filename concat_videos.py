#!/usr/bin/env python3
"""
视频拼接工具

将指定目录下的多个视频拼接成一个新视频。
从第二个视频开始，每个视频的前 3 秒会被删除。
所有视频统一为第一个视频的分辨率和帧率。

跨平台支持：macOS / Linux / Windows
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v', '.webm'}

# Windows 上常见的 ffmpeg 安装路径
WINDOWS_FFMPEG_PATHS = [
    r'C:\ffmpeg\bin',
    r'C:\Program Files\ffmpeg\bin',
    r'C:\Program Files (x86)\ffmpeg\bin',
    os.path.expanduser(r'~\scoop\shims'),
    os.path.expanduser(r'~\AppData\Local\Microsoft\WinGet\Links'),
]


def _find_ffmpeg_windows():
    """在 Windows 上搜索 ffmpeg 的常见安装路径"""
    for directory in WINDOWS_FFMPEG_PATHS:
        if os.path.isdir(directory):
            ffmpeg_exe = os.path.join(directory, 'ffmpeg.exe')
            ffprobe_exe = os.path.join(directory, 'ffprobe.exe')
            if os.path.isfile(ffmpeg_exe) and os.path.isfile(ffprobe_exe):
                return directory
    return None


def _ensure_ffmpeg_in_path():
    """确保 ffmpeg 在 PATH 中（Windows 专用）"""
    if platform.system() == 'Windows':
        ffmpeg_dir = _find_ffmpeg_windows()
        if ffmpeg_dir and ffmpeg_dir not in os.environ.get('PATH', ''):
            os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')


def run_command(cmd, check=True):
    """运行 shell 命令，返回 CompletedProcess 结果"""
    result = subprocess.run(cmd, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"命令执行失败: {' '.join(cmd)}", file=sys.stderr)
        print(f"stderr: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    return result


def check_ffmpeg():
    """检查 ffmpeg 和 ffprobe 是否可用"""
    _ensure_ffmpeg_in_path()
    for tool in ['ffmpeg', 'ffprobe']:
        if shutil.which(tool) is None:
            system = platform.system()
            print(f"错误：未找到 {tool}，请先安装 ffmpeg。", file=sys.stderr)
            if system == 'Windows':
                print("""
Windows 安装方法（任选其一）：
  1. 下载 ffmpeg 并解压到 C:\ffmpeg：https://ffmpeg.org/download.html
  2. 使用 scoop：scoop install ffmpeg
  3. 使用 winget：winget install Gyan.FFmpeg
  4. 使用 chocolatey：choco install ffmpeg

安装后请确保 ffmpeg.exe 和 ffprobe.exe 在系统 PATH 中。""", file=sys.stderr)
            elif system == 'Darwin':
                print("macOS 安装方法：brew install ffmpeg", file=sys.stderr)
            else:
                print("Linux 安装方法：sudo apt install ffmpeg", file=sys.stderr)
            sys.exit(1)


def get_video_info(filepath):
    """使用 ffprobe 获取视频的分辨率和帧率"""
    cmd = [
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,r_frame_rate',
        '-of', 'json',
        str(filepath)
    ]
    result = run_command(cmd)
    data = json.loads(result.stdout)
    if not data.get('streams'):
        raise ValueError(f"无法获取视频流信息: {filepath}")
    stream = data['streams'][0]
    width = int(stream['width'])
    height = int(stream['height'])
    # r_frame_rate 是分数形式，如 "30000/1001"
    num, den = map(int, stream['r_frame_rate'].split('/'))
    fps = num / den if den != 0 else float(num)
    return width, height, fps


def get_video_duration(filepath):
    """获取视频时长（秒）"""
    cmd = [
        'ffprobe', '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'json',
        str(filepath)
    ]
    result = run_command(cmd)
    data = json.loads(result.stdout)
    return float(data['format']['duration'])


def process_video(input_path, output_path, width, height, fps, skip_seconds=0):
    """处理单个视频：可选裁剪前 N 秒，并统一分辨率/帧率/编码参数"""
    cmd = ['ffmpeg', '-y']

    if skip_seconds > 0:
        cmd.extend(['-ss', str(skip_seconds)])

    cmd.extend(['-i', str(input_path)])

    # 视频滤镜：缩放 + 统一帧率 + 像素格式
    vf = f"scale={width}:{height},fps={fps},format=yuv420p"
    cmd.extend(['-vf', vf])

    # 视频编码参数
    cmd.extend(['-c:v', 'libx264', '-preset', 'fast', '-crf', '23'])

    # 音频编码参数（统一音频格式，确保 concat 兼容）
    cmd.extend(['-c:a', 'aac', '-b:a', '128k', '-ar', '48000'])

    # 优化 MP4 文件结构，便于网络播放
    cmd.extend(['-movflags', '+faststart'])

    cmd.append(str(output_path))

    run_command(cmd)


def create_concat_list(files, list_path):
    """创建 ffmpeg concat demuxer 所需的列表文件"""
    with open(list_path, 'w', encoding='utf-8') as f:
        for filepath in files:
            # ffmpeg concat demuxer 语法：file '路径'
            # Windows 上路径使用正斜杠更兼容
            path_str = filepath.as_posix()
            # 对单引号进行转义
            escaped = path_str.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")


def concat_videos(list_path, output_path):
    """使用 ffmpeg concat demuxer 拼接视频"""
    cmd = [
        'ffmpeg', '-y',
        '-f', 'concat',
        '-safe', '0',
        '-i', str(list_path),
        '-c', 'copy',
        str(output_path)
    ]
    run_command(cmd)


def main():
    parser = argparse.ArgumentParser(
        description='拼接多个视频，从第二个视频开始删除前3秒'
    )
    parser.add_argument('input_dir', help='输入视频目录')
    parser.add_argument(
        '-o', '--output', default='output.mp4',
        help='输出文件路径（默认：output.mp4）'
    )
    parser.add_argument(
        '--keep-temp', action='store_true',
        help='保留中间文件（用于调试）'
    )
    args = parser.parse_args()

    check_ffmpeg()

    input_dir = Path(args.input_dir)
    if not input_dir.is_dir():
        print(f"错误：{input_dir} 不是有效的目录", file=sys.stderr)
        sys.exit(1)

    # 收集视频文件
    videos = []
    for f in input_dir.iterdir():
        if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS:
            videos.append(f)

    if not videos:
        print(f"错误：在 {input_dir} 中未找到视频文件", file=sys.stderr)
        sys.exit(1)

    # 按文件名排序
    videos.sort(key=lambda x: x.name)

    print(f"找到 {len(videos)} 个视频文件：")
    for v in videos:
        print(f"  - {v.name}")

    # 获取第一个视频的信息作为基准
    ref_width, ref_height, ref_fps = get_video_info(videos[0])
    print(f"\n基准参数：{ref_width}x{ref_height}, {ref_fps:.2f} fps")

    # 创建临时目录
    temp_dir = Path(tempfile.mkdtemp(prefix='video_concat_'))
    print(f"临时目录：{temp_dir}")

    processed_files = []

    try:
        for idx, video_path in enumerate(videos):
            is_first = (idx == 0)
            skip = 0 if is_first else 3

            action = "保留完整" if is_first else "裁掉前3秒"
            print(f"\n[{idx + 1}/{len(videos)}] 处理: {video_path.name} ({action})")

            # 检查视频时长（非首段且需跳过前3秒时）
            if not is_first:
                try:
                    duration = get_video_duration(video_path)
                    if duration <= skip:
                        print(
                            f"  ⚠️ 跳过：视频时长 {duration:.1f}s，"
                            f"不足 {skip}s，无有效内容"
                        )
                        continue
                except Exception as e:
                    print(f"  ⚠️ 无法获取时长: {e}")

            temp_path = temp_dir / f"clip_{idx:03d}.mp4"
            process_video(video_path, temp_path, ref_width, ref_height, ref_fps, skip_seconds=skip)
            processed_files.append(temp_path)

        if not processed_files:
            print("\n错误：没有有效的视频片段可以拼接", file=sys.stderr)
            sys.exit(1)

        # 创建拼接列表
        list_file = temp_dir / 'concat_list.txt'
        create_concat_list(processed_files, list_file)

        # 拼接视频
        print(f"\n开始拼接 {len(processed_files)} 个片段...")
        concat_videos(list_file, args.output)

        output_abs = Path(args.output).resolve()
        print(f"\n✅ 完成！输出文件：{output_abs}")

    except KeyboardInterrupt:
        print("\n\n操作已取消", file=sys.stderr)
        sys.exit(130)
    finally:
        if not args.keep_temp:
            shutil.rmtree(temp_dir, ignore_errors=True)
            print("已清理临时文件")
        else:
            print(f"保留临时文件：{temp_dir}")


if __name__ == '__main__':
    main()
