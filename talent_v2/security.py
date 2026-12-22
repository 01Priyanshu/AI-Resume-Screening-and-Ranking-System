"""Resource controls for the local TalentLens API."""

import asyncio
import uuid

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse


class ResourceControlMiddleware:
    """Bound concurrent requests and request body sizes."""

    def __init__(
        self,
        app,
        max_concurrency=32,
        max_body_bytes=16_384,
        queue_timeout=10.0,
        body_timeout=5.0,
    ):
        if max_concurrency < 1:
            raise ValueError(
                "Concurrency limit must be positive."
            )

        self.app = app
        self.semaphore = asyncio.Semaphore(
            max_concurrency
        )

        self.max_body_bytes = max_body_bytes
        self.queue_timeout = queue_timeout
        self.body_timeout = body_timeout

    async def __call__(
        self,
        scope,
        receive,
        send,
    ):
        if scope["type"] != "http":
            await self.app(
                scope,
                receive,
                send,
            )
            return

        request_id = uuid.uuid4().hex

        async def secured_send(message):
            if (
                message["type"]
                == "http.response.start"
            ):
                headers = MutableHeaders(
                    scope=message
                )

                headers["X-Request-ID"] = request_id
                headers["X-Content-Type-Options"] = (
                    "nosniff"
                )
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = (
                    "no-referrer"
                )

            await send(message)

        async def reject(status, detail):
            response = JSONResponse(
                {"detail": detail},
                status_code=status,
            )

            await response(
                scope,
                receive,
                secured_send,
            )

        try:
            await asyncio.wait_for(
                self.semaphore.acquire(),
                timeout=self.queue_timeout,
            )

        except TimeoutError:
            await reject(
                503,
                "Server concurrency limit reached.",
            )
            return

        try:
            headers = dict(
                scope.get("headers", [])
            )

            content_length = headers.get(
                b"content-length"
            )

            if content_length is not None:
                try:
                    length = int(content_length)
                except ValueError:
                    await reject(
                        400,
                        "Invalid content length.",
                    )
                    return

                if length < 0:
                    await reject(
                        400,
                        "Invalid content length.",
                    )
                    return

                if length > self.max_body_bytes:
                    await reject(
                        413,
                        "Request body too large.",
                    )
                    return

            if scope.get("method") in {
                "POST",
                "PUT",
                "PATCH",
            }:
                body = bytearray()

                try:
                    async with asyncio.timeout(
                        self.body_timeout
                    ):
                        while True:
                            message = await receive()

                            if (
                                message["type"]
                                == "http.disconnect"
                            ):
                                return

                            body.extend(
                                message.get("body", b"")
                            )

                            if (
                                len(body)
                                > self.max_body_bytes
                            ):
                                await reject(
                                    413,
                                    "Request body too large.",
                                )
                                return

                            if not message.get(
                                "more_body",
                                False,
                            ):
                                break

                except TimeoutError:
                    await reject(
                        408,
                        "Request body timeout.",
                    )
                    return

                delivered = False

                async def replay_receive():
                    nonlocal delivered

                    if not delivered:
                        delivered = True

                        return {
                            "type": "http.request",
                            "body": bytes(body),
                            "more_body": False,
                        }

                    return await receive()

                await self.app(
                    scope,
                    replay_receive,
                    secured_send,
                )

            else:
                await self.app(
                    scope,
                    receive,
                    secured_send,
                )

        finally:
            self.semaphore.release()