
import json
import secrets
import subprocess
import threading
import time

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

from eth_account import Account
from eth_account.messages import encode_defunct

# Blockchain configuration
RPC_URL = "http://10.10.3.2:8545"
CONTRACT = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
SELECTOR = "f11107e6"

# Time settings (seconds)
CHALLENGE_TTL = 60
SESSION_TTL = 60
CHECK_INTERVAL = 2

# Device IP -> Gateway interface
DEVICES = {
    "10.10.1.2": "eth1",
    "10.10.2.2": "eth2"
}

challenges = {}
sessions = {}
lock = threading.RLock()


def firewall(*args):
    subprocess.run(
        ["iptables", "-w", *args],
        check=True
    )


def firewall_rule(ip):
    return [
        "-i", DEVICES[ip],
        "-s", ip,
        "-j", "ACCEPT"
    ]


def setup_firewall():
    check = subprocess.run(
        ["iptables", "-w", "-L", "WIRELESS_AUTH"],
        capture_output=True
    )

    if check.returncode != 0:
        firewall("-N", "WIRELESS_AUTH")

    # Reset old access permissions
    firewall("-F", "WIRELESS_AUTH")

    check = subprocess.run(
        [
            "iptables", "-w", "-C", "INPUT",
            "-p", "tcp", "--dport", "9090",
            "-j", "WIRELESS_AUTH"
        ],
        capture_output=True
    )

    if check.returncode != 0:
        firewall(
            "-I", "INPUT", "1",
            "-p", "tcp", "--dport", "9090",
            "-j", "WIRELESS_AUTH"
        )

    firewall("-A", "WIRELESS_AUTH", "-j", "REJECT")
    print("Firewall initialized: default DENY", flush=True)


def allow_device(ip):
    if ip not in DEVICES:
        raise ValueError("Unknown device")

    rule = firewall_rule(ip)

    check = subprocess.run(
        ["iptables", "-w", "-C", "WIRELESS_AUTH", *rule],
        capture_output=True
    )

    if check.returncode != 0:
        firewall("-I", "WIRELESS_AUTH", "1", *rule)

    print(f"ACCESS GRANTED: {ip}", flush=True)


def revoke_device(ip):
    rule = firewall_rule(ip)

    while True:
        check = subprocess.run(
            ["iptables", "-w", "-C", "WIRELESS_AUTH", *rule],
            capture_output=True
        )

        if check.returncode != 0:
            break

        firewall("-D", "WIRELESS_AUTH", *rule)

    print(f"ACCESS REVOKED: {ip}", flush=True)


def blockchain_authorized(address):
    encoded = address.lower()[2:].zfill(64)

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "eth_call",
        "params": [
            {
                "to": CONTRACT,
                "data": "0x" + SELECTOR + encoded
            },
            "latest"
        ]
    }

    request = Request(
        RPC_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    with urlopen(request, timeout=5) as response:
        result = json.load(response)

    if "error" in result or "result" not in result:
        raise ValueError("Blockchain query failed")

    value = result["result"]

    if not isinstance(value, str) or len(value) != 66:
        raise ValueError("Invalid Blockchain response")

    return int(value, 16) == 1


def session_monitor():
    while True:
        time.sleep(CHECK_INTERVAL)

        with lock:
            snapshot = list(sessions.items())

        for ip, session in snapshot:
            reason = None

            if time.monotonic() >= session["expires"]:
                reason = "Session expired"
            else:
                try:
                    if not blockchain_authorized(session["address"]):
                        reason = "Blockchain authorization revoked"
                except Exception as error:
                    print("Blockchain error:", error, flush=True)
                    reason = "Blockchain verification unavailable"

            if reason:
                with lock:
                    current = sessions.get(ip)

                    if current is None:
                        continue

                    if current["token"] != session["token"]:
                        continue

                    if (
                        reason == "Session expired"
                        and time.monotonic() < current["expires"]
                    ):
                        continue

                    revoke_device(ip)
                    sessions.pop(ip, None)

                print(f"{reason}: {ip}", flush=True)


class AuthHandler(BaseHTTPRequestHandler):

    def reply(self, code, data):
        body = json.dumps(data).encode()

        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            client_ip = self.client_address[0]

            if client_ip not in DEVICES:
                return self.reply(403, {
                    "status": "DENIED",
                    "reason": "Unknown network client"
                })

            length = int(self.headers.get("Content-Length", 0))

            if length <= 0 or length > 4096:
                return self.reply(400, {
                    "error": "Invalid request size"
                })

            data = json.loads(self.rfile.read(length))
            address = str(data["address"]).lower()

            if len(address) != 42 or not address.startswith("0x"):
                return self.reply(400, {
                    "error": "Invalid Ethereum address"
                })

            int(address[2:], 16)

            if self.path == "/challenge":
                nonce = secrets.token_hex(32)

                with lock:
                    challenges[(client_ip, address)] = (
                        nonce,
                        time.monotonic() + CHALLENGE_TTL
                    )

                return self.reply(200, {
                    "challenge": nonce
                })

            if self.path == "/verify":
                with lock:
                    record = challenges.pop(
                        (client_ip, address), None
                    )

                if record is None:
                    return self.reply(403, {
                        "status": "DENIED",
                        "reason": "Missing or reused challenge"
                    })

                nonce, expiry = record

                if time.monotonic() > expiry:
                    return self.reply(403, {
                        "status": "DENIED",
                        "reason": "Challenge expired"
                    })

                message = encode_defunct(text=nonce)

                recovered = Account.recover_message(
                    message,
                    signature=data["signature"]
                )

                if recovered.lower() != address:
                    return self.reply(403, {
                        "status": "DENIED",
                        "reason": "Invalid signature"
                    })

                if not blockchain_authorized(address):
                    return self.reply(403, {
                        "status": "DENIED",
                        "reason": "Not authorized on Blockchain"
                    })

                with lock:
                    allow_device(client_ip)

                    sessions[client_ip] = {
                        "address": address,
                        "expires": time.monotonic() + SESSION_TTL,
                        "token": secrets.token_hex(16)
                    }

                return self.reply(200, {
                    "status": "GRANTED",
                    "address": address,
                    "protected_access": True,
                    "session_seconds": SESSION_TTL
                })

            return self.reply(404, {
                "error": "Unknown endpoint"
            })

        except Exception as error:
            print("Authentication error:", error, flush=True)

            return self.reply(403, {
                "status": "DENIED",
                "reason": "Authentication failed"
            })


class ProtectedHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        body = b"ACCESS GRANTED - Protected Wireless Service\n"

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run_protected_service():
    ThreadingHTTPServer(
        ("0.0.0.0", 9090),
        ProtectedHandler
    ).serve_forever()


setup_firewall()

threading.Thread(
    target=run_protected_service,
    daemon=True
).start()

threading.Thread(
    target=session_monitor,
    daemon=True
).start()

print("Authentication Gateway: port 8080", flush=True)
print("Protected Service: port 9090", flush=True)
print("Session Expiration: 60 seconds", flush=True)
print("Blockchain Revocation Monitor: active", flush=True)

ThreadingHTTPServer(
    ("0.0.0.0", 8080),
    AuthHandler
).serve_forever()
