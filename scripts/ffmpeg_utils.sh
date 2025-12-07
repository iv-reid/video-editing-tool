#!/usr/bin/env bash
# FFmpeg utility scripts for video processing

set -euo pipefail

# Function to concatenate videos losslessly
concat_videos() {
    local list_file="${1:-concat_list.txt}"
    local output="${2:-data/outputs/final.mp4}"

    if [ ! -f "$list_file" ]; then
        echo "ERROR: List file not found: $list_file"
        echo "Create a file with format:"
        echo "  file 'path/to/video1.mp4'"
        echo "  file 'path/to/video2.mp4'"
        exit 1
    fi

    echo "Concatenating videos from $list_file..."
    ffmpeg -f concat -safe 0 -i "$list_file" -c copy "$output"
    echo "✓ Concatenated to: $output"
}

# Function to rewrap video without re-encoding
rewrap_video() {
    local input="$1"
    local output="${2:-${input%.*}_rewrapped.mp4}"

    echo "Rewrapping $input..."
    ffmpeg -i "$input" -c copy "$output"
    echo "✓ Rewrapped to: $output"
}

# Function to downscale video
downscale_video() {
    local input="$1"
    local width="${2:-1920}"
    local output="${3:-${input%.*}_${width}p.mp4}"

    echo "Downscaling $input to width=$width..."
    ffmpeg -i "$input" -vf "scale=$width:-2" -c:v libx264 -crf 18 -c:a copy "$output"
    echo "✓ Downscaled to: $output"
}

# Function to extract frames from video
extract_frames() {
    local input="$1"
    local output_dir="${2:-frames}"
    local fps="${3:-1}"

    mkdir -p "$output_dir"

    echo "Extracting frames from $input at $fps fps..."
    ffmpeg -i "$input" -vf "fps=$fps" "$output_dir/frame_%04d.png"
    echo "✓ Frames extracted to: $output_dir"
}

# Function to create video from frames
frames_to_video() {
    local input_pattern="${1:-frames/frame_%04d.png}"
    local fps="${2:-30}"
    local output="${3:-data/outputs/from_frames.mp4}"

    echo "Creating video from frames at $fps fps..."
    ffmpeg -framerate "$fps" -i "$input_pattern" -c:v libx264 -pix_fmt yuv420p "$output"
    echo "✓ Video created: $output"
}

# Function to get video info
video_info() {
    local input="$1"

    echo "Video information for: $input"
    echo "======================================"
    ffprobe -v quiet -print_format json -show_format -show_streams "$input" | \
        python3 -m json.tool | grep -E '"codec_name"|"width"|"height"|"duration"|"bit_rate"'
}

# Function to trim video
trim_video() {
    local input="$1"
    local start="${2:-00:00:00}"
    local duration="${3:-00:00:10}"
    local output="${4:-${input%.*}_trimmed.mp4}"

    echo "Trimming $input from $start for $duration..."
    ffmpeg -i "$input" -ss "$start" -t "$duration" -c copy "$output"
    echo "✓ Trimmed to: $output"
}

# Main menu
show_help() {
    echo "FFmpeg Utility Scripts"
    echo ""
    echo "Usage: bash scripts/ffmpeg_utils.sh <command> [args...]"
    echo ""
    echo "Commands:"
    echo "  concat <list_file> [output]              - Concatenate videos losslessly"
    echo "  rewrap <input> [output]                  - Rewrap without re-encoding"
    echo "  downscale <input> [width] [output]       - Downscale video"
    echo "  extract <input> [output_dir] [fps]       - Extract frames"
    echo "  frames2video <pattern> [fps] [output]    - Create video from frames"
    echo "  info <input>                             - Show video information"
    echo "  trim <input> [start] [duration] [output] - Trim video"
    echo ""
    echo "Examples:"
    echo "  bash scripts/ffmpeg_utils.sh concat concat_list.txt final.mp4"
    echo "  bash scripts/ffmpeg_utils.sh downscale input.mp4 1280"
    echo "  bash scripts/ffmpeg_utils.sh trim input.mp4 00:01:30 00:00:20"
}

# Parse command
case "${1:-help}" in
    concat)
        concat_videos "${2:-concat_list.txt}" "${3:-data/outputs/final.mp4}"
        ;;
    rewrap)
        rewrap_video "$2" "${3:-}"
        ;;
    downscale)
        downscale_video "$2" "${3:-1920}" "${4:-}"
        ;;
    extract)
        extract_frames "$2" "${3:-frames}" "${4:-1}"
        ;;
    frames2video)
        frames_to_video "${2:-frames/frame_%04d.png}" "${3:-30}" "${4:-data/outputs/from_frames.mp4}"
        ;;
    info)
        video_info "$2"
        ;;
    trim)
        trim_video "$2" "${3:-00:00:00}" "${4:-00:00:10}" "${5:-}"
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
