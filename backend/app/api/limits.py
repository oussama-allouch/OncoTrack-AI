from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ..document_processing.processor import MAX_FILE_BYTES


MAX_JSON_BYTES = 2 * 1024 * 1024


class ApiLimits:
    """Bound request bodies before decoding and disable caching of API responses."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api/v1"):
            await self.app(scope, receive, send)
            return

        async def secure_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [
                    (key, value)
                    for key, value in message.get("headers", [])
                    if key.lower() not in {b"cache-control", b"x-content-type-options"}
                ] + [
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                ]
            await send(message)

        path = scope["path"]
        upload = (
            scope["method"] == "POST"
            and path.startswith("/api/v1/examinations/")
            and path.endswith("/documents")
        )
        limit = MAX_FILE_BYTES if upload else MAX_JSON_BYTES
        if path == "/api/v1/auth/login":
            limit = 8192
        lengths = [value for key, value in scope["headers"] if key == b"content-length"]
        if lengths:
            try:
                if len(lengths) != 1 or not lengths[0].isdigit():
                    raise ValueError
                declared = int(lengths[0])
            except ValueError:
                await JSONResponse(
                    {"detail": "Invalid Content-Length"}, status_code=400
                )(scope, receive, secure_send)
                return
            if declared > limit:
                await JSONResponse(
                    {"detail": "Request body exceeds size limit"}, status_code=413
                )(scope, receive, secure_send)
                return
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            chunk = event.get("body", b"")
            if len(body) + len(chunk) > limit:
                await JSONResponse(
                    {"detail": "Request body exceeds size limit"}, status_code=413
                )(scope, receive, secure_send)
                return
            body.extend(chunk)
            if not event.get("more_body", False):
                break
        if lengths and len(body) != declared:
            await JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)(
                scope, receive, secure_send
            )
            return
        data = bytes(body)
        del body
        delivered = False

        async def read_body() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": data, "more_body": False}

        await self.app(scope, read_body, secure_send)
