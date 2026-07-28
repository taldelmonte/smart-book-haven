import logging

import requests
from fastapi import APIRouter, Depends, HTTPException, status

from backend.auth.dependencies import CurrentUser, require_librarian
from backend.gateways.cloudinary import CloudinaryGateway
from backend.schemas.image import CoverUploadRequest, CoverUploadResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/gateway/images", tags=["Gateway"])
_gateway = CloudinaryGateway()


@router.post("/covers", response_model=CoverUploadResponse)
async def upload_cover_image(
    request: CoverUploadRequest,
    _current_user: CurrentUser = Depends(require_librarian),
) -> CoverUploadResponse:
    try:
        url = _gateway.upload_cover(
            filename=request.filename,
            content_base64=request.content_base64,
            content_type=request.content_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except requests.RequestException:
        logger.exception("Cloudinary cover upload failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cover upload failed",
        )
    return CoverUploadResponse(url=url)
