import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional, Union, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class VideoInfo:
    width: int
    height: int
    fps: float
    duration: float
    codec: str
    has_audio: bool


def get_ffmpeg_path() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("FFmpeg not found. Please install FFmpeg.")
    return ffmpeg


def get_video_info(path: Union[str, Path]) -> VideoInfo:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Video file not found: {path}")

    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        raise RuntimeError("FFprobe not found. Please install FFmpeg.")

    cmd = [
        ffprobe, "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        str(path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFprobe failed: {result.stderr}")

    import json
    data = json.loads(result.stdout)

    video_stream = None
    has_audio = False

    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video" and video_stream is None:
            video_stream = stream
        elif stream.get("codec_type") == "audio":
            has_audio = True

    if video_stream is None:
        raise RuntimeError("No video stream found")

    fps_parts = video_stream.get("r_frame_rate", "25/1").split("/")
    fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else 25.0

    duration = float(data.get("format", {}).get("duration", 0))

    return VideoInfo(
        width=int(video_stream.get("width", 0)),
        height=int(video_stream.get("height", 0)),
        fps=fps,
        duration=duration,
        codec=video_stream.get("codec_name", "unknown"),
        has_audio=has_audio,
    )


def create_static_video(
    image_path: Union[str, Path],
    audio_path: Union[str, Path],
    output_path: Union[str, Path],
    fps: int = 25,
) -> Path:
    image_path = Path(image_path)
    audio_path = Path(audio_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = get_ffmpeg_path()

    cmd = [
        ffmpeg, "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        "-r", str(fps),
        str(output_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"FFmpeg failed: {result.stderr}")
        raise RuntimeError(f"Failed to create video: {result.stderr}")

    logger.info(f"Static video created: {output_path}")
    return output_path


def merge_audio_video(
    video_path: Union[str, Path],
    audio_path: Union[str, Path],
    output_path: Union[str, Path],
    replace_audio: bool = True,
) -> Path:
    video_path = Path(video_path)
    audio_path = Path(audio_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = get_ffmpeg_path()

    if replace_audio:
        cmd = [
            ffmpeg, "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            str(output_path)
        ]
    else:
        cmd = [
            ffmpeg, "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=shortest",
            str(output_path)
        ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"FFmpeg failed: {result.stderr}")
        raise RuntimeError(f"Failed to merge audio/video: {result.stderr}")

    logger.info(f"Merged video created: {output_path}")
    return output_path


def resize_video(
    input_path: Union[str, Path],
    output_path: Union[str, Path],
    width: Optional[int] = None,
    height: Optional[int] = None,
    maintain_aspect: bool = True,
) -> Path:
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = get_ffmpeg_path()

    if maintain_aspect:
        if width and not height:
            scale = f"scale={width}:-2"
        elif height and not width:
            scale = f"scale=-2:{height}"
        else:
            scale = f"scale={width}:{height}:force_original_aspect_ratio=decrease"
    else:
        scale = f"scale={width}:{height}"

    cmd = [
        ffmpeg, "-y",
        "-i", str(input_path),
        "-vf", scale,
        "-c:a", "copy",
        str(output_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to resize video: {result.stderr}")

    return output_path


def extract_frames(
    video_path: Union[str, Path],
    output_dir: Union[str, Path],
    fps: Optional[float] = None,
) -> list[Path]:
    video_path = Path(video_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg = get_ffmpeg_path()

    cmd = [
        ffmpeg, "-y",
        "-i", str(video_path),
    ]

    if fps:
        cmd.extend(["-vf", f"fps={fps}"])

    cmd.append(str(output_dir / "frame_%05d.png"))

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to extract frames: {result.stderr}")

    return sorted(output_dir.glob("frame_*.png"))
