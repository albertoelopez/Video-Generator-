import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class ModelDownloader:

    MODELS = {
        "chatterbox": {
            "type": "pip",
            "package": "chatterbox-tts",
        },
        "echomimic_v3": {
            "type": "git",
            "repo": "https://github.com/antgroup/echomimic_v3.git",
            "huggingface": [
                ("BadToBest/EchoMimicV3", "transformer"),
                ("facebook/wav2vec2-base-960h", "wav2vec2-base-960h"),
            ],
        },
        "latentsync": {
            "type": "git",
            "repo": "https://github.com/bytedance/LatentSync.git",
            "huggingface": [
                ("ByteDance/LatentSync-1.6", "checkpoints"),
            ],
        },
        "hallo3": {
            "type": "git",
            "repo": "https://github.com/fudan-generative-vision/hallo3.git",
            "huggingface": [
                ("fudan-generative-ai/hallo3", "pretrained_models"),
            ],
        },
    }

    def __init__(self, models_dir: Path):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def download(self, model_name: str, force: bool = False) -> Path:
        if model_name not in self.MODELS:
            raise ValueError(f"Unknown model: {model_name}")

        model_config = self.MODELS[model_name]
        model_path = self.models_dir / model_name

        if model_path.exists() and not force:
            logger.info(f"Model {model_name} already exists at {model_path}")
            return model_path

        logger.info(f"Downloading {model_name}...")

        if model_config["type"] == "pip":
            self._install_pip(model_config["package"])
        elif model_config["type"] == "git":
            self._clone_repo(model_config["repo"], model_path)

            if "huggingface" in model_config:
                for hf_repo, local_dir in model_config["huggingface"]:
                    self._download_huggingface(hf_repo, model_path / local_dir)

        return model_path

    def _install_pip(self, package: str) -> None:
        cmd = ["pip", "install", package]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to install {package}: {result.stderr}")
        logger.info(f"Installed {package}")

    def _clone_repo(self, repo_url: str, target_path: Path) -> None:
        if target_path.exists():
            shutil.rmtree(target_path)

        cmd = ["git", "clone", "--depth", "1", repo_url, str(target_path)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to clone {repo_url}: {result.stderr}")
        logger.info(f"Cloned {repo_url} to {target_path}")

    def _download_huggingface(self, repo_id: str, target_path: Path) -> None:
        target_path.mkdir(parents=True, exist_ok=True)

        cmd = [
            "huggingface-cli", "download",
            repo_id,
            "--local-dir", str(target_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to download {repo_id}: {result.stderr}")
        logger.info(f"Downloaded {repo_id} to {target_path}")

    def download_all(self, force: bool = False) -> dict[str, Path]:
        results = {}
        for model_name in self.MODELS:
            try:
                results[model_name] = self.download(model_name, force)
            except Exception as e:
                logger.error(f"Failed to download {model_name}: {e}")
                results[model_name] = None
        return results

    def check_installed(self) -> dict[str, bool]:
        status = {}
        for model_name in self.MODELS:
            model_path = self.models_dir / model_name
            status[model_name] = model_path.exists()
        return status
