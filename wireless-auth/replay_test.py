
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from eth_account import Account
from eth_account.messages import encode_defunct

GATEWAY = "http://10.10.1.1:8080"

with open("wallets/device.json") as file:
    wallet = json.load(file)

address = wallet["address"]
private_key = wallet["private_key"]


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
print("REPLAY ATTACK SECURITY TEST")
print("=" * 45)

# Step 1: Request one challenge
print("\n[1] Requesting challenge...")

status, response = post(
    "/challenge",
    {"address": address}
)

if status != 200:
    raise RuntimeError(f"Challenge failed: {response}")

challenge = response["challenge"]

print("Challenge received successfully")

# Step 2: Sign the challenge once
print("\n[2] Signing challenge...")

message = encode_defunct(text=challenge)

signed = Account.sign_message(
    message,
    private_key=private_key
)

signature = "0x" + signed.signature.hex()

print("Digital signature generated")

# Same payload will be sent twice
payload = {
    "address": address,
    "signature": signature
}

# Step 3: First authentication attempt
print("\n[3] First authentication attempt")

first_status, first_result = post(
    "/verify",
    payload
)

print("HTTP Status:", first_status)
print("Result:", first_result)

# Step 4: Replay the exact same request
print("\n[4] Replaying the SAME signature")

second_status, second_result = post(
    "/verify",
    payload
)

print("HTTP Status:", second_status)
print("Result:", second_result)

# Step 5: Evaluate results
print("\n" + "=" * 45)
print("FINAL SECURITY RESULT")
print("=" * 45)

if (
    first_status == 200
    and first_result.get("status") == "GRANTED"
    and second_status == 403
    and second_result.get("status") == "DENIED"
    and second_result.get("reason")
        == "Missing or reused challenge"
):
    print("PASS: Replay attack rejected!")

else:
    print("FAIL: Unexpected authentication results")
