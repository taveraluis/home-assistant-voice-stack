# Private shopping list access for Assist

## Decision of 2026-12-19

Use a separate test assistant with an OAuth-protected Streamable HTTP MCP gateway. Keep speech and native device handling unchanged. The gateway adds a service to maintain, but it can enforce permissions independently of the model.

[Home Assistant's MCP Client](https://www.home-assistant.io/integrations/mcp/) supports OAuth. The [Core 2026.12.2 setup flow](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/mcp/config_flow.py) accepts a URL for manual setup. Static tokens in the discovery path apply to Supervisor apps. A KitchenOwl account token can authorize several tools, including mutations. Never give it to Assist or put it in a URL.

## Access contract

- Default to no access. Configure one approved household and list on the server. Advertise only `list_groceries` with no arguments. Reject extra arguments, alternate tools and arbitrary destinations before contacting KitchenOwl.
- Authenticate every MCP request. Validate issuer, audience, expiry and read scope. Keep a separate, least-privileged KitchenOwl credential in the gateway. Never reuse personal agent credentials.
- Fetch fresh data each time. Return only grocery names, quantities and units. Treat text as untrusted data. Omit notes, links and metadata. Keep payloads and tokens out of logs. Anyone nearby can hear a reply. Leave task and document access disabled by default.
- Isolate the test agent from native shopping list tools. On failure report unavailability in the requested language. Never substitute another list or a previous answer.

## Deployment gates and rollback

Run the gateway separately with Docker Compose on loopback behind Tailscale Serve HTTPS. Check configuration, health and existing routes. From Home Assistant itself verify DNS, TLS and an authentication challenge before supplying credentials. Require OAuth discovery and a successful authorized read. Never fall back to plaintext or a public endpoint.

Verify missing, expired and revoked credentials fail. Check that other lists and mutations are rejected. Compare changed quantities against fresh tool traces in both languages. Confirm existing device control still works.

To roll back, disconnect the test agent, revoke OAuth grants and the dedicated backend token, remove the test integration and its unused credentials, and stop only the gateway and its own Serve route. Verify access fails and speech still works.
