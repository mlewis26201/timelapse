# Timelapse Weather Workflow

## High-Level Summary

This project automates the creation of timelapse videos from a directory of images, overlaying each image with local weather data and summary statistics.

### Workflow Overview
1. **Image Selection**
   - The script scans a specified directory for images matching a timestamped filename pattern.
   - Images within the user-defined time window are selected for the timelapse.

2. **Weather Data Retrieval**
   - For each image, the script queries a local API (`query.php`) to retrieve weather data (temperature, wind speed, wind direction) for the closest timestamp.
   - The API (`query.php`) queries a SQLite database managed by WeeWX, a weather station software, to gather local weather data.
   - One additional API call is made for the full period to gather all weather records for summary statistics (min/max temperature, max wind speed).

3. **Overlay Generation**
   - The script uses PIL (Pillow) to overlay temperature and wind information on each image.
   - A summary overlay (min/max temperature, max wind speed) is added to the bottom left of each image.

4. **Video Creation**
   - The processed images are compiled into a timelapse video using ffmpeg.
   - Output options include TV-friendly scaling and optional watermarking.

### Technologies Used
- **Python 3**: Main scripting language
- **PIL (Pillow)**: Image manipulation and overlays
- **requests**: API calls to query.php
- **SQLite**: Weather data storage (WeeWX archive)
- **WeeWX**: Weather station software
- **ffmpeg**: Video generation
- **query.php**: Local API for weather data, queries SQLite database

### Customization
- Time window, input/output directories, and overlays are configurable via command-line arguments.
- Weather overlays and summary statistics are automatically generated for each video period.

## License
MIT License
