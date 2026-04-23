# Video Concat Tool — Project Document

## Overview

A Python CLI tool for concatenating multiple videos with intelligent trimming.

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Input Directory │────▶│  Python Script   │────▶│  Output Video   │
│  (video files)   │     │  concat_videos.py│     │  (merged)       │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌──────────────────┐
                        │  ffmpeg / ffprobe │
                        │  (external tools) │
                        └──────────────────┘
```

## File Structure

```
video-concat/
├── README.md          # User-facing documentation
├── PROJECT.md         # This file — technical documentation
├── concat_videos.py   # Main entry point
└── requirements.txt   # Dependency manifest (no third-party deps)
```

## Module Breakdown

### `concat_videos.py`

| Function | Responsibility |
|----------|---------------|
| `main()` | CLI argument parsing, orchestration |
| `check_ffmpeg()` | Verify ffmpeg/ffprobe availability |
| `get_video_info()` | Extract width, height, fps via ffprobe |
| `get_video_duration()` | Extract duration via ffprobe |
| `process_video()` | Trim + scale + re-encode a single video |
| `create_concat_list()` | Generate ffmpeg concat demuxer list file |
| `concat_videos()` | Execute final concatenation |
| `run_command()` | Subprocess wrapper with error handling |

## Key Design Decisions

### 1. Why ffmpeg over pure Python libraries?

- **Performance**: ffmpeg is highly optimized C code, orders of magnitude faster than moviepy or opencv-python for encoding tasks.
- **Compatibility**: Handles virtually all video formats and edge cases.
- **No Python deps**: Avoids pulling in heavy dependencies like numpy.

### 2. Why `-ss` before `-i`?

- `-ss` before `-i` is an input-side seek, which is **fast** (jumps to keyframe).
- Accuracy is sufficient for trimming the first 3 seconds.
- Output-side seek (`-i` before `-ss`) is more accurate but much slower.

### 3. Why re-encode instead of `-c copy` for intermediate files?

- Videos may have different resolutions, frame rates, pixel formats, or codec parameters.
- Re-encoding ensures all segments are **bitstream-compatible** for concat.
- Final concat uses `-c copy` for speed since intermediates are already uniform.

### 4. Why AAC 128k @ 48000Hz?

- AAC is universally supported and concat-safe.
- 128k is a good quality/size balance for most content.
- 48000Hz avoids resampling issues with common video standards.

## Error Handling Strategy

| Scenario | Behavior |
|----------|----------|
| ffmpeg not installed | Exit with error message |
| Input dir not found | Exit with error message |
| No video files found | Exit with error message |
| Video stream unreadable | Raise exception, caught by `run_command` |
| Non-first video < 3s | Skip with warning, continue processing |
| ffmpeg encode fails | Print stderr, exit with code 1 |
| Keyboard interrupt | Cancel, clean up temp dir, exit 130 |

## Extension Points

### Adding new video formats

Update `VIDEO_EXTENSIONS` set in `concat_videos.py`:

```python
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v', '.webm', '.ts'}
```

### Changing trim duration

Modify `skip = 0 if is_first else 3` to desired seconds.

### Custom encoding parameters

Adjust `process_video()` function:
- `-preset` (ultrafast → veryslow): speed vs quality tradeoff
- `-crf` (0-51): quality (lower = better, 23 is default)

### Adding recursive directory scanning

Replace `input_dir.iterdir()` with `input_dir.rglob('*')` and filter by file type.

## Testing Checklist

- [ ] Single video in directory → outputs same video
- [ ] Two videos, second < 3s → outputs first video only
- [ ] Mixed resolutions → all scaled to first video's resolution
- [ ] Mixed frame rates → all converted to first video's fps
- [ ] Videos with no audio stream → handled gracefully
- [ ] Special characters in filenames → handled via path escaping
- [ ] `--keep-temp` → temp files preserved after completion
