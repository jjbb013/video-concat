@echo off
REM Video Concat Tool — Windows entry point
REM Usage: concat_videos.bat <input_dir> [options]

python "%~dp0concat_videos.py" %*
