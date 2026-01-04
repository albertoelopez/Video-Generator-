#!/bin/bash
set -e

echo "======================================"
echo "  Downloading AI Models              "
echo "======================================"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
MODELS_DIR="$PROJECT_DIR/models"

mkdir -p "$MODELS_DIR"

download_echomimic_v3() {
    echo ""
    echo "Downloading EchoMimic V3..."
    cd "$MODELS_DIR"

    if [ ! -d "echomimic_v3" ]; then
        git clone --depth 1 https://github.com/antgroup/echomimic_v3.git echomimic_v3
    fi

    cd echomimic_v3

    echo "Downloading transformer weights..."
    huggingface-cli download BadToBest/EchoMimicV3 --local-dir transformer --include "*.safetensors" "*.json"

    echo "Downloading Wav2Vec2..."
    huggingface-cli download facebook/wav2vec2-base-960h --local-dir wav2vec2-base-960h

    echo "Downloading base model..."
    huggingface-cli download alibaba-pai/Wan2.1-Fun-V1.1-1.3B-InP --local-dir Wan2.1-Fun-V1.1-1.3B-InP

    echo "EchoMimic V3 download complete!"
}

download_latentsync() {
    echo ""
    echo "Downloading LatentSync..."
    cd "$MODELS_DIR"

    if [ ! -d "latentsync" ]; then
        git clone --depth 1 https://github.com/bytedance/LatentSync.git latentsync
    fi

    cd latentsync

    echo "Downloading LatentSync checkpoints..."
    huggingface-cli download ByteDance/LatentSync-1.6 latentsync_unet.pt --local-dir checkpoints
    huggingface-cli download ByteDance/LatentSync-1.6 whisper/tiny.pt --local-dir checkpoints

    echo "LatentSync download complete!"
}

download_hallo3() {
    echo ""
    echo "Downloading Hallo3..."
    cd "$MODELS_DIR"

    if [ ! -d "hallo3" ]; then
        git clone --depth 1 https://github.com/fudan-generative-vision/hallo3.git hallo3
    fi

    cd hallo3

    echo "Downloading Hallo3 pretrained models..."
    huggingface-cli download fudan-generative-ai/hallo3 --local-dir pretrained_models

    echo "Hallo3 download complete!"
}

case "${1:-all}" in
    echomimic_v3|echomimic)
        download_echomimic_v3
        ;;
    latentsync)
        download_latentsync
        ;;
    hallo3)
        download_hallo3
        ;;
    all)
        download_echomimic_v3
        download_latentsync
        download_hallo3
        ;;
    *)
        echo "Usage: $0 [echomimic_v3|latentsync|hallo3|all]"
        exit 1
        ;;
esac

echo ""
echo "======================================"
echo "  Model download complete!           "
echo "======================================"
