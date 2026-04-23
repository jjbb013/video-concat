# Video Concat Tool

将指定目录下的多个视频拼接成一个新视频。从第二个视频开始，每个视频的前 3 秒会被自动删除。所有视频统一为第一个视频的分辨率和帧率。

**跨平台支持：macOS / Linux / Windows 11**

## Features

- **按文件名排序** — 自动按文件名对视频进行排序后拼接
- **智能裁剪** — 从第二个视频开始，自动删除每个视频的前 3 秒
- **格式统一** — 以第一个视频的分辨率和帧率为基准，自动统一所有视频的编码参数
- **音频保留** — 保留原始音频，并统一为 AAC 编码
- **自动清理** — 处理完成后自动删除中间临时文件
- **安全跳过** — 时长不足 3 秒的非首段视频会被自动跳过，避免报错

## Requirements

- **Python** 3.8+
- **ffmpeg**（需提前安装并加入系统 PATH）

### Install ffmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update && sudo apt install ffmpeg
```

**Windows 11:**

方式一：手动安装（推荐）
1. 下载 [ffmpeg](https://ffmpeg.org/download.html#build-windows) Windows build
2. 解压到 `C:\ffmpeg`
3. 将 `C:\ffmpeg\bin` 添加到系统环境变量 PATH

方式二：包管理器
```powershell
# 使用 scoop
scoop install ffmpeg

# 使用 winget
winget install Gyan.FFmpeg

# 使用 chocolatey
choco install ffmpeg
```

验证安装：
```bash
ffmpeg -version
ffprobe -version
```

## Installation

```bash
git clone <repo-url>
cd video-concat
```

No Python dependencies required — uses only standard library.

## Usage

### macOS / Linux

```bash
# 基本用法
python concat_videos.py /path/to/videos

# 指定输出路径
python concat_videos.py /path/to/videos -o /path/to/result.mp4

# 保留中间文件（调试）
python concat_videos.py /path/to/videos --keep-temp
```

### Windows 11

```powershell
# 基本用法
python concat_videos.py C:\path\to\videos

# 或使用批处理文件
concat_videos.bat C:\path\to\videos

# 指定输出路径
python concat_videos.py C:\path\to\videos -o C:\path\to\result.mp4
```

> **注意**：Windows 上如果提示 "未找到 ffmpeg"，请确认已将 `ffmpeg.exe` 所在目录添加到系统 PATH。

## Supported Formats

`.mp4` `.mov` `.avi` `.mkv` `.flv` `.wmv` `.m4v` `.webm`

## Workflow

```
1. Scan directory → collect all video files
2. Sort by filename
3. Get first video's resolution & fps as baseline
4. Process each video:
   ├─ First video: keep full, normalize encoding params
   └─ Others: trim first 3s, normalize encoding params
5. Concatenate all segments via ffmpeg concat demuxer
6. Output final video
```

## Output Encoding

All segments are normalized to these parameters before concatenation:

| Parameter | Value |
|-----------|-------|
| Video codec | H.264 (libx264) |
| Pixel format | yuv420p |
| Audio codec | AAC |
| Audio sample rate | 48000 Hz |
| Audio bitrate | 128 kbps |
| Resolution | Same as first video |
| Frame rate | Same as first video |

## Notes

- Video processing requires re-encoding. Processing time depends on the number and total duration of videos.
- Videos (non-first) shorter than 3 seconds will be automatically skipped.
- Intermediate files use H.264 + AAC encoding to ensure concat compatibility.
