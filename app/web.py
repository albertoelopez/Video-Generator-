import asyncio
import logging
from pathlib import Path
from typing import Optional, Tuple
import tempfile

import gradio as gr

from src.config import Config, get_config
from src.pipeline import VideoGeneratorPipeline, GenerationRequest, GenerationMode
from src.animation import AnimatorFactory

logger = logging.getLogger(__name__)


class VideoGeneratorApp:

    def __init__(self, config: Config):
        self.config = config
        self.pipeline: Optional[VideoGeneratorPipeline] = None
        self._progress_value = 0.0
        self._status_text = ""

    def _update_progress(self, status: str, progress: float) -> None:
        self._progress_value = progress
        self._status_text = status

    async def _init_pipeline(self) -> VideoGeneratorPipeline:
        if self.pipeline is None:
            self.pipeline = VideoGeneratorPipeline(
                self.config,
                progress_callback=self._update_progress,
            )
            await self.pipeline.initialize()
        return self.pipeline

    def text_to_video(
        self,
        image: str,
        text: str,
        animator: str,
        emotion: float,
        enhance_prompt: bool,
        scene_prompt: str,
        progress=gr.Progress(),
    ) -> Tuple[Optional[str], str]:
        if not image:
            return None, "Please upload an image"
        if not text:
            return None, "Please enter text"

        request = GenerationRequest(
            image_path=Path(image),
            text=text,
            mode=GenerationMode.TEXT_TO_VIDEO,
            animator=animator,
            emotion_exaggeration=emotion,
            enhance_prompt=enhance_prompt,
            prompt=scene_prompt if scene_prompt else None,
        )

        async def run():
            pipeline = await self._init_pipeline()
            return await pipeline.generate(request)

        progress(0, desc="Starting...")
        result = asyncio.run(run())

        if result.status.value == "completed":
            return str(result.video_path), f"Generated successfully in {result.duration:.1f}s"
        else:
            return None, f"Error: {result.error}"

    def audio_to_video(
        self,
        image: str,
        audio: str,
        animator: str,
        scene_prompt: str,
        progress=gr.Progress(),
    ) -> Tuple[Optional[str], str]:
        if not image:
            return None, "Please upload an image"
        if not audio:
            return None, "Please upload an audio file"

        request = GenerationRequest(
            image_path=Path(image),
            audio_path=Path(audio),
            mode=GenerationMode.AUDIO_TO_VIDEO,
            animator=animator,
            prompt=scene_prompt if scene_prompt else None,
        )

        async def run():
            pipeline = await self._init_pipeline()
            return await pipeline.generate(request)

        progress(0, desc="Processing...")
        result = asyncio.run(run())

        if result.status.value == "completed":
            return str(result.video_path), f"Generated successfully in {result.duration:.1f}s"
        else:
            return None, f"Error: {result.error}"

    def lip_sync(
        self,
        video: str,
        audio: str,
        progress=gr.Progress(),
    ) -> Tuple[Optional[str], str]:
        if not video:
            return None, "Please upload a video"
        if not audio:
            return None, "Please upload an audio file"

        request = GenerationRequest(
            video_path=Path(video),
            audio_path=Path(audio),
            mode=GenerationMode.LIP_SYNC,
        )

        async def run():
            pipeline = await self._init_pipeline()
            return await pipeline.generate(request)

        progress(0, desc="Syncing lips...")
        result = asyncio.run(run())

        if result.status.value == "completed":
            return str(result.video_path), f"Lip-sync completed in {result.duration:.1f}s"
        else:
            return None, f"Error: {result.error}"


def create_app(config: Optional[Config] = None) -> gr.Blocks:
    config = config or get_config()
    app = VideoGeneratorApp(config)

    with gr.Blocks(title="AI Video Generator", theme=gr.themes.Soft()) as demo:
        gr.Markdown("""
        # AI Video Generator
        Generate lip-synced videos from images and text/audio using state-of-the-art AI models.
        """)

        with gr.Tabs():
            with gr.TabItem("Text to Video"):
                with gr.Row():
                    with gr.Column(scale=1):
                        t2v_image = gr.Image(
                            label="Portrait Image",
                            type="filepath",
                            height=300,
                        )
                        t2v_text = gr.Textbox(
                            label="Text to speak",
                            placeholder="Enter the text you want the character to say...",
                            lines=3,
                        )
                        with gr.Row():
                            t2v_animator = gr.Dropdown(
                                label="Animation Engine",
                                choices=["auto", "echomimic_v3", "latentsync", "hallo3"],
                                value="auto",
                            )
                            t2v_emotion = gr.Slider(
                                label="Emotion Intensity",
                                minimum=0.0,
                                maximum=2.0,
                                value=1.0,
                                step=0.1,
                            )
                        t2v_enhance = gr.Checkbox(
                            label="Enhance prompt with LLM",
                            value=True,
                        )
                        t2v_scene = gr.Textbox(
                            label="Scene Description (optional)",
                            placeholder="Describe the scene...",
                            lines=2,
                        )
                        t2v_btn = gr.Button("Generate Video", variant="primary")

                    with gr.Column(scale=1):
                        t2v_output = gr.Video(label="Generated Video")
                        t2v_status = gr.Textbox(label="Status", interactive=False)

                t2v_btn.click(
                    app.text_to_video,
                    inputs=[t2v_image, t2v_text, t2v_animator, t2v_emotion, t2v_enhance, t2v_scene],
                    outputs=[t2v_output, t2v_status],
                )

            with gr.TabItem("Audio to Video"):
                with gr.Row():
                    with gr.Column(scale=1):
                        a2v_image = gr.Image(
                            label="Portrait Image",
                            type="filepath",
                            height=300,
                        )
                        a2v_audio = gr.Audio(
                            label="Audio File",
                            type="filepath",
                        )
                        a2v_animator = gr.Dropdown(
                            label="Animation Engine",
                            choices=["auto", "echomimic_v3", "latentsync", "hallo3"],
                            value="auto",
                        )
                        a2v_scene = gr.Textbox(
                            label="Scene Description (optional)",
                            placeholder="Describe the scene...",
                            lines=2,
                        )
                        a2v_btn = gr.Button("Generate Video", variant="primary")

                    with gr.Column(scale=1):
                        a2v_output = gr.Video(label="Generated Video")
                        a2v_status = gr.Textbox(label="Status", interactive=False)

                a2v_btn.click(
                    app.audio_to_video,
                    inputs=[a2v_image, a2v_audio, a2v_animator, a2v_scene],
                    outputs=[a2v_output, a2v_status],
                )

            with gr.TabItem("Lip Sync"):
                with gr.Row():
                    with gr.Column(scale=1):
                        ls_video = gr.Video(
                            label="Input Video",
                        )
                        ls_audio = gr.Audio(
                            label="New Audio",
                            type="filepath",
                        )
                        ls_btn = gr.Button("Sync Lips", variant="primary")

                    with gr.Column(scale=1):
                        ls_output = gr.Video(label="Synced Video")
                        ls_status = gr.Textbox(label="Status", interactive=False)

                ls_btn.click(
                    app.lip_sync,
                    inputs=[ls_video, ls_audio],
                    outputs=[ls_output, ls_status],
                )

        gr.Markdown("""
        ---
        **Powered by:** EchoMimic V3 | LatentSync | Hallo3 | Chatterbox TTS

        **Tips:**
        - Use high-quality portrait images with clear faces
        - For best lip-sync, use clear audio without background music
        - The "auto" animator will select the best engine based on your GPU
        """)

    return demo


def main():
    config = get_config()
    app = create_app(config)
    app.launch(
        server_name=config.web.host,
        server_port=config.web.port,
        share=config.web.share,
    )


if __name__ == "__main__":
    main()
