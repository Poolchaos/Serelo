# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Server-Sent Events (SSE) API Endpoint

Provides real-time event streaming to authenticated clients.
Eliminates the need for polling by pushing updates as they occur.
"""
import asyncio
import logging
import time
from typing import AsyncGenerator, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sse_starlette.sse import EventSourceResponse
from bson import ObjectId

from app.core.security import decode_token
from app.core.redis_events import event_bus
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Events"])


async def get_current_user_from_token(token: str = Query(...)) -> dict:
    """
    Authenticate user from query parameter token (for SSE).

    EventSource API doesn't support custom headers, so we pass
    the JWT access token as a query parameter instead.

    Args:
        token: JWT access token from query parameter

    Returns:
        User document from database

    Raises:
        HTTPException: If token is invalid or user not found (403)
    """
    payload = decode_token(token)

    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or expired token",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid token payload",
        )

    # Fetch user from database
    db = get_database()
    user_doc = await db.users.find_one({"_id": ObjectId(user_id)})

    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not found",
        )

    return user_doc


@router.get("")
async def stream_events(
    request: Request,
    current_user: dict = Depends(get_current_user_from_token)
) -> EventSourceResponse:
    """
    Stream real-time events to authenticated user via Server-Sent Events (SSE).

    This endpoint establishes a long-lived HTTP connection and pushes events
    to the client as they occur. The client uses the EventSource API to
    receive updates without polling.

    **Use Cases:**
    - Real-time job status updates (post generation progress)
    - Instant notifications (job completion, failures)
    - Live progress tracking (outline → sections → completion)

    **Event Types:**
    - `connected`: Initial connection confirmation
    - `message`: Job status update
    - `heartbeat`: Keep-alive ping (every 30 seconds)

    **Event Data Format:**
    ```json
    {
        "type": "job_update",
        "jobId": "68e93ca1...",
        "status": "processing",
        "progress": 0.5,
        "message": "(3/8) Drafting section: Introduction"
    }
    ```

    **Connection Management:**
    - Auto-reconnects on disconnect (handled by EventSource API)
    - Heartbeat every 30s to prevent proxy timeouts
    - Graceful cleanup on client disconnect

    **Authentication:**
    - Requires valid JWT access token
    - Pass token as query param: `/events?token=<jwt>`
    - Or use Authorization header (if supported by client)

    Returns:
        EventSourceResponse: SSE stream with real-time events
    """
    user_id = str(current_user["_id"])
    channel = f"events:{user_id}"

    logger.info(f"[SSE] User {user_id} connected to event stream")

    async def event_generator() -> AsyncGenerator:
        """Generate SSE events from Redis Pub/Sub subscription."""
        last_heartbeat = time.time()
        heartbeat_interval = 30  # seconds

        try:
            # Send initial connection confirmation
            yield {
                "event": "connected",
                "data": '{"status":"connected","message":"SSE connection established"}'
            }

            # Subscribe to user's event channel
            async for event in event_bus.subscribe(channel):
                # Check if client disconnected
                if await request.is_disconnected():
                    logger.info(f"[SSE] User {user_id} disconnected")
                    break

                # Send event to client
                import json
                yield {
                    "event": "message",
                    "data": json.dumps(event),
                    "retry": 5000  # Client should retry after 5 seconds on error
                }

                last_heartbeat = time.time()

                # Send heartbeat if needed (prevents proxy timeouts)
                if time.time() - last_heartbeat > heartbeat_interval:
                    yield {
                        "event": "heartbeat",
                        "data": f'{{"timestamp":{time.time()}}}'
                    }
                    last_heartbeat = time.time()

        except asyncio.CancelledError:
            logger.info(f"[SSE] Connection cancelled for user {user_id}")
        except Exception as e:
            logger.error(f"[SSE] Error in event stream for user {user_id}: {e}")
            yield {
                "event": "error",
                "data": f'{{"error":"Internal server error","message":"{str(e)}"}}'
            }
        finally:
            logger.info(f"[SSE] Closing event stream for user {user_id}")

    return EventSourceResponse(
        event_generator(),
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )
