import os
import re
import subprocess
from datetime import datetime, timedelta
import argparse
import bisect
import shutil
import requests
from PIL import Image, ImageDraw, ImageFont


# Argument parsing
parser = argparse.ArgumentParser(description='Create timelapse from images')
parser.add_argument('--start', type=str, default='0h', help='Start time (hours ago)')
parser.add_argument('--length', type=str, default='1h', help='Length of period (hours)')
parser.add_argument('--output', type=str, default='~/timelapse', help='Output directory for video')
parser.add_argument('--cleanup', type=str, help='Delete images older than specified days (e.g., 30d)')
parser.add_argument('--video-length', type=str, help='Desired output video length (e.g., 30s, 1m)')
parser.add_argument('--input', type=str, default='~/images', help='Input directory for images')
parser.add_argument('--label', type=str, help='Label for output subdirectory')
parser.add_argument('--tv-friendly', action='store_true', help='Scale output video to 1920x1080 for TV compatibility')
parser.add_argument('--watermark', type=str, help='Text watermark to overlay on the video')
parser.add_argument('--dry-run', action='store_true', help='Perform all steps except generating the timelapse video')
args = parser.parse_args()


now = datetime.now()

def parse_hours(s):
    if s.endswith('h'):
        return int(s[:-1])
    raise ValueError('Time must be in hours, e.g., 4h')

def parse_days(s):
    if s.endswith('d'):
        return int(s[:-1])
    raise ValueError('Cleanup time must be in days, e.g., 30d')

def parse_duration(s):
    if s.endswith('s'):
        return int(s[:-1])
    elif s.endswith('m'):
        return int(s[:-1]) * 60
    else:
        raise ValueError('Video length must be in seconds (e.g., 30s) or minutes (e.g., 1m)')

IMAGE_DIR = os.path.expanduser(args.input)
OUTPUT_BASE_DIR = os.path.expanduser(args.output)
# Ensure OUTPUT_BASE_DIR is absolute
if not os.path.isabs(OUTPUT_BASE_DIR):
    OUTPUT_BASE_DIR = os.path.join(os.path.expanduser('~'), OUTPUT_BASE_DIR.lstrip('/'))
date_str = now.strftime('%Y-%m-%d')
if args.label:
    OUTPUT_DIR = os.path.join(OUTPUT_BASE_DIR, args.label, date_str)
else:
    OUTPUT_DIR = os.path.join(OUTPUT_BASE_DIR, date_str)
os.makedirs(OUTPUT_DIR, exist_ok=True)
label_prefix = args.label if args.label else 'Garage'
pattern = re.compile(rf'{re.escape(label_prefix)}_00_(\d{{14}})\.jpg')

def ts_to_dt(ts):
    return datetime.strptime(ts, '%Y%m%d%H%M%S')

def main():
    start_hours = parse_hours(args.start)
    length_hours = parse_hours(args.length)
    now = datetime.now()
    start_time = now - timedelta(hours=start_hours)
    end_time = start_time + timedelta(hours=length_hours)

    all_files = os.listdir(IMAGE_DIR)
    images = []
    for fname in all_files:
        match = pattern.match(fname)
        if match:
            timestamp = match.group(1)
            dt = ts_to_dt(timestamp)
            if start_time <= dt <= end_time:
                images.append((dt, fname))
    images.sort()

    found_count = 0
    total_images = len(images)
    temp_dir = os.path.join(OUTPUT_DIR, 'temp_images')
    os.makedirs(temp_dir, exist_ok=True)

    # --- Get full weather data for the video period ---
    period_api_url = f"http://10.1.0.225/weequery/query.php?start={int(start_time.timestamp())}&end={int(end_time.timestamp())}"
    try:
        period_resp = requests.get(period_api_url, timeout=10)
        if period_resp.status_code == 200:
            period_data = period_resp.json()
            temps = [float(row['outTemp']) for row in period_data if row.get('outTemp') is not None]
            winds = [float(row['windSpeed']) for row in period_data if row.get('windSpeed') is not None]
            min_temp = min(temps) if temps else None
            max_temp = max(temps) if temps else None
            max_wind = max(winds) if winds else None
        else:
            min_temp = max_temp = max_wind = None
    except Exception as e:
        print(f"API error for summary stats: {e}")
        min_temp = max_temp = max_wind = None

    if min_temp is not None and max_temp is not None:
        summary_temp_text = f"Min: {min_temp:.1f}°F  Max: {max_temp:.1f}°F"
    else:
        summary_temp_text = "Min/Max Temp: N/A"
    if max_wind is not None:
        summary_wind_text = f"Max Wind: {max_wind:.1f} MPH"
    else:
        summary_wind_text = "Max Wind: N/A"

    summary_text = f"{summary_temp_text}\n{summary_wind_text}"

    for dt, fname in images:
        img_path = os.path.join(IMAGE_DIR, fname)
        timestamp = re.search(r'(\d{14})', fname)
        temp = None
        # Convert windDir degrees to compass direction
        def deg_to_compass(deg):
            dirs = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
            if deg is None:
                return 'N/A'
            ix = int((float(deg) + 22.5) // 45) % 8
            return dirs[ix]

        wind_speed = None
        wind_dir = None
        debug_weather_rows = []
        if timestamp:
            ts_str = timestamp.group(1)
            dt_obj = datetime.strptime(ts_str, '%Y%m%d%H%M%S')
            unix_ts = int(dt_obj.timestamp())
            start_ts = unix_ts - 600  # 10 minutes before
            end_ts = unix_ts + 600   # 10 minutes after
            api_url = f"http://10.1.0.225/weequery/query.php?start={start_ts}&end={end_ts}"
            print(f"\n[DEBUG] Image: {fname} | Timestamp: {ts_str} ({unix_ts})")
            try:
                resp = requests.get(api_url, timeout=5)
                if resp.status_code == 200:
                    data = resp.json()
                    print(f"[DEBUG] Weather records returned: {len(data)}")
                    closest_temp = None
                    min_delta = None
                    closest_wind_speed = None
                    closest_wind_dir = None
                    for row in data:
                        if 'dateTime' in row:
                            row_time = int(row['dateTime'])
                            delta = abs(row_time - unix_ts)
                            debug_weather_rows.append((row_time, delta, row.get('outTemp'), row.get('windSpeed'), row.get('windDir')))
                            if min_delta is None or delta < min_delta:
                                min_delta = delta
                                closest_temp = row.get('outTemp')
                                closest_wind_speed = row.get('windSpeed')
                                closest_wind_dir = row.get('windDir')
                    # Print all weather records and deltas
                    for w_row in debug_weather_rows:
                        w_time, w_delta, w_temp, w_speed, w_dir = w_row
                        w_dt = datetime.fromtimestamp(w_time).strftime('%Y-%m-%d %H:%M:%S')
                        print(f"[DEBUG] Weather record: {w_dt} ({w_time}) | Delta: {w_delta}s | Temp: {w_temp} | Wind: {w_speed} | Dir: {w_dir}")
                    if min_delta is not None:
                        print(f"[DEBUG] Closest match delta: {min_delta}s | Temp: {closest_temp} | Wind: {closest_wind_speed} | Dir: {closest_wind_dir}")
                    temp = closest_temp
                    wind_speed = closest_wind_speed
                    wind_dir = closest_wind_dir
                else:
                    print(f"Non-200 response for {fname}: {resp.status_code}")
            except Exception as e:
                print(f"API error for {fname}: {e}")
        # Format overlay text
        if temp is not None and str(temp).lower() != 'n/a':
            temp_str = f"{float(temp):.2f}"
            temp_text = f"Temperature: {temp_str}\u00B0F"
            found_count += 1
        else:
            temp_text = "Temperature: N/A"
        if wind_speed is not None:
            wind_speed_str = f"{float(wind_speed):.2f}"
        else:
            wind_speed_str = "0.00"
        wind_dir_str = deg_to_compass(wind_dir)
        wind_text = f"Wind: {wind_speed_str} MPH from {wind_dir_str}"
        # Draw overlays
        img = Image.open(img_path)
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 72)
            small_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 48)
        except Exception:
            font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        # Temperature higher up
        text_bbox = draw.textbbox((0, 0), temp_text, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]
        x = img.width - text_w - 20
        y = img.height - text_h - 140
        draw.text((x, y), temp_text, fill="black", font=font)
        # Wind info at bottom right
        wind_bbox = draw.textbbox((0, 0), wind_text, font=font)
        wind_w = wind_bbox[2] - wind_bbox[0]
        wind_h = wind_bbox[3] - wind_bbox[1]
        wind_x = img.width - wind_w - 20
        wind_y = img.height - wind_h - 60
        draw.text((wind_x, wind_y), wind_text, fill="black", font=font)
        # Summary info at bottom left
        summary_lines = summary_text.split('\n')
        sy = img.height - 60
        for line in reversed(summary_lines):
            summary_bbox = draw.textbbox((0, 0), line, font=small_font)
            sw = summary_bbox[2] - summary_bbox[0]
            sh = summary_bbox[3] - summary_bbox[1]
            sx = 20
            sy -= sh + 10
            draw.text((sx, sy), line, fill="black", font=small_font)
        temp_path = os.path.join(temp_dir, fname)
        img.save(temp_path)
        print(f"Overlay created: {temp_path} with text '{temp_text}', '{wind_text}', and summary '{summary_text}'")

    list_path = os.path.join(OUTPUT_DIR, 'images.txt')
    with open(list_path, 'w') as f:
        for dt, fname in images:
            temp_img_path = os.path.join(temp_dir, fname)
            img_path = os.path.join(IMAGE_DIR, fname)
            if os.path.exists(temp_img_path):
                f.write(f"file '{temp_img_path}'\n")
            else:
                f.write(f"file '{img_path}'\n")

    output_video = os.path.join(
        OUTPUT_DIR,
        f"{label_prefix}_{start_time.strftime('%m-%d-%Y')}_{start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}_{args.length}{'_TV' if args.tv_friendly else ''}.mp4"
    )

    fps = 30
    if args.video_length:
        duration_sec = parse_duration(args.video_length)
        if len(images) > 0:
            fps = max(1, len(images) // duration_sec)

    cmd = [
        'ffmpeg',
        '-y',
        '-f', 'concat',
        '-safe', '0',
        '-i', list_path,
        '-vf', f"fps={fps}" + (",scale=1920:1080" if args.tv_friendly else "") + (f",drawtext=text='{args.watermark}':fontcolor=white:fontsize=36:x=(w-text_w)/2:y=h-50:box=1:boxcolor=black@0.5:boxborderw=5" if args.watermark else ""),
        '-pix_fmt', 'yuv420p',
        output_video
    ]

    subprocess.run(cmd, check=True)
    shutil.rmtree(temp_dir)
    print(f'Timelapse video created: {output_video}')
    total_images = len(images)
    percent_found = (found_count / total_images) * 100 if total_images > 0 else 0
    print(f"\nSummary: {found_count}/{total_images} images had a temperature match ({percent_found:.2f}%)")

if __name__ == "__main__":
    main()