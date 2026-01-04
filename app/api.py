import asyncio
import logging
import uuid
import shutil
from pathlib import Path
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.config import get_config
from src.pipeline import VideoGeneratorPipeline, GenerationRequest, GenerationMode

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Video Generator API",
    description="Generate lip-synced videos from images and text/audio",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

config = get_config()
pipeline: Optional[VideoGeneratorPipeline] = None

UPLOAD_DIR = Path("./uploads")
OUTPUT_DIR = Path("./outputs")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

jobs: dict = {}


class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: float
    message: str
    video_url: Optional[str] = None
    audio_url: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


class GenerateTextRequest(BaseModel):
    text: str
    animator: str = "auto"
    emotion: float = 1.0
    enhance_prompt: bool = True
    scene_prompt: Optional[str] = None


async def get_pipeline() -> VideoGeneratorPipeline:
    global pipeline
    if pipeline is None:
        pipeline = VideoGeneratorPipeline(config)
        await pipeline.initialize()
    return pipeline


def save_upload(file: UploadFile, prefix: str) -> Path:
    ext = Path(file.filename).suffix
    filename = f"{prefix}_{uuid.uuid4().hex[:8]}{ext}"
    filepath = UPLOAD_DIR / filename
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return filepath


@app.get("/")
async def root():
    return {"message": "AI Video Generator API", "version": "1.0.0"}


@app.get("/api/health")
async def health():
    return {"status": "healthy", "gpu_available": True}


@app.get("/api/animators")
async def list_animators():
    return {
        "animators": [
            {"id": "auto", "name": "Auto Select", "description": "Automatically select based on GPU"},
            {"id": "latentsync", "name": "LatentSync", "description": "Best for lip-sync (8GB VRAM)"},
            {"id": "echomimic_v3", "name": "EchoMimic V3", "description": "Full-body animation (12GB VRAM)"},
            {"id": "hallo3", "name": "Hallo3", "description": "High-quality avatars (24GB VRAM)"},
        ]
    }


@app.post("/api/generate/text-to-video")
async def generate_text_to_video(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(...),
    text: str = Form(...),
    animator: str = Form("auto"),
    emotion: float = Form(1.0),
    enhance_prompt: bool = Form(True),
    scene_prompt: Optional[str] = Form(None),
):
    job_id = str(uuid.uuid4())
    image_path = save_upload(image, "image")

    jobs[job_id] = {
        "status": "pending",
        "progress": 0.0,
        "message": "Job queued",
        "created_at": datetime.now().isoformat(),
    }

    async def process_job():
        try:
            jobs[job_id]["status"] = "processing"
            jobs[job_id]["message"] = "Initializing pipeline..."
            jobs[job_id]["progress"] = 0.1

            pipe = await get_pipeline()

            def update_progress(status: str, progress: float):
                jobs[job_id]["message"] = status
                jobs[job_id]["progress"] = progress

            pipe.progress_callback = update_progress

            request = GenerationRequest(
                image_path=image_path,
                text=text,
                mode=GenerationMode.TEXT_TO_VIDEO,
                animator=animator,
                emotion_exaggeration=emotion,
                enhance_prompt=enhance_prompt,
                prompt=scene_prompt,
                output_dir=OUTPUT_DIR,
            )

            result = await pipe.generate(request)

            if result.status.value == "completed":
                jobs[job_id]["status"] = "completed"
                jobs[job_id]["progress"] = 1.0
                jobs[job_id]["message"] = "Video generated successfully"
                jobs[job_id]["video_url"] = f"/api/files/{result.video_path.name}"
                if result.audio_path:
                    jobs[job_id]["audio_url"] = f"/api/files/{result.audio_path.name}"
            else:
                jobs[job_id]["status"] = "failed"
                jobs[job_id]["error"] = result.error

            jobs[job_id]["completed_at"] = datetime.now().isoformat()

        except Exception as e:
            logger.exception(f"Job {job_id} failed")
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = str(e)
            jobs[job_id]["completed_at"] = datetime.now().isoformat()

    background_tasks.add_task(lambda: asyncio.run(process_job()))

    return {"job_id": job_id, "status": "pending"}


@app.post("/api/generate/audio-to-video")
async def generate_audio_to_video(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(...),
    audio: UploadFile = File(...),
    animator: str = Form("auto"),
    scene_prompt: Optional[str] = Form(None),
):
    job_id = str(uuid.uuid4())
    image_path = save_upload(image, "image")
    audio_path = save_upload(audio, "audio")

    jobs[job_id] = {
        "status": "pending",
        "progress": 0.0,
        "message": "Job queued",
        "created_at": datetime.now().isoformat(),
    }

    async def process_job():
        try:
            jobs[job_id]["status"] = "processing"
            jobs[job_id]["progress"] = 0.1

            pipe = await get_pipeline()

            def update_progress(status: str, progress: float):
                jobs[job_id]["message"] = status
                jobs[job_id]["progress"] = progress

            pipe.progress_callback = update_progress

            request = GenerationRequest(
                image_path=image_path,
                audio_path=audio_path,
                mode=GenerationMode.AUDIO_TO_VIDEO,
                animator=animator,
                prompt=scene_prompt,
                output_dir=OUTPUT_DIR,
            )

            result = await pipe.generate(request)

            if result.status.value == "completed":
                jobs[job_id]["status"] = "completed"
                jobs[job_id]["progress"] = 1.0
                jobs[job_id]["message"] = "Video generated successfully"
                jobs[job_id]["video_url"] = f"/api/files/{result.video_path.name}"
            else:
                jobs[job_id]["status"] = "failed"
                jobs[job_id]["error"] = result.error

            jobs[job_id]["completed_at"] = datetime.now().isoformat()

        except Exception as e:
            logger.exception(f"Job {job_id} failed")
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = str(e)
            jobs[job_id]["completed_at"] = datetime.now().isoformat()

    background_tasks.add_task(lambda: asyncio.run(process_job()))

    return {"job_id": job_id, "status": "pending"}


@app.post("/api/generate/lip-sync")
async def generate_lip_sync(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
):
    job_id = str(uuid.uuid4())
    video_path = save_upload(video, "video")
    audio_path = save_upload(audio, "audio")

    jobs[job_id] = {
        "status": "pending",
        "progress": 0.0,
        "message": "Job queued",
        "created_at": datetime.now().isoformat(),
    }

    async def process_job():
        try:
            jobs[job_id]["status"] = "processing"
            jobs[job_id]["progress"] = 0.1

            pipe = await get_pipeline()

            def update_progress(status: str, progress: float):
                jobs[job_id]["message"] = status
                jobs[job_id]["progress"] = progress

            pipe.progress_callback = update_progress

            request = GenerationRequest(
                video_path=video_path,
                audio_path=audio_path,
                mode=GenerationMode.LIP_SYNC,
                output_dir=OUTPUT_DIR,
            )

            result = await pipe.generate(request)

            if result.status.value == "completed":
                jobs[job_id]["status"] = "completed"
                jobs[job_id]["progress"] = 1.0
                jobs[job_id]["message"] = "Lip-sync completed"
                jobs[job_id]["video_url"] = f"/api/files/{result.video_path.name}"
            else:
                jobs[job_id]["status"] = "failed"
                jobs[job_id]["error"] = result.error

            jobs[job_id]["completed_at"] = datetime.now().isoformat()

        except Exception as e:
            logger.exception(f"Job {job_id} failed")
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = str(e)
            jobs[job_id]["completed_at"] = datetime.now().isoformat()

    background_tasks.add_task(lambda: asyncio.run(process_job()))

    return {"job_id": job_id, "status": "pending"}


@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatus(job_id=job_id, **jobs[job_id])


@app.get("/api/jobs")
async def list_jobs():
    return [JobStatus(job_id=jid, **data) for jid, data in jobs.items()]


@app.get("/api/files/{filename}")
async def get_file(filename: str):
    filepath = OUTPUT_DIR / filename
    if not filepath.exists():
        filepath = UPLOAD_DIR / filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(filepath)


def create_api_app():
    return app


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
