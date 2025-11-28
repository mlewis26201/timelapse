import os
import re
import subprocess
from datetime import datetime, timedelta
import argparse
import bisect
import shutil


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






# Cleanup mode
if args.cleanup:
    days = parse_days(args.cleanup)
    cutoff = now - timedelta(days=days)
    deleted = []
    for fname in os.listdir(IMAGE_DIR):
        match = pattern.match(fname)
        if match:
            timestamp = match.group(1)
            dt = ts_to_dt(timestamp)
            if dt < cutoff:
                path = os.path.join(IMAGE_DIR, fname)
                try:
                    os.remove(path)
                    deleted.append(fname)
                except Exception as e:
                    print(f'Error deleting {fname}: {e}')
    print(f'Deleted {len(deleted)} images older than {days} days.')
    exit(0)

# Timelapse mode
start_hours = parse_hours(args.start)
length_hours = parse_hours(args.length)
start_time = now - timedelta(hours=start_hours)
end_time = start_time + timedelta(hours=length_hours)

print(f"Current time: {now}")
print(f"Time window: {start_time} to {end_time}")

images = []

all_files = os.listdir(IMAGE_DIR)
print(f"Total files in directory: {len(all_files)}")
matching_files = [f for f in all_files if pattern.match(f)]
print(f"Files matching pattern: {len(matching_files)}")

for fname in all_files:
    match = pattern.match(fname)
    if match:
        timestamp = match.group(1)
        dt = ts_to_dt(timestamp)
        if start_time <= dt <= end_time:
            images.append((dt, fname))

images.sort()  # Sort by datetime


if images:
    print(f"Images found: {len(images)} from {images[0][0]} to {images[-1][0]}")

if not images:
    print('No images found in the specified time window.')
    exit(1)

if args.dry_run:
    print(f"Dry run: would generate timelapse from {len(images)} images.")
    print(f"Output directory: {OUTPUT_DIR}")
    exit(0)

temp_dir = os.path.join(OUTPUT_DIR, 'temp_images')
os.makedirs(temp_dir, exist_ok=True)

list_path = os.path.join(OUTPUT_DIR, 'images.txt')
with open(list_path, 'w') as f:
    for dt, fname in images:
        img_path = os.path.join(IMAGE_DIR, fname)
        f.write(f"file '{img_path}'\n")

output_video = os.path.join(
    OUTPUT_DIR,
    f"{label_prefix}_{start_time.strftime('%m-%d-%Y')}_{start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}_{args.length}{'_TV' if args.tv_friendly else ''}.mp4"
)

# Calculate FPS if --video-length is provided
fps = 30  # default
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