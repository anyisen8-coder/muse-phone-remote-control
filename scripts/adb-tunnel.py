"""Local TCP forwarder: 127.0.0.1:15555 -> phone tailnet IP:5555 via the runtime
HTTP CONNECT proxy (port 3130 selects the Tailscale tunnel).

Usage: python3 adb-tunnel.py [target_ip] [target_port] [listen_port]
Defaults: <PHONE_TAILSCALE_IP> 5555 15555
Proxy credentials are read from the HTTPS_PROXY environment variable only;
nothing secret is written to disk or printed.
"""
import base64
import os
import socket
import sys
import threading
from urllib.parse import urlparse

target_host = sys.argv[1] if len(sys.argv) > 1 else "<PHONE_TAILSCALE_IP>"
target_port = int(sys.argv[2]) if len(sys.argv) > 2 else 5555
listen_port = int(sys.argv[3]) if len(sys.argv) > 3 else 15555

proxy = urlparse(os.environ["HTTPS_PROXY"])
proxy_host, proxy_port = proxy.hostname, 3130
proxy_auth = base64.b64encode(
    f"{proxy.username}:{proxy.password}".encode()
).decode()


def pump(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def handle(client):
    upstream = None
    try:
        upstream = socket.create_connection((proxy_host, proxy_port))
        req = (
            f"CONNECT {target_host}:{target_port} HTTP/1.1\r\n"
            f"Host: {target_host}:{target_port}\r\n"
            f"Proxy-Authorization: Basic {proxy_auth}\r\n\r\n"
        )
        upstream.sendall(req.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = upstream.recv(4096)
            if not chunk:
                raise ConnectionError("proxy closed the connection")
            resp += chunk
        status = resp.split(b"\r\n", 1)[0]
        if b" 200 " not in status:
            print(f"CONNECT failed: {status!r}", flush=True)
            return
        print(f"tunnel up: 127.0.0.1:{listen_port} -> {target_host}:{target_port}",
              flush=True)
        t = threading.Thread(target=pump, args=(client, upstream), daemon=True)
        t.start()
        pump(upstream, client)
        t.join()
    except Exception as exc:  # noqa: BLE001 - log and keep serving
        print(f"forward error: {exc}", flush=True)
    finally:
        for sock in (client, upstream):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass


srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", listen_port))
srv.listen(5)
print(f"listening on 127.0.0.1:{listen_port} -> {target_host}:{target_port}",
      flush=True)
while True:
    conn, _ = srv.accept()
    threading.Thread(target=handle, args=(conn,), daemon=True).start()
