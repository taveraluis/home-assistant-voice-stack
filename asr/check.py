"""Verify Wyoming discovery, backend model availability, or a WAV fixture."""

import asyncio
import http.client
import json
import os
import sys
import wave

from wyoming.event import Event, async_read_event, async_write_event


async def check():
    r, w = await asyncio.open_connection("127.0.0.1", 10300)
    try:
        await async_write_event(Event(type="describe"), w)
        reply = await async_read_event(r)
        if not reply or reply.type != "info" or not reply.data.get("asr"):
            raise RuntimeError("Wyoming discovery failed")
        if len(sys.argv) == 1:
            conn = http.client.HTTPConnection(
                os.environ["MLX_HOST"], int(os.environ["MLX_PORT"]), timeout=3
            )
            conn.request("GET", "/v1/models")
            models = json.loads(conn.getresponse().read())["data"]
            conn.close()
            if not any(m["id"] == os.environ["MLX_MODEL"] for m in models):
                raise RuntimeError("Missing ASR model")
            return
        await async_write_event(
            Event(type="transcribe", data={"language": sys.argv[1]}), w
        )
        fmt = dict(rate=16000, channels=1, width=2)
        with wave.open(sys.stdin.buffer, "rb") as f:
            if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (16000, 1, 2):
                raise ValueError("Expected 16 kHz mono PCM16")
            await async_write_event(Event(type="audio-start", data=fmt), w)
            while chunk := f.readframes(1600):
                await async_write_event(
                    Event(type="audio-chunk", data=fmt, payload=chunk), w
                )
        await async_write_event(Event(type="audio-stop"), w)
        reply = await async_read_event(r)
        if not reply or reply.type != "transcript" or not reply.data.get("text"):
            raise RuntimeError("Transcription failed")
        print(reply.data["text"])
    finally:
        w.close()
        await w.wait_closed()


asyncio.run(asyncio.wait_for(check(), 35))
