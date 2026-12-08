"""Animate each still image in a folder into a separate 5-second Wan 3.0 clip.

Set WAVESPEED_API_KEY in the environment before running this script.
Source images stay local and are sent to WaveSpeed as base64 data URLs.
"""
from __future__ import annotations

import argparse
import base64
import mimetypes
import os
from pathlib import Path

from config import load_config
from services.wan3_client import Wan3Client

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

MOTION_PROMPT = (
    "Animate this exact devotional still image into a respectful, natural 5-second live scene. "
    "Preserve every person's and deity's identity, face, body proportions, clothing, pose, "
    "jewellery, objects, temple architecture, and original composition. Use only subtle "
    "lifelike motion: gentle breathing and natural blinking where appropriate, slight movement "
    "of fabric, flowers and lamp flames, and a very slow smooth camera push-in. Keep the "
    "devotional expressions peaceful and dignified. Do not add people or objects, do not change "
    "the scene, do not exaggerate muscles or body shape, do not distort hands or faces, and "
    "do not add text, logos, music, or voice."
)


def as_data_url(path: Path) -> str:
    mime_type = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default="assets/devotional/images")
    parser.add_argument("--output-dir", default="output/devotional-videos")
    parser.add_argument("--duration", type=int, default=5)
    parser.add_argument("--resolution", choices=("480p", "720p", "1080p"), default="720p")
    args = parser.parse_args()

    studio_config = load_config()
    api_key = (studio_config.get("WAVESPEED_API_KEY") or studio_config.get("WAVESPEED_AI_KEY")
               or os.getenv("WAVESPEED_API_KEY") or os.getenv("WAVESPEED_AI_KEY"))
    if not api_key:
        parser.error("Set WAVESPEED_API_KEY in your server environment; never commit the key.")

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    if not input_dir.is_dir():
        parser.error(f"Input image folder does not exist: {input_dir}")

    images = sorted(p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
    if not images:
        parser.error(f"No PNG/JPG/JPEG/WEBP images found in {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    client = Wan3Client(api_key=api_key)

    for index, image_path in enumerate(images, start=1):
        output_path = output_dir / f"{image_path.stem}.mp4"
        if output_path.exists() and output_path.stat().st_size > 0:
            print(f"[{index}/{len(images)}] Skip existing {output_path}")
            continue

        print(f"[{index}/{len(images)}] Submitting {image_path.name}")
        task_id = client.submit_image(
            MOTION_PROMPT,
            image=as_data_url(image_path),
            duration=args.duration,
            aspect_ratio="9:16",
            resolution=args.resolution,
            enable_audio=False,
            enable_prompt_expansion=False,
        )
        print(f"  WaveSpeed task: {task_id}")
        result_url = client.wait(task_id)
        client.download(result_url, str(output_path))
        print(f"  Saved: {output_path}")

    print(f"Finished {len(images)} source image(s). Videos: {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
