"""Non-mutating MCP discovery checks. No credentials or response bodies are printed."""
import argparse
import http.client
import json
import ssl


def check(host, ip, port, tls, services):
    def send(path, payload=None, headers=None, method=None):
        if tls:
            conn = http.client.HTTPSConnection(host, port, timeout=15, context=ssl.create_default_context())
        else:
            conn = http.client.HTTPConnection(ip or host, port, timeout=15)
        base = {"Connection": "close", "Host": f"{host}:{port}", "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"}
        conn.request(method or ("POST" if payload else "GET"), path,
                     json.dumps(payload) if payload else None, base | (headers or {}))
        response = conn.getresponse()
        return response

    def expect(response, status):
        if response.status != status:
            raise RuntimeError(f"expected HTTP {status}, received {response.status}")
        return response

    def rpc(path, method, number, params, headers):
        response = expect(send(path, dict(jsonrpc="2.0", id=number, method=method, params=params), headers), 200)
        if response.getheader("Mcp-Session-Id"):
            headers["Mcp-Session-Id"] = response.getheader("Mcp-Session-Id")
        if response.getheader("Content-Type", "").startswith("text/event-stream"):
            msg = next(json.loads(line[5:]) for line in response if line.startswith(b"data:"))
        else:
            msg = json.load(response)
        response.close()
        if msg.get("id") != number or "result" not in msg:
            raise RuntimeError(f"Invalid {method} response")
        return msg["result"]

    expect(send("/health"), 200)
    expect(send("/other"), 404)
    expect(send("/health", headers={"Host": "invalid.invalid"}), 421)
    expect(send("/health", headers={"Origin": "https://example.invalid"}), 403)
    expect(send("/health?x=1"), 400)
    expect(send("/health", method="PUT"), 405)
    expect(send("/health", {"a": 1}, {"Content-Type": "text/plain"}), 415)
    print("health and request checks passed")
    for service in ("kitchenowl", "vikunja", "outline"):
        path = f"/{service}/mcp"
        if service not in services:
            expect(send(path), 503)
            print(service, "disconnected")
            continue
        headers = {}
        res = rpc(path, "initialize", 1, dict(protocolVersion="2025-06-18", capabilities={},
                  clientInfo=dict(name="assist-check", version="1")), headers)
        headers["MCP-Protocol-Version"] = res["protocolVersion"]
        if "tools" not in res["capabilities"]:
            raise RuntimeError("Missing tool capability")
        r = send(path, dict(jsonrpc="2.0", method="notifications/initialized"), headers)
        if r.status not in (200, 202, 204):
            raise RuntimeError(f"initialize notification failed: {r.status}")
        r.close()
        tools = rpc(path, "tools/list", 2, {}, headers)["tools"]
        if not tools:
            raise RuntimeError("No tools")
        print(service, res["serverInfo"]["name"], len(tools), "tools on first page")
        if "Mcp-Session-Id" in headers:
            send(path, headers=headers, method="DELETE").close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="mini.local")
    parser.add_argument("--ip", help="Optional DNS override for the local HTTP check")
    parser.add_argument("--port", type=int, default=8092)
    parser.add_argument("--tls", action="store_true")
    parser.add_argument("services", nargs="*", help="Expected active services")
    args = parser.parse_args()
    check(args.host, args.ip, args.port, args.tls, args.services)
