import logging
from pathlib import Path
from typing import Optional, Union, Tuple

import torch
import torchaudio
import numpy as np

logger = logging.getLogger(__name__)


def load_audio(
    path: Union[str, Path],
    target_sr: Optional[int] = None,
) -> Tuple[torch.Tensor, int]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    waveform, sample_rate = torchaudio.load(str(path))

    if target_sr and sample_rate != target_sr:
        waveform = resample_audio(waveform, sample_rate, target_sr)
        sample_rate = target_sr

    return waveform, sample_rate


def save_audio(
    waveform: torch.Tensor,
    path: Union[str, Path],
    sample_rate: int,
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if waveform.dim() == 1:
        waveform = waveform.unsqueeze(0)

    torchaudio.save(str(path), waveform.cpu(), sample_rate)
    logger.info(f"Audio saved to: {path}")
    return path


def resample_audio(
    waveform: torch.Tensor,
    orig_sr: int,
    target_sr: int,
) -> torch.Tensor:
    if orig_sr == target_sr:
        return waveform

    resampler = torchaudio.transforms.Resample(orig_sr, target_sr)
    return resampler(waveform)


def get_audio_duration(path: Union[str, Path]) -> float:
    path = Path(path)
    info = torchaudio.info(str(path))
    return info.num_frames / info.sample_rate


def convert_to_wav(
    input_path: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
    sample_rate: int = 16000,
) -> Path:
    input_path = Path(input_path)

    if output_path is None:
        output_path = input_path.with_suffix(".wav")
    else:
        output_path = Path(output_path)

    waveform, orig_sr = load_audio(input_path)

    if orig_sr != sample_rate:
        waveform = resample_audio(waveform, orig_sr, sample_rate)

    if waveform.shape[0] > 1:
        waveform = waveform.mean(dim=0, keepdim=True)

    save_audio(waveform, output_path, sample_rate)
    return output_path


def normalize_audio(waveform: torch.Tensor, target_db: float = -20.0) -> torch.Tensor:
    rms = torch.sqrt(torch.mean(waveform ** 2))
    if rms > 0:
        target_rms = 10 ** (target_db / 20)
        waveform = waveform * (target_rms / rms)
    return torch.clamp(waveform, -1.0, 1.0)


def trim_silence(
    waveform: torch.Tensor,
    sample_rate: int,
    threshold_db: float = -40.0,
    min_silence_duration: float = 0.1,
) -> torch.Tensor:
    try:
        import librosa
        waveform_np = waveform.squeeze().numpy()
        trimmed, _ = librosa.effects.trim(
            waveform_np,
            top_db=abs(threshold_db),
        )
        return torch.from_numpy(trimmed).unsqueeze(0)
    except ImportError:
        logger.warning("librosa not available, skipping silence trimming")
        return waveform
