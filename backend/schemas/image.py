from pydantic import BaseModel, Field


class CoverUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_base64: str = Field(min_length=1)
    content_type: str = Field(default="image/jpeg", max_length=100)


class CoverUploadResponse(BaseModel):
    url: str
