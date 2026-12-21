# Direct MCP access for Assist

## Preferred design

Connect Home Assistant's native MCP Client directly to each service over private HTTPS. Keep local speech, Qwen inference and device control unchanged. Avoid per-action scripts and custom integrations. Use the tools available to the service account without a separate voice allowlist. A shared speaker can trigger changes or reveal data to people nearby.

## KitchenOwl compatibility

The [Core 2026.12.2 setup flow](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/mcp/config_flow.py) takes a URL for manual connections. It supports [OAuth](https://www.home-assistant.io/integrations/mcp/). Its static token path is for Supervisor app discovery. The tested KitchenOwl MCP endpoint requires a bearer token. Manual pairing is blocked until the client accepts a bearer credential or the server provides compatible OAuth. Check other servers independently.

This supersedes the 2026-12-19 proposal for an OAuth gateway enforcing a single read-only operation. That design added a service to maintain. No gateway is selected or deployed.

## Verification and rollback

Before connecting, verify reachability and TLS from Home Assistant, then authenticate through supported settings with a dedicated revocable credential. Never put tokens in URLs, Git or logs. Verify discovery and check what tools are available before enabling them. Use a separate test assistant and a non-destructive lookup. Check changed quantities in both languages and distinguish KitchenOwl from the native shopping list. Report failures without repeating stale results.

To disconnect, deselect the tool set, remove the test integration, revoke the credential and verify denial. Confirm speech and existing device control still work.

## Direct MCP checks on 2026-12-21

All three deployments rejected anonymous MCP initialization with HTTP 401. Check the content type and the authorization challenge before treating a discovery URL as usable.

| Service | Authentication evidence | Next check |
| --- | --- | --- |
| [Outline](https://docs.getoutline.com/s/guide/doc/mcp-6j9jtENNKL) 1.13.0 | The challenge points to valid resource metadata. The issuer advertises authorization, token and registration endpoints, S256 PKCE and read/write scopes. | First candidate. The private URL worked on the server host but failed twice from Home Assistant before OAuth. Verify the private route, DNS and TLS from Core. Then register an OAuth client for the exact redirect URI, authorize it and test tool discovery. |
| [Vikunja](https://vikunja.io/help/mcp/) 2.7.0 | Requires a bearer API token. Discovery paths served HTML with HTTP 200. | Recheck when either side adds compatible authentication. |
| KitchenOwl | JWT authentication is required. Discovery returned 404. | Same manual bearer-token limitation. |

The [development branch](https://github.com/home-assistant/core/blob/dev/homeassistant/components/mcp/config_flow.py) also showed only a URL in the manual form when checked. An upgrade alone is unproven. No client was registered or authorized. Keep the existing voice configuration until an authenticated test succeeds.
