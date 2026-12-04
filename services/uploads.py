"""Safe file upload and authorized download helpers for hospital verification documents."""

import os
import uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename: str) -> bool:
    """Check whether filename has an allowed document/image extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_hospital_document(file_storage, hospital_id: int) -> dict | None:
    """Validate and safely store an uploaded hospital document on disk.

    Returns metadata dict on success, or None if no file provided.
    Raises ValueError if file type or content is invalid.
    """
    if not file_storage or not file_storage.filename:
        return None

    original = secure_filename(file_storage.filename)
    if not original or not allowed_file(original):
        raise ValueError("Unsupported file type. Allowed formats: PDF, PNG, JPG, JPEG.")

    ext = original.rsplit(".", 1)[1].lower()
    unique_name = f"hosp_{hospital_id}_{uuid.uuid4().hex[:12]}.{ext}"

    upload_root = Path(current_app.config["UPLOAD_FOLDER"])
    upload_root.mkdir(parents=True, exist_ok=True)
    dest_path = upload_root / unique_name

    file_storage.save(str(dest_path))
    file_size = dest_path.stat().st_size
    if file_size == 0:
        dest_path.unlink(missing_ok=True)
        raise ValueError("Uploaded file is empty.")

    return {
        "original_filename": original,
        "stored_filename": unique_name,
        "file_size": file_size,
    }
