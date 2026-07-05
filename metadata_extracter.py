"""
Metadata Extractor (EXIF)
--------------------------
Reads EXIF metadata from an image file: camera model, creation date,
and GPS coordinates (if present). Exports everything to a text file.

Skills used: working with files, image metadata, the Pillow library.
"""

import os
import sys
import time
from datetime import datetime

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS


# ---------- Look & feel ----------

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"

SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


def spin_while(label, duration=0.6):
    """Small terminal spinner to show progress on a step."""
    end_time = time.time() + duration
    i = 0
    while time.time() < end_time:
        frame = SPINNER_FRAMES[i % len(SPINNER_FRAMES)]
        sys.stdout.write(f"\r{DIM}{frame} {label}{RESET}")
        sys.stdout.flush()
        time.sleep(0.06)
        i += 1
    sys.stdout.write("\r" + " " * (len(label) + 4) + "\r")
    sys.stdout.flush()


def banner():
    print(f"{CYAN}{BOLD}")
    print("=" * 52)
    print("   METADATA EXTRACTOR - EXIF reader")
    print("=" * 52)
    print(RESET)


# ---------- Reading raw EXIF data ----------

def load_exif(image_path):
    """Opens an image and returns its raw EXIF dict, or {} if none exists."""
    with Image.open(image_path) as img:
        exif_data = img._getexif()
        width, height = img.size
        image_format = img.format
    if not exif_data:
        return {}, width, height, image_format

    labeled = {}
    for tag_id, value in exif_data.items():
        tag_name = TAGS.get(tag_id, tag_id)
        labeled[tag_name] = value
    return labeled, width, height, image_format


def extract_gps_info(exif):
    """Pulls the GPSInfo sub-dict out of EXIF, with human-readable tag names."""
    gps_raw = exif.get("GPSInfo")
    if not gps_raw:
        return {}

    gps_data = {}
    for tag_id, value in gps_raw.items():
        tag_name = GPSTAGS.get(tag_id, tag_id)
        gps_data[tag_name] = value
    return gps_data


def convert_to_degrees(value):
    """Converts an EXIF GPS coordinate (degrees, minutes, seconds) to decimal degrees."""
    d = float(value[0])
    m = float(value[1])
    s = float(value[2])
    return d + (m / 60.0) + (s / 3600.0)


def get_decimal_coordinates(gps_data):
    """Returns (latitude, longitude) as signed decimal degrees, or None if unavailable."""
    if not gps_data or "GPSLatitude" not in gps_data or "GPSLongitude" not in gps_data:
        return None

    lat = convert_to_degrees(gps_data["GPSLatitude"])
    if gps_data.get("GPSLatitudeRef") in ("S", "s"):
        lat = -lat

    lon = convert_to_degrees(gps_data["GPSLongitude"])
    if gps_data.get("GPSLongitudeRef") in ("W", "w"):
        lon = -lon

    return round(lat, 6), round(lon, 6)


# ---------- Building a clean summary ----------

def build_summary(image_path):
    """Gathers everything into one clean dict for display and export."""
    exif, width, height, image_format = load_exif(image_path)

    camera_make = exif.get("Make", "Unknown")
    camera_model = exif.get("Model", "Unknown")
    creation_date = (
        exif.get("DateTimeOriginal")
        or exif.get("DateTime")
        or "Unknown"
    )
    software = exif.get("Software", "Unknown")

    gps_data = extract_gps_info(exif)
    coordinates = get_decimal_coordinates(gps_data)

    file_stat = os.stat(image_path)
    file_size_kb = round(file_stat.st_size / 1024, 1)

    summary = {
        "file_name": os.path.basename(image_path),
        "file_size_kb": file_size_kb,
        "format": image_format,
        "dimensions": f"{width} x {height}",
        "camera_make": camera_make,
        "camera_model": camera_model,
        "creation_date": creation_date,
        "software": software,
        "gps_available": coordinates is not None,
        "latitude": coordinates[0] if coordinates else None,
        "longitude": coordinates[1] if coordinates else None,
        "raw_exif_tag_count": len(exif),
    }
    return summary


# ---------- Display ----------

def display_summary(summary):
    print(f"\n{BOLD}=== Metadata for {summary['file_name']} ==={RESET}\n")

    print(f"{DIM}File{RESET}")
    print(f"  size: {summary['file_size_kb']} KB")
    print(f"  format: {summary['format']}")
    print(f"  dimensions: {summary['dimensions']}\n")

    print(f"{DIM}Camera{RESET}")
    print(f"  make: {summary['camera_make']}")
    print(f"  model: {summary['camera_model']}")
    print(f"  software: {summary['software']}\n")

    print(f"{DIM}Timestamp{RESET}")
    print(f"  created: {summary['creation_date']}\n")

    print(f"{DIM}GPS location{RESET}")
    if summary["gps_available"]:
        lat, lon = summary["latitude"], summary["longitude"]
        print(f"  {GREEN}latitude: {lat}{RESET}")
        print(f"  {GREEN}longitude: {lon}{RESET}")
        print(f"  {CYAN}map link: https://www.google.com/maps?q={lat},{lon}{RESET}")
    else:
        print(f"  {YELLOW}No GPS data found in this image.{RESET}")

    print(f"\n{DIM}Total EXIF tags found: {summary['raw_exif_tag_count']}{RESET}\n")


# ---------- Export ----------

def export_to_text(summary, output_path=None):
    if output_path is None:
        base_name = os.path.splitext(summary["file_name"])[0]
        output_path = f"{base_name}_metadata.txt"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"Metadata report for: {summary['file_name']}\n")
        f.write(f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}\n")
        f.write("=" * 50 + "\n\n")

        f.write("File\n")
        f.write(f"  Size: {summary['file_size_kb']} KB\n")
        f.write(f"  Format: {summary['format']}\n")
        f.write(f"  Dimensions: {summary['dimensions']}\n\n")

        f.write("Camera\n")
        f.write(f"  Make: {summary['camera_make']}\n")
        f.write(f"  Model: {summary['camera_model']}\n")
        f.write(f"  Software: {summary['software']}\n\n")

        f.write("Timestamp\n")
        f.write(f"  Created: {summary['creation_date']}\n\n")

        f.write("GPS location\n")
        if summary["gps_available"]:
            f.write(f"  Latitude: {summary['latitude']}\n")
            f.write(f"  Longitude: {summary['longitude']}\n")
            f.write(f"  Map link: https://www.google.com/maps?q="
                     f"{summary['latitude']},{summary['longitude']}\n\n")
        else:
            f.write("  No GPS data found in this image.\n\n")

        f.write(f"Total EXIF tags found: {summary['raw_exif_tag_count']}\n")

    return output_path


# ---------- Main program ----------

def main():
    banner()

    image_path = input(f"{BOLD}Path to image file: {RESET}").strip().strip('"')
    if not image_path:
        print(f"{RED}No file path provided. Exiting.{RESET}")
        return

    if not os.path.isfile(image_path):
        print(f"{RED}File not found: {image_path}{RESET}")
        return

    spin_while("Working on it — opening image...", 0.4)
    spin_while("Working on it — reading EXIF tags...", 0.5)
    spin_while("Working on it — parsing GPS data...", 0.4)

    try:
        summary = build_summary(image_path)
    except Exception as e:
        print(f"{RED}Could not read metadata: {e}{RESET}")
        return

    display_summary(summary)

    choice = input(
        f"{BOLD}Export this report to a text file? (y/n) [default y]: {RESET}"
    ).strip().lower() or "y"

    if choice == "y":
        spin_while("Working on it — writing report...", 0.4)
        output_path = export_to_text(summary)
        print(f"{GREEN}✔ Saved metadata report to {output_path}{RESET}")
    else:
        print(f"{DIM}Report not saved.{RESET}")


if __name__ == "__main__":
    main()