"""Wyoming discovery check and optional bilingual speech benchmark."""
import json
import socket
import statistics
import sys
import time


def request(event, data, timeout=6):
    with socket.create_connection(("127.0.0.1", 10200), timeout) as sock:
        sock.sendall((json.dumps(dict(type=event, data=data)) + "\n").encode())
        with sock.makefile("rb") as stream:
            for line in stream:
                header = json.loads(line)
                fields = header.get("data") or {}
                if header.get("data_length"):
                    fields.update(json.loads(stream.read(header["data_length"])))
                payload = stream.read(header.get("payload_length") or 0)
                kind = header["type"]
                if kind == "error":
                    raise RuntimeError(fields)
                yield kind, fields, payload
                if kind in ("info", "audio-stop"):
                    return


def synthesize(name, text):
    start = time.perf_counter()
    first = None
    duration = 0
    for kind, fields, audio in request("synthesize", {"text": text, "voice": {"name": name}}, 120):
        if kind == "audio-start":
            rate = fields["rate"] * fields["channels"] * fields["width"]
        if kind == "audio-chunk" and audio:
            if first is None and any(audio):
                first = time.perf_counter() - start
            duration += len(audio) / rate
        if kind == "audio-stop" and first and duration > 0.3:
            return first * 1000, (time.perf_counter() - start) * 1000, duration
    raise RuntimeError(f"No complete non-silent audio for {name}")


samples = {
    "en_US-amy-low": "The bedroom lights are off.",
    "es_ES-carlfm-x_low": "Las luces del dormitorio están apagadas.",
}
kind, info, _ = next(request("describe", {}))
voices = {v["name"] for service in info["tts"] for v in service["voices"]}
if not samples.keys() <= voices:
    raise RuntimeError(f"Missing voices: {samples.keys() - voices}")
if "--test" in sys.argv:
    for name, text in samples.items():
        synthesize(name, text)
        results = [synthesize(name, text) for _ in range(10)]
        first, total, duration = map(statistics.median, zip(*results))
        print(f"{name}: first audio {first:.0f} ms, complete {total:.0f} ms, audio {duration:.2f} s")
