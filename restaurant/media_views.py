import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404


def serve_media(request, path):
    """Serve production media while preventing escapes from MEDIA_ROOT."""
    try:
        media_root = Path(settings.MEDIA_ROOT).resolve()
        requested_file = (media_root / path).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise Http404('Dosya bulunamadı.') from exc

    try:
        requested_file.relative_to(media_root)
    except ValueError as exc:
        raise Http404('Dosya bulunamadı.') from exc

    if not requested_file.is_file():
        raise Http404('Dosya bulunamadı.')

    content_type, encoding = mimetypes.guess_type(requested_file.name)
    try:
        response = FileResponse(
            requested_file.open('rb'),
            content_type=content_type or 'application/octet-stream',
        )
    except OSError as exc:
        raise Http404('Dosya bulunamadı.') from exc

    if encoding:
        response.headers['Content-Encoding'] = encoding
    return response
