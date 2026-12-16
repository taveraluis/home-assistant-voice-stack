FROM rhasspy/wyoming-piper@sha256:c20e2b4db66e4deafab706bc9200243f6848e87d42e17aa9c7c22b7f8b9d7020
WORKDIR /usr/src
RUN .venv/bin/pip install --no-cache-dir --only-binary=:all: lingua-language-detector==2.2.0
COPY bilingual.py wyoming_piper/bilingual.py
RUN .venv/bin/python3 - <<'PY'
from pathlib import Path
p = Path("wyoming_piper/handler.py")
s = p.read_text()
marker = "            # Resolve alias"
assert s.count(marker) == 1
p.write_text(s.replace(marker, """            from .bilingual import choose
            voice_name = choose(text, voice_name)
""" + marker))
PY

COPY check.py /check.py
COPY test_voices.py /usr/src/test_voices.py
