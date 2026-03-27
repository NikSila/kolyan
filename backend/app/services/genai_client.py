"""Shared Google GenAI client factory.

Uses Vertex AI with service account (ADC) authentication only.
Requires GOOGLE_CLOUD_PROJECT and GOOGLE_APPLICATION_CREDENTIALS.
"""

from __future__ import annotations

from typing import Any

from google import genai

from backend.app.config import settings


def _apply_vertex_sdk_patches() -> None:
    """Vertex fetchPredictOperation / LRO JSON sometimes differs from what google-genai maps.

    - LRO success payload may appear under `result` instead of `response`.
    - Video list may be named `predictions` or `generatedVideos` instead of `videos`.
    """
    import google.genai.models as gmodels

    _orig_op = gmodels._GenerateVideosOperation_from_vertex

    def _patched_op(
        from_object: Any,
        parent_object: Any = None,
        root_object: Any = None,
    ) -> dict[str, Any]:
        if isinstance(from_object, dict):
            d = dict(from_object)
            if d.get("response") is None and d.get("result") is not None:
                d["response"] = d["result"]
            from_object = d
        return _orig_op(from_object, parent_object, root_object)

    gmodels._GenerateVideosOperation_from_vertex = _patched_op

    _orig_vr = gmodels._GenerateVideosResponse_from_vertex

    def _patched_vr(
        from_object: Any,
        parent_object: Any = None,
        root_object: Any = None,
    ) -> dict[str, Any]:
        if isinstance(from_object, dict):
            d = dict(from_object)
            if d.get("videos") is None:
                if d.get("predictions") is not None:
                    d["videos"] = d["predictions"]
                elif d.get("generatedVideos") is not None:
                    d["videos"] = d["generatedVideos"]
            from_object = d
        return _orig_vr(from_object, parent_object, root_object)

    gmodels._GenerateVideosResponse_from_vertex = _patched_vr

    _orig_gv = gmodels._GeneratedVideo_from_vertex

    def _patched_gv(
        from_object: Any,
        parent_object: Any = None,
        root_object: Any = None,
    ) -> dict[str, Any]:
        if isinstance(from_object, dict) and from_object.get("_self") is None:
            if any(
                k in from_object
                for k in ("gcsUri", "bytesBase64Encoded", "mimeType")
            ):
                from_object = {"_self": from_object}
            elif from_object.get("video") is not None:
                from_object = {"_self": from_object["video"]}
        return _orig_gv(from_object, parent_object, root_object)

    gmodels._GeneratedVideo_from_vertex = _patched_gv


_apply_vertex_sdk_patches()


def make_client() -> genai.Client:
    if not settings.google_cloud_project:
        raise RuntimeError(
            "GOOGLE_CLOUD_PROJECT must be set. "
            "Vertex AI with service account is the only supported mode."
        )
    return genai.Client(
        vertexai=True,
        project=settings.google_cloud_project,
        location=settings.google_cloud_location,
    )
