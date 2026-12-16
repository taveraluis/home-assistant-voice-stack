# Wyoming Piper with Docker Compose

Run local English and Spanish text-to-speech for Home Assistant using [Wyoming Piper](https://github.com/OHF-Voice/wyoming-piper) 2.5.7. Tested on Apple Silicon with OrbStack. Piper runs independently of the [Wyoming MLX speech recognition bridge](https://github.com/taveraluis/wyoming-mlx).

## Deploy

Install Docker with Compose and start the Docker engine at login. Keep the host awake while serving requests.

```sh
git clone https://github.com/taveraluis/wyoming-piper-compose.git
cd wyoming-piper-compose
cp .env.example .env
```

The default binding is loopback. For a separate Home Assistant host, set BIND_IP in .env to the Docker host's reserved LAN IPv4 address. The default TCP port is 10200. Wyoming uses unencrypted, unauthenticated TCP. Anyone who can reach this port can request synthesis. Use a trusted network and avoid internet port forwarding.

```sh
docker compose config -q
docker compose up -d --build --wait
docker compose ps
docker compose exec -T piper /usr/src/.venv/bin/python3 /check.py --test
docker compose exec -T piper .venv/bin/python3 - < test_voices.py
docker compose exec -T piper sha256sum -c - < voices.sha256
```

The first start and first use of each voice require internet access for downloads. The named volume caches voice files. The image is pinned by digest. The checksums identify the tested model and configuration files. Investigate any mismatch before relying on a new deployment.

The health check verifies Wyoming discovery and both advertised voices. The test warms each voice, then reports the median time to first nonzero audio and completion over ten samples per language. It runs inside the container and excludes network and speaker playback delays.

## Home Assistant

1. Open Settings → Devices & services → Add integration → Wyoming Protocol. Enter the Docker host's LAN address and published port.
2. Rename the new text-to-speech entity to Mac Piper to distinguish it from any existing Piper service.
3. In Settings → Voice assistants choose Mac Piper and en_US Amy (low) for one bilingual assistant. Use a multilingual conversation agent and a recognizer that detects language from the audio. Assign the same assistant to the primary wake word and disable the secondary wake word.
4. Preview a full sentence in each language. The Docker image adds a local English/Spanish classifier to Piper 2.5.7. It switches between Amy and es_ES carlfm (x_low) based on each reply sentence. Other voice selections pass through. Short answers, numbers, mixed-language sentences and names can be ambiguous. The classifier does not translate responses.
5. To verify routing, check `docker compose logs --tail 10 piper` for the selected voice IDs. The test script checks additional short response cases.

## Maintenance

Run `docker compose up -d --build --wait` after editing .env. The restart policy is unless-stopped. Check `docker compose logs --tail 30 piper` to diagnose failures. For rollback, reselect the previous speech service in each assistant before running `docker compose down`. The named volume survives this command.
