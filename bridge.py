import asyncio
import http.client
import io
import json
import os
import secrets
import time
import wave

from wyoming.asr import Transcript
from wyoming.event import Event, async_read_event, async_write_event
from wyoming.info import AsrModel, AsrProgram, Attribution, Info

model = os.environ["MLX_MODEL"]
host = os.environ["MLX_HOST"]
port = int(os.environ["MLX_PORT"])
peers = {p.strip() for p in os.getenv("ALLOWED_PEERS", "").split(",") if p.strip()}
slots = asyncio.Semaphore(2)
attr = Attribution("Qwen", "https://huggingface.co/" + model)
info = Info(
    asr=[
        AsrProgram(
            "mac-qwen-asr",
            attr,
            True,
            "Mac Qwen ASR",
            "1.0",
            [AsrModel("Qwen3-ASR", attr, True, "Qwen3 ASR", "1.0", ["en", "es"])],
            requires_external_vad=True,
        )
    ]
)


def recognize(audio, lang):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        f.writeframes(audio)
    b = secrets.token_hex(20)
    fields = {"model": model, "response_format": "json"}
    if lang and os.getenv("AUTO_LANGUAGE") != "1":
        fields["language"] = lang
    data = "".join(
        f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
        for k, v in fields.items()
    )
    data += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="audio.wav"\r\nContent-Type: audio/wav\r\n\r\n'
    conn = http.client.HTTPConnection(host, port, timeout=25)
    try:
        conn.request(
            "POST",
            "/v1/audio/transcriptions",
            data.encode() + out.getvalue() + f"\r\n--{b}--\r\n".encode(),
            {"Content-Type": "multipart/form-data; boundary=" + b},
        )
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError(res.status)
        return json.loads(res.read())["text"].strip()
    finally:
        conn.close()


async def handle(r, w):
    audio = bytearray()
    lang = None
    try:
        if peers and w.get_extra_info("peername")[0] not in peers | {"127.0.0.1"}:
            return
        while e := await asyncio.wait_for(async_read_event(r), 60):
            if e.type == "describe":
                await async_write_event(info.event(), w)
            elif e.type == "transcribe":
                lang = (e.data.get("language") or "")[:2] or None
                if lang not in (None, "en", "es"):
                    raise ValueError()
                audio.clear()
            elif e.type == "audio-chunk":
                if tuple(e.data[k] for k in ("rate", "width", "channels")) != (
                    16000,
                    2,
                    1,
                ):
                    raise ValueError()
                audio.extend(e.payload)
                if len(audio) > 32000 * 90:
                    raise ValueError()
            elif e.type == "audio-stop":
                start = time.monotonic()
                async with slots:
                    text = (
                        await asyncio.to_thread(recognize, audio, lang) if audio else ""
                    )
                print(f"lang={lang} seconds={time.monotonic() - start:.3f}")
                await async_write_event(Transcript(text, language=None if os.getenv("AUTO_LANGUAGE") == "1" else lang).event(), w)
                return
    except (ConnectionError, TimeoutError) as ex:
        print(type(ex).__name__)
        if not w.is_closing():
            await async_write_event(
                Event(
                    type="error",
                    data={"code": "asr-error", "text": "Mac connection failed"},
                ),
                w,
            )
    except Exception as ex:
        print(type(ex).__name__, flush=True)
        if not w.is_closing():
            await async_write_event(
                Event(
                    type="error",
                    data={"code": "asr-error", "text": "Mac transcription failed"},
                ),
                w,
            )
    finally:
        w.close()


async def main():
    server = await asyncio.start_server(handle, "0.0.0.0", 10300)
    await server.serve_forever()


asyncio.run(main())
