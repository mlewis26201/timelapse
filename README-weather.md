# run-time-lapse-weather.py

## Overview
This script generates a timelapse video from images and overlays weather data (temperature, wind speed, wind direction) on each frame. It is designed for surveillance, scientific observation, or creative projects using weather-aware timelapse.

## Usage
Run the script from the command line with the following arguments:

```bash
python3 run-time-lapse-weather.py [--start <hours_ago>] [--length <hours>] [--output <output_dir>] [--input <image_dir>] [--label <label>] [--tv-friendly] [--video-length <duration>] [--watermark <text>] [--dry-run]
```

### Arguments
- `--start <hours_ago>`: Start time in hours ago (default: `0h`). Example: `--start 4h` starts from 4 hours ago.
- `--length <hours>`: Length of the period in hours (default: `1h`). Example: `--length 2h` for a 2-hour window.
- `--output <output_dir>`: Output directory for the timelapse video (default: `~/timelapse`).
- `--input <image_dir>`: Input directory for source images (default: `~/images`).
- `--label <label>`: Label for output subdirectory (e.g., `Garage`).
- `--tv-friendly`: Scale output video to 1920x1080 for TV compatibility.
- `--video-length <duration>`: Desired output video length (e.g., `30s`, `1m`).
- `--watermark <text>`: Text watermark to overlay on the video.
- `--dry-run`: Perform all steps except generating the timelapse video.

### Example
Create a timelapse for the last 4 hours, overlay weather, and save to a custom directory:
```bash
python3 run-time-lapse-weather.py --start 4h --length 4h --output ~/public_html/ --input ~/images/Garage --label Garage --tv-friendly
```

## Features
- Overlays temperature (°F, 2 decimal places, padded) on every image
- Overlays wind speed (MPH, 2 decimal places, 0 if missing) and wind direction (compass: N, NE, E, etc.)
- Uses weather data from a local API (query.php, SQLite)
- Summary of temperature hit rate after processing
- TV-friendly video output (1920x1080)
- Optional watermark

## Weather Data Requirements
- Weather API must return: `outTemp`, `windSpeed`, `windDir`, `outHumidity` (see query.php)
- Weather data is matched to each image by closest timestamp within ±5 minutes

## Output
- Video file in the specified output directory
- All images have overlays: temperature (top right), wind info (bottom right)

## Troubleshooting
- If overlays show N/A, check weather API and database fields
- If hit rate is low, consider expanding the time window or improving data frequency
- Ensure required Python libraries are installed: Pillow, requests

## License
MIT License

## Author
Your Name
