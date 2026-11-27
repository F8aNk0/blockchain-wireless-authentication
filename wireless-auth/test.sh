
#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/blockchain-wireless/secure-iot-framework-with-blockchain/wireless-auth"

IMAGE="wireless-auth-python"
CONTRACT="0x5FbDB2315678afecb367f032d93F642f64180aa3"

echo "======================================"
echo " WIRELESS AUTHENTICATION TEST SUITE"
echo "======================================"

echo "[1] Checking Blockchain connection..."

sudo docker run --rm \
  --network container:clab-blockchain-auth-blockchain \
  --entrypoint cast \
  ghcr.io/foundry-rs/foundry:latest \
  chain-id \
  --rpc-url http://127.0.0.1:8545

echo "[2] Checking Device 1 registration..."

DEVICE1=$(sudo docker run --rm \
  -v "$PWD/wallets/device1.json:/app/device.json:ro" \
  "$IMAGE" python -c \
  'import json; print(json.load(open("/app/device.json"))["address"])')

AUTH_RESULT=$(sudo docker run --rm \
  --network container:clab-blockchain-auth-blockchain \
  --entrypoint cast \
  ghcr.io/foundry-rs/foundry:latest \
  call "$CONTRACT" \
  "isDeviceAuthorized(address)(bool)" "$DEVICE1" \
  --rpc-url http://127.0.0.1:8545)

echo "Device 1 registered: $AUTH_RESULT"

if [ "$AUTH_RESULT" != "true" ]; then
    echo "Device 1 is not authorized."
    echo "Register Device 1 before running positive tests."
    exit 1
fi

echo "[3] Testing Device 1..."

sudo docker run --rm \
  --network container:clab-blockchain-auth-device1 \
  -v "$PWD/device_client.py:/app/device_client.py:ro" \
  -v "$PWD/wallets/device1.json:/app/wallets/device.json:ro" \
  "$IMAGE" \
  python device_client.py device1 10.10.1.1

echo "[4] Testing Device 2..."

sudo docker run --rm \
  --network container:clab-blockchain-auth-device2 \
  -v "$PWD/device_client.py:/app/device_client.py:ro" \
  -v "$PWD/wallets/device2.json:/app/wallets/device.json:ro" \
  "$IMAGE" \
  python device_client.py device2 10.10.2.1

echo "[5] Testing Replay Attack..."

sudo docker run --rm \
  --network container:clab-blockchain-auth-device1 \
  -v "$PWD/replay_test.py:/app/replay_test.py:ro" \
  -v "$PWD/wallets/device1.json:/app/wallets/device.json:ro" \
  "$IMAGE" \
  python replay_test.py

echo "[6] Testing Identity Spoofing..."

sudo docker run --rm \
  --network container:clab-blockchain-auth-device2 \
  -v "$PWD/spoof_test.py:/app/spoof_test.py:ro" \
  -v "$PWD/wallets/device2.json:/app/wallets/device.json:ro" \
  "$IMAGE" \
  python spoof_test.py

echo ""
echo "======================================"
echo " TEST COMMANDS COMPLETED"
echo "======================================"
echo "Review each result above for PASS/FAIL."
echo "Session expiry and revocation are separate tests."
