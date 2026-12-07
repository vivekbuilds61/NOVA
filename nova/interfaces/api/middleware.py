
MAX_REQUEST_BODY_BYTES = 1024 * 1024  # 1 MiB


class RequestBodyLimitMiddleware:
    """Reject HTTP request bodies larger than the configured limit."""

    def __init__(self, app, max_body_size=MAX_REQUEST_BODY_BYTES):
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Reject oversized bodies early when Content-Length is available.
        content_length = None

        for name, value in scope.get("headers", []):
            if name.lower() == b"content-length":
                try:
                    content_length = int(value)
                except ValueError:
                    content_length = None
                break

        if content_length is not None and content_length > self.max_body_size:
            await self._send_too_large(send)
            return

        # Read and count the body. This also handles requests without
        # a Content-Length header.
        body = bytearray()

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            if message["type"] != "http.request":
                continue

            body.extend(message.get("body", b""))

            if len(body) > self.max_body_size:
                await self._send_too_large(send)
                return

            if not message.get("more_body", False):
                break

        # Replay the accepted body to FastAPI so it can parse the JSON.
        body_sent = False

        async def replay_receive():
            nonlocal body_sent

            if not body_sent:
                body_sent = True
                return {
                    "type": "http.request",
                    "body": bytes(body),
                    "more_body": False,
                }

            return await receive()

        await self.app(scope, replay_receive, send)

    async def _send_too_large(self, send):
        body = b'{"detail":"Request body exceeds the 1 MiB limit."}'

        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )

        await send(
            {
                "type": "http.response.body",
                "body": body,
            }
        )
