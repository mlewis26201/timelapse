# run-time-lapse.py

## Overview
This script is designed to automate the process of capturing time-lapse images using a camera and saving them to a specified directory. It can be used for surveillance, scientific observation, or creative projects.

## Usage

Run the script from the command line with the following arguments:

```bash
python3 run-time-lapse.py [--start <hours_ago>] [--length <hours>] [--output <output_dir>] [--cleanup <days>]
```

### Arguments

- `--start <hours_ago>`: Start time in hours ago (default: `0h`). Example: `--start 4h` starts from 4 hours ago.
- `--length <hours>`: Length of the period in hours (default: `1h`). Example: `--length 2h` for a 2-hour window.
- `--output <output_dir>`: Output directory for the timelapse video (default: `~/timelapse`).
- `--cleanup <days>`: Delete images older than the specified number of days. Example: `--cleanup 30d` deletes images older than 30 days and exits.

### Examples

Create a timelapse for the last 2 hours and save to a custom directory:
```bash
python3 run-time-lapse.py --start 2h --length 2h --output ~/timelapse
```

Delete images older than 30 days:
```bash
python3 run-time-lapse.py --cleanup 30d
```

## Features
- Captures images at regular intervals
- Saves images to the configured directory
- Can be customized for different time intervals and output locations

## Requirements
- Python 3.x
- Camera hardware compatible with your system
- Required Python libraries (see script for details)

## Configuration
- By default, images are saved to `/home/camera/images` (symlinked to `/data/images`).
- To change the save location or interval, edit the script variables as needed.

## Apache Integration
- To serve images via a web server, symlink `/home/camera/public_html/images` to `/data/images`.
- Ensure `/data/images` is readable by Apache using:
  ```bash
  chmod -R o+rX /data/images
  ```

## Troubleshooting
- Ensure the camera is properly connected and accessible.
- Check permissions on the image directory if images are not being saved or served.
- Review the script for additional configuration options.

## License
MIT License

## Author
Your Name

## API Call Calculation

This script makes API calls to retrieve weather data for each image and for summary statistics. The total number of API calls depends on the number of images processed.

### Formulas

- **Total API Calls:**
  \[
  \text{Total API Calls} = N + 1
  \]
  Where $N$ is the number of images in the timelapse period.

- **Image Frequency:**
  \[
  \text{Interval (minutes)} = \frac{\text{Total Minutes}}{N}
  \]
  For a 24-hour period:
  \[
  \text{Interval (seconds)} = \frac{24 \times 60 \times 60}{N}
  \]

### Example

- For a 24-hour lapse with 2850 images:
  - Total API Calls: $2850 + 1 = 2851$
  - Image Interval: $\frac{24 \times 60 \times 60}{2850} \approx 30.5$ seconds

### Notes
- 1 API call is made for the full period to get summary stats (min/max temp, max windspeed).
- 1 API call is made per image to get weather data for the closest timestamp.
