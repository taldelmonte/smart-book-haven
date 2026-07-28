import hashlib
import time
from typing import Any

import requests

from backend.config import get_settings


class CloudinaryGateway:
    def upload_cover(
        self,
        filename: str,
        content_base64: str,
        content_type: str,
    ) -> str:
        settings = get_settings()
        if not (
            settings.cloudinary_cloud_name
            and settings.cloudinary_api_key
            and settings.cloudinary_api_secret
        ):
            raise ValueError("Cloudinary configuration incomplete")

        timestamp = int(time.time())
        public_id = _clean_public_id(filename)
        params_to_sign = {
            "folder": settings.cloudinary_upload_folder,
            "public_id": public_id,
            "timestamp": str(timestamp),
        }
        signature = _sign_params(params_to_sign, settings.cloudinary_api_secret)
        payload: dict[str, Any] = {
            **params_to_sign,
            "api_key": settings.cloudinary_api_key,
            "signature": signature,
            "file": f"data:{content_type};base64,{content_base64}",
        }
        response = requests.post(
            f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload",
            data=payload,
            timeout=30,
        )
        response.raise_for_status()
        body = response.json()
        secure_url = body.get("secure_url")
        if not isinstance(secure_url, str) or not secure_url:
            raise ValueError("Cloudinary response did not include secure_url")
        return secure_url


def _clean_public_id(filename: str) -> str:
    stem = filename.rsplit(".", 1)[0].strip().lower()
    cleaned = "".join(char if char.isalnum() else "-" for char in stem)
    return cleaned.strip("-") or f"cover-{int(time.time())}"


def _sign_params(params: dict[str, str], api_secret: str) -> str:
    serialized = "&".join(f"{key}={params[key]}" for key in sorted(params))
    return hashlib.sha1(f"{serialized}{api_secret}".encode("utf-8")).hexdigest()
