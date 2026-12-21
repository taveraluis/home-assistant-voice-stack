# Direct MCP access for Assist

## Preferred design

Connect Home Assistant's native MCP Client directly to each service over private HTTPS. Keep local speech, Qwen inference and device control unchanged. Avoid per-action scripts and custom integrations. Use the tools available to the service account without a separate voice allowlist. A shared speaker can trigger changes or reveal data to people nearby.

## KitchenOwl compatibility

The [Core 2026.12.2 setup flow](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/mcp/config_flow.py) takes a URL for manual connections. It supports [OAuth](https://www.home-assistant.io/integrations/mcp/). Its static token path is for Supervisor app discovery. The tested KitchenOwl MCP endpoint requires a bearer token. Manual pairing is blocked until the client accepts a bearer credential or the server provides compatible OAuth. Check other servers independently.

This supersedes the 2026-12-19 proposal for an OAuth gateway enforcing a single read-only operation. That design added a service to maintain. No gateway is selected or deployed.

## Verification and rollback

Before connecting, verify reachability and TLS from Home Assistant, then authenticate through supported settings with a dedicated revocable credential. Never put tokens in URLs, Git or logs. Verify discovery and check what tools are available before enabling them. Use a separate test assistant and a non-destructive lookup. Check changed quantities in both languages and distinguish KitchenOwl from the native shopping list. Report failures without repeating stale results.

To disconnect, deselect the tool set, remove the test integration, revoke the credential and verify denial. Confirm speech and existing device control still work.
