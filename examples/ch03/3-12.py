# main.py

from io import BytesIO

from fastapi import FastAPI, File, status
from fastapi.responses import StreamingResponse
from models import generate_video, load_video_model
from PIL import Image
from utils import export_to_video_buffer

app = FastAPI()


@app.post(
    "/generate/video",
    responses={status.HTTP_200_OK: {"content": {"video/mp4": {}}}},
    response_class=StreamingResponse,
)
def serve_image_to_video_model_controller(
    image: bytes = File(...), num_frames: int = 25
):
    image = Image.open(BytesIO(image))
    model = load_video_model()
    frames = generate_video(model, image, num_frames)
    return StreamingResponse(export_to_video_buffer(frames), media_type="video/mp4")
