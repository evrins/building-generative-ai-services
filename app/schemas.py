import uuid
from datetime import datetime
from typing import Literal, Annotated

from pydantic import BaseModel, Field, IPvAnyAddress, PositiveInt, HttpUrl, validate_call, AfterValidator, \
    computed_field

from app.utils import count_tokens

VoicePresets = Literal["v2/en_speaker_1", "v2/en_speaker_9"]

ImageSize = Annotated[tuple[PositiveInt, PositiveInt], "Width and height of an image in pixels"]
SupportedModels = Annotated[Literal["tinysd", "sd1.5"], "Supported image generation models"]


@validate_call
def is_square_image(value: ImageSize) -> ImageSize:
    if value[0] / value[1] != 1:
        raise ValueError("Only square images are supported")

    if value[0] not in [512, 1024]:
        raise ValueError(f"Invalid output size: {value} - expected 512 or 1024")

    return value


@validate_call
def is_valid_inference_step(num_inference_steps: int, model: SupportedModels) -> int:
    if model == "tinysd" and num_inference_steps > 2_000:
        raise ValueError(f"TinySD model cannot have more than 2_000 inference step")

    return num_inference_steps


OutputSize = Annotated[ImageSize, AfterValidator(is_square_image)]
InferenceSteps = Annotated[int, AfterValidator(lambda v, values: is_valid_inference_step(v, values['model']))]


class ModelRequest(BaseModel):
    prompt: Annotated[str, Field(min_length=1, max_length=10_000)]


class ModelResponse(BaseModel):
    request_id: Annotated[str, Field(default_factory=lambda: uuid.uuid4().hex)]
    ip: Annotated[str, IPvAnyAddress] | None
    content: Annotated[str | None, Field(min_length=0, max_length=10_000)]
    created_at: datetime = datetime.now()


class TextModelRequest(ModelRequest):
    model: Literal["gpt-3.5-turbo", "gpt-4o"]
    temperature: Annotated[float, Field(ge=0.0, le=1.0, default=0.0)]


class TextModelResponse(ModelResponse):
    model: SupportedModels
    price: Annotated[float, Field(ge=0.0, default=0.01)]
    temperature: Annotated[float, Field(ge=0.0, le=1.0, default=0.0)]

    @computed_field
    @property
    def tokens(self) -> int:
        return count_tokens(self.content)

    @computed_field
    @property
    def cost(self) -> float:
        return self.price * self.tokens


class ImageModelRequest(ModelRequest):
    model: SupportedModels
    output_size: OutputSize
    num_inference_steps: InferenceSteps = 200


class ImageModelResponse(ModelResponse):
    size: ImageSize
    url: Annotated[str, HttpUrl] | None = None
