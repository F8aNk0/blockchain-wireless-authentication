
import json
import sys

from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from eth_account import Account
from eth_account.messages import encode_defunct

device = sys.argv[1]
gateway = sys.argv[2]

with open("wallets/device.json") as file:
    wallet = json.load(file)

address = wallet["address"]
private_key = wallet["private_key"]


def post(path, data):
    request = Request(
        f"http://{gateway}:8080{path}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urlopen(request, timeout=5) as response:
            return json.load(response)
    except HTTPError as error:
        return json.load(error)


def check_protected():
    try:
        with urlopen(
            f"http://{gateway}:9090",
            timeout=3
        ) as response:
            print("Protected service:", response.read().decode().strip())
    except (HTTPError, URLError, TimeoutError):
        print("Protected service: BLOCKED")


print("Device:", device)
print("Ethereum Address:", address)

print("\nBefore Authentication:")
check_protected()

challenge_response = post("/challenge", {
    "address": address
})

challenge = challenge_response["challenge"]
message = encode_defunct(text=challenge)

signature = Account.sign_message(
    message,
    private_key=private_key
).signature.hex()

result = post("/verify", {
    "address": address,
    "signature": "0x" + signature
})

print("\nAuthentication Result:", result)

print("\nAfter Authentication:")
check_protected()
