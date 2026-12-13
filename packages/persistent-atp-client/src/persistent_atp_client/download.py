"""Bounded artifact downloads. Parts are scoped to the original artifact grant."""
import base64
import hashlib

from .errors import HashMismatch, ReceiverProtocolError, TransientUnavailable

PART_SIZE = 4 * 1024 * 1024
INLINE_LIMIT = 16 * 1024 * 1024
MAX_DOWNLOAD = 128 * 1024 * 1024
FORMAT = "persistent-atp-artifact-parts-v1"


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def response(data, query):
    if "part" in query:
        part, = query["part"]
        start = int(part) * PART_SIZE
        if not 0 <= start < len(data) or len(data) > MAX_DOWNLOAD:
            raise ValueError("part out of bounds")
        data = data[start:start + PART_SIZE]
    elif query.get("parts") == ["1"] and len(data) > INLINE_LIMIT:
        if len(data) > MAX_DOWNLOAD:
            raise ValueError("artifact exceeds download limit")
        return {"format": FORMAT, "size": len(data), "hash": digest(data),
                "parts": [digest(data[i:i + PART_SIZE]) for i in range(0, len(data), PART_SIZE)]}
    return {"content_base64": base64.b64encode(data).decode("ascii")}


def decode(body, limit):
    if not isinstance(body, dict) or set(body) != {"content_base64"} or not isinstance(body["content_base64"], str):
        raise ReceiverProtocolError("invalid artifact response")
    raw = base64.b64decode(body["content_base64"], validate=True)
    if len(raw) > limit:
        raise ReceiverProtocolError("oversized artifact response")
    return raw


async def download(request, path, ref):
    manifest = await request("GET", path + "?parts=1")
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
        return decode(manifest, INLINE_LIMIT)
    size, parts = manifest.get("size"), manifest.get("parts")
    if (set(manifest) != {"format", "size", "hash", "parts"} or manifest["hash"] != ref.hash
            or type(size) is not int or not INLINE_LIMIT < size <= MAX_DOWNLOAD
            or ref.size_bytes not in (None, size) or not isinstance(parts, list)
            or len(parts) != (size + PART_SIZE - 1) // PART_SIZE):
        raise ReceiverProtocolError("invalid artifact parts manifest")
    result = bytearray()
    for index, expected in enumerate(parts):
        # Fetch only the original authorized path. Retry an interrupted part
        # once without repeating a successful download or any mutation.
        part_path = path + "?part=" + str(index)
        try:
            body = await request("GET", part_path)
        except TransientUnavailable:
            body = await request("GET", part_path)
        part = decode(body, PART_SIZE)
        if len(part) != min(PART_SIZE, size - len(result)) or digest(part) != expected:
            raise HashMismatch("artifact part does not match the manifest")
        result.extend(part)
    if digest(result) != ref.hash:
        raise HashMismatch("reassembled artifact differs from requested hash")
    return bytes(result)
