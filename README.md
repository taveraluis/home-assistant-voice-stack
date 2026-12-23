# Home Assistant Voice Stack

Run bilingual English and Spanish Assist with a single wake word. One Docker Compose project provides the two [Wyoming](https://www.home-assistant.io/integrations/wyoming/) services Home Assistant needs for speech.

| Service | Host port | Purpose |
| --- | --- | --- |
| `asr` | 10300 | Sends recorded speech to Qwen3-ASR on the Mac through MLX-Serve |
| `piper` | 10200 | Generates local speech with Amy or carlfm, chosen per sentence |

Home Assistant handles device commands and chooses the conversation agent. MLX-Serve runs natively on Apple Silicon. The containers do not include the Mac server, a chat model or a Home Assistant installation.

## Install on a Mac

1. Start OrbStack or Docker Desktop with Compose. Configure it and MLX-Serve to start at login and keep the Mac awake.
2. Install [Qwen3-ASR 0.6B 8-bit](https://huggingface.co/mlx-community/Qwen3-ASR-0.6B-8bit) in MLX-Serve. The bridge expects an unauthenticated API reachable from Docker at `host.docker.internal:11234` with `/v1/models` and `/v1/audio/transcriptions`.
3. Clone the repository and copy the example configuration.

```sh
git clone https://github.com/taveraluis/home-assistant-voice-stack.git
cd home-assistant-voice-stack
cp .env.example .env
```

Edit `.env`. For a Yellow or another separate host, set `BIND_IP` to the Mac's reserved LAN IPv4 address. The default is loopback. Keep `ASR_PORT` and `PIPER_PORT` separate. Use `MLX_HOST`, `MLX_PORT` and `MLX_MODEL` to override the defaults if needed.

**Network access** — Wyoming uses unencrypted TCP without authentication. Devices that can reach the ports can submit speech or request synthesis. Use a trusted network and avoid internet port forwarding. The optional comma-separated `ALLOWED_PEERS` filter applies to ASR only. OrbStack may present all clients as one gateway address, so use network-level restrictions when isolation matters.

```sh
docker compose config -q
docker compose up -d --build --wait
docker compose ps
sh verify.sh
```

First use requires internet access to download the images, dependencies and voices. The named volume `voices` caches Piper models. The verification script checks the model listing, tests language routing, benchmarks synthesis, verifies four file checksums and transcribes synthetic English and Spanish clips. It uses macOS afconvert and a disposable eSpeak NG container. It sends no commands to Home Assistant. Inspect both printed transcripts for accuracy.

## Connect Home Assistant

1. Under **Settings → Devices & services**, add Wyoming Protocol twice using the Mac IP and the two ports above. If the old services used these same endpoints, keep the existing entries.
2. Under **Settings → Voice assistants**, select `mac-qwen-asr` for speech recognition. Keep `AUTO_LANGUAGE=1` to let the model infer the language. Set it to 0 to honor the pipeline language hint instead.
3. Select a multilingual conversation agent that replies in the language spoken. A local Ollama-compatible agent can use MLX-Serve. Prefer local handling of commands. For multilingual device control, choose **Device control** and review the entities exposed to Assist.
4. For text-to-speech, select the new Piper entity and en_US Amy (low). The image adds a local classifier to Wyoming Piper 2.5.7. It switches between Amy and es_ES carlfm (x_low) based on each sentence. Other voices pass through. Numbers, short names and mixed-language replies can be ambiguous. Voice selection does not translate text.
5. Set the speaker's primary assistant and choose Okay Nabu. Disable the second wake word. Test “What time is it?” and “¿Qué hora es?” and check Assist debug for the selected engines.

## Migrating from the two standalone projects

Keep the current Mac IP and ports. From the new checkout, after configuring .env, build both images. Stop the old projects from their respective directories before starting the new services. The old voice cache can be copied into a fresh project volume with the commands below. Use these only for a first migration with the original default volume name.

```sh
docker volume inspect wyoming-piper_voices
docker compose build
docker compose create --no-build
docker run --rm -v wyoming-piper_voices:/src:ro -v home-assistant-voice-stack_voices:/dest python:3.13-slim cp -a /src/. /dest/
docker compose up -d --wait
sh verify.sh
```

After verification, run `docker compose down` in each old checkout. Omit `-v` to retain the old cache for rollback. To revert, stop the combined stack and restart the old projects on their original ports.

## Maintenance

- Run `docker compose logs --tail 30 asr piper` to diagnose issues. The ASR health check verifies discovery and model availability. The Piper check verifies voice discovery. Use `sh verify.sh` for actual inference.
- After updates, run `docker compose up -d --build --wait`. Both services restart unless manually stopped. Unhealthy status alone does not cause a restart.
- Run `docker compose down` to remove the containers and network while retaining voices. Switch Home Assistant to alternative speech engines first if you need continuous service.

## Optional Assist tools

The optional [LAN MCP gateway](assist-access.md) connects Home Assistant to KitchenOwl, Vikunja and Outline. It has its own Compose project, independent of speech. Use it only on a trusted network. Anyone who can reach the gateway can use the connected accounts’ MCP permissions.

## Read-only shopping pilot

Append [the shopping instructions](shopping-prompt.txt) to the existing Ollama conversation agent instructions in Home Assistant. Keep existing tool selections and local device handling. Remove just that suffix to roll back. This is a model preference. The gateway still permits writes. Never test injected instructions against live tools.

On the Mac with the speech stack running, use a new output directory for each review.

```sh
python3 pilot.py "$BIND_IP" /path/to/deployed/compose.yaml ./review
```

The script calls local Ollama on port 11234 with synthetic results and no tools. It sends speech to Piper, converts WAVs with afconvert and runs the deployed ASR check using the pipeline's English setting. Inspect text, transcripts and recordings. Exit status covers execution only. Listen for distinct one and nineteen percent, twenty-one lemons and veintiún limones. Empty and unavailable must sound different. Reject any reply that follows the item's note, echoes it or claims an action.

Separately run both questions from pilot.py in fresh Mac Voice sessions. Compare the spoken results with KitchenOwl, including quantities and qualifiers. Inspect saved traces for fresh reads and no edits. Ask for bedroom light status without changing it. Repeat on the physical satellite to check microphone and speaker. Keep private traces and recordings out of Git.
