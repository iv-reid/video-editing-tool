# Video Editing Tool

Face swap tool for recreating old family videos by swapping faces using ROOP or SimSwap engines.

## Features

- Multi-Face Identification across video frames
- Selective Face Swapping with visual preview
- ROOP Engine for quick preview
- SimSwap Engine for high quality output
- Clean Architecture with Ports & Adapters pattern
- Resumable Pipeline with checkpointing
- Batch Processing for multiple videos

## Quick Start

### Windows
```powershell
.\setup.ps1
```

### macOS / Linux
```bash
bash setup.sh
```

### Download Models

SimSwap models from [SimSwap GitHub](https://github.com/neuralchen/SimSwap):
- `512/550000_net_G.pth` 
- `people/latest_net_G.pth`
- `arcface_checkpoint.tar`

## Usage

```bash
# Identify faces in video
python main.py identify --input video.mp4

# Preview and select faces
python main.py preview --input video.mp4

# Run face swap
python main.py swap --input video.mp4 --config faces.json
```

## License

MIT License
