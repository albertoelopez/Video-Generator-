#!/bin/bash
set -e

echo "======================================"
echo "  AI Video Generator - Setup Script  "
echo "======================================"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

command -v conda &> /dev/null && HAS_CONDA=true || HAS_CONDA=false

if [ "$HAS_CONDA" = true ]; then
    echo "Creating conda environment..."
    conda create -n videogen python=3.10 -y || true
    eval "$(conda shell.bash hook)"
    conda activate videogen
else
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
fi

echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "Installing PyTorch with CUDA..."
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

echo "Installing Chatterbox TTS..."
pip install chatterbox-tts

echo "Checking FFmpeg..."
if ! command -v ffmpeg &> /dev/null; then
    echo "FFmpeg not found. Please install FFmpeg:"
    echo "  Ubuntu/Debian: sudo apt install ffmpeg"
    echo "  macOS: brew install ffmpeg"
    echo "  Windows: choco install ffmpeg"
else
    echo "FFmpeg found: $(which ffmpeg)"
fi

mkdir -p models outputs temp examples

echo ""
echo "======================================"
echo "  Setup complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "  1. Set your GROQ_API_KEY environment variable (optional)"
echo "  2. Download animation models:"
echo "     python -m app.cli setup --all"
echo "  3. Run the web UI:"
echo "     python -m app.cli web"
echo "  4. Or use the CLI:"
echo "     python -m app.cli generate image.jpg 'Hello world!'"
echo ""
