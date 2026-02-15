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
        """Generate SSE events from Redis Pub/Sub subscription.

        Heartbeat Fix (S1-02):
        - Heartbeats fire every 30s to prevent proxy/LB timeouts (nginx, CloudFlare)
        - Uses asyncio.wait() with timeout to check heartbeats during idle periods
        - IMPORTANT: Do NOT use asyncio.wait_for() as it cancels the underlying task,
          which corrupts async generators and causes StopAsyncIteration
        - Previous bugs:
          1. heartbeat check was after timer reset (always ~0 delta)
          2. wait_for() cancelled the __anext__() task, corrupting the generator
        """
        import json

        last_heartbeat = time.time()
        heartbeat_interval = 30  # seconds
        pending_event_task = None

        try:
            # Send initial connection confirmation
            yield {
                "event": "connected",
                "data": '{"status":"connected","message":"SSE connection established"}'
            }

            # Subscribe to user's event channel
            subscription = event_bus.subscribe(channel)
            event_iterator = subscription.__aiter__()

            while True:
                # Check if client disconnected
                if await request.is_disconnected():
                    logger.info(f"[SSE] User {user_id} disconnected")
                    break

                # Start event task if not already pending
                # CRITICAL: Reuse pending task - don't create new one if old is still waiting
                if pending_event_task is None:
                    pending_event_task = asyncio.create_task(event_iterator.__anext__())

                # Calculate time until next heartbeat is due
                time_to_next_heartbeat = max(0.1, (last_heartbeat + heartbeat_interval) - time.time())

                # Wait for event OR heartbeat timeout (whichever comes first)
                # Using asyncio.wait() instead of wait_for() to avoid task cancellation
                done, _ = await asyncio.wait(
                    [pending_event_task],
                    timeout=time_to_next_heartbeat,
                    return_when=asyncio.FIRST_COMPLETED
                )

                if pending_event_task in done:
                    # Event received
                    try:
                        event = pending_event_task.result()
                        pending_event_task = None  # Task completed, clear it for next iteration

                        # Send event to client
                        yield {
                            "event": "message",
                            "data": json.dumps(event),
                            "retry": 5000  # Client should retry after 5 seconds on error
                        }

                        # Update heartbeat timer after sending real message
                        last_heartbeat = time.time()

                    except StopAsyncIteration:
                        # Subscription ended (shouldn't happen normally)
                        logger.warning(f"[SSE] Subscription ended for user {user_id}")
                        break
                else:
                    # Timeout - heartbeat interval elapsed, send heartbeat
                    # NOTE: pending_event_task is still running - don't cancel it!
                    now = time.time()
                    yield {
                        "event": "heartbeat",
                        "data": f'{{"timestamp":{now}}}'
                    }
                    last_heartbeat = now
                    logger.debug(f"[SSE] Heartbeat sent for user {user_id}")

        except asyncio.CancelledError:
            logger.info(f"[SSE] Connection cancelled for user {user_id}")
        except Exception as e:
            logger.error(f"[SSE] Error in event stream for user {user_id}: {e}")
            yield {
                "event": "error",
                "data": f'{{"error":"Internal server error","message":"{str(e)}"}}'
            }
        finally:
            # Cancel any pending task on cleanup
            if pending_event_task is not None and not pending_event_task.done():
                pending_event_task.cancel()
                try:
                    await pending_event_task
                except (asyncio.CancelledError, StopAsyncIteration):
                    pass
            logger.info(f"[SSE] Closing event stream for user {user_id}")

    return EventSourceResponse(
        event_generator(),
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )
