# Trusted LAN MCP gateway for Assist

## Decision • 2026-12-22

Use the [native MCP Client](https://www.home-assistant.io/integrations/mcp/) with one Streamable HTTP endpoint per service. Caddy forwards requests to a fixed upstream over verified HTTPS and replaces the Authorization header. This avoids custom integrations, per-action scripts and changes to the speech pipeline. Each service retains its own tool names, sessions and permissions.

**Trust boundary.** There is no client authentication or tool allowlist on the LAN. A client that can reach the port can read and change data, including deletion where the service allows it. HTTP traffic on this hop is unencrypted. Host and browser Origin checks help prevent accidental browser calls but do not identify clients. Bind only to a trusted LAN address. Do not publish this port via a tunnel, public link or port forwarding. Keep the backend services authenticated.

## Install

From the gateway directory, copy .env.example to .env. Set LAN_IP to the reserved LAN address, LAN_NAME to the local DNS record and UPSTREAM to the backend HTTPS host without scheme or port. The default loopback binding is for local tests.

If the client resolves the host over IPv6, add LAN_IPV6 with a stable private IPv6 address and COMPOSE_FILE=compose.yaml:compose.ipv6.yaml to the local .env on macOS or Linux. Check both address families after restarts or network changes. Avoid a wildcard or globally routable bind. Verify the gateway container can reach the upstream Tailscale Serve URLs. Each service must already expose its MCP endpoint.

Open the Home Assistant web interface in a browser. Use the three MCP URLs below when adding integrations. Replace the example hostnames and ports if your setup differs.

| Service | Local URL | Upstream HTTPS port and path | Gateway token file |
| --- | --- | --- | --- |
| Home Assistant web interface | [http://homeassistant.local:8123/](http://homeassistant.local:8123/) | Direct connection | None |
| KitchenOwl MCP | `http://mini.local:8092/kitchenowl/mcp` | `8080/mcp` | `secrets/kitchenowl` |
| Vikunja MCP | `http://mini.local:8092/vikunja/mcp` | `3456/api/v2/mcp` | `secrets/vikunja` |
| Outline MCP | `http://mini.local:8092/outline/mcp` | `8443/mcp` | `secrets/outline` |

Provision a new revocable credential per upstream for this gateway. Never reuse an existing client credential. Use a KitchenOwl long-lived token, a Vikunja MCP token and an Outline API key. Store only the raw value of each token in its own file. Keep secrets/ owner-only (0700) and files at 0600. Never put credentials in the URL or commits. Missing files leave the respective route at HTTP 503.

```sh
mkdir -p -m 700 secrets
docker compose config --quiet
docker compose up -d --wait
python3 check.py kitchenowl vikunja outline
```

Pass only connected service names to check.py. It verifies service discovery and expects disconnected routes to return 503. If the host uses different DNS, supply --ip with the LAN address for a server-side test and verify DNS separately from Home Assistant. The health check only tests the gateway process.

In Home Assistant, add a Model Context Protocol Client entry for each active MCP URL. Select each tool set in the conversation agent while retaining Device control. Verify an actual tool result in the saved Assist trace. Check fresh quantities in both languages, distinguish KitchenOwl from the native list and check model context usage as tools are added.

## Rotation and rollback

Rotate one credential by installing a newly issued file, recreating the gateway with `docker compose up -d --force-recreate --wait`, checking discovery and revoking the old credential. For an immediate disconnect, revoke at the upstream service first. Remove its file and recreate the gateway. Deselect the tool set and remove the matching MCP entry in Home Assistant. For full rollback run `docker compose down` in gateway only, revoke all gateway credentials and confirm that device control and speech still work.

## Historical direct MCP checks on 2026-12-21

All three deployments rejected anonymous MCP initialization with HTTP 401. Check the content type and the authorization challenge before treating a discovery URL as usable.

| Service | Authentication evidence | Next check |
| --- | --- | --- |
| [Outline](https://docs.getoutline.com/s/guide/doc/mcp-6j9jtENNKL) 1.13.0 | The challenge points to valid resource metadata. The issuer advertises authorization, token and registration endpoints, S256 PKCE and read/write scopes. | First candidate. The private URL worked on the server host but failed twice from Home Assistant before OAuth. Verify the private route, DNS and TLS from Core. Then register an OAuth client for the exact redirect URI, authorize it and test tool discovery. |
| [Vikunja](https://vikunja.io/help/mcp/) 2.7.0 | Requires a bearer API token. Discovery paths served HTML with HTTP 200. | Recheck when either side adds compatible authentication. |
| KitchenOwl | JWT authentication is required. Discovery returned 404. | Same manual bearer-token limitation. |

The [development branch](https://github.com/home-assistant/core/blob/dev/homeassistant/components/mcp/config_flow.py) also showed only a URL in the manual form when checked. An upgrade alone is unproven. No client was registered or authorized. Keep the existing voice configuration until an authenticated test succeeds.
