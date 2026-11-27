
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from eth_account import Account
from eth_account.messages import encode_defunct

# Device 2 tries to impersonate Device 1
GATEWAY = "http://10.10.2.1:8080"

# Authorized Device 1 Ethereum address
VICTIM_ADDRESS = "0xaC49A84B8904A36598a83A2703E6046cf4e46705"

# Attacker has only Device 2 private key
with open("wallets/device.json") as file:
    attacker_wallet = json.load(file)

attacker_key = attacker_wallet["private_key"]
attacker_address = attacker_wallet["address"]


def post(path, data):
    request = Request(
        GATEWAY + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


print("=" * 45)
print("IDENTITY SPOOFING SECURITY TEST")
print("=" * 45)

print("\nReal attacker:", attacker_address)
print("Claimed identity:", VICTIM_ADDRESS)

# Step 1: Request a challenge using Device 1 identity
status, response = post("/challenge", {
    "address": VICTIM_ADDRESS
})

if status != 200:
    raise RuntimeError(f"Challenge failed: {response}")

challenge = response["challenge"]

print("\n[1] Challenge received")

# Step 2: Sign using Device 2 private key
message = encode_defunct(text=challenge)

signed = Account.sign_message(
    message,
    private_key=attacker_key
)

signature = "0x" + signed.signature.hex()

print("[2] Challenge signed using Device 2 key")

# Step 3: Pretend to be Device 1
status, result = post("/verify", {
    "address": VICTIM_ADDRESS,
    "signature": signature
})

print("\n[3] Gateway authentication response")
print("HTTP Status:", status)
print("Result:", result)

# Step 4: Evaluate the result
print("\n" + "=" * 45)
print("FINAL SECURITY RESULT")
print("=" * 45)

if (
    status == 403
    and result.get("status") == "DENIED"
    and result.get("reason") == "Invalid signature"
):
    print("PASS: Identity spoofing rejected!")
else:
    print("FAIL: Unexpected authentication response")
