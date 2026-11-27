
#!/usr/bin/env bash
set -euo pipefail

PROJECT="$HOME/blockchain-wireless"
AUTH_DIR="$PROJECT/secure-iot-framework-with-blockchain/wireless-auth"
TOPO="$AUTH_DIR/../blockchain.clab.yml"

BLOCKCHAIN="clab-blockchain-auth-blockchain"
GATEWAY="clab-blockchain-auth-gateway"
AUTH="wireless-auth-gateway"

CONTRACT="0x5FbDB2315678afecb367f032d93F642f64180aa3"
IMAGE="ghcr.io/foundry-rs/foundry:latest"

cd "$AUTH_DIR"

echo "======================================"
echo " BLOCKCHAIN WIRELESS AUTH SETUP"
echo "======================================"

running() {
    [ "$(sudo docker inspect \
        -f '{{.State.Running}}' "$1" \
        2>/dev/null || true)" = "true" ]
}

echo "[1] Checking Docker..."
sudo docker info >/dev/null
echo "Docker OK"

echo "[2] Checking Containerlab..."

NODES=(
    clab-blockchain-auth-device1
    clab-blockchain-auth-device2
    "$GATEWAY"
    "$BLOCKCHAIN"
)

COUNT=0

for node in "${NODES[@]}"; do
    if running "$node"; then
        COUNT=$((COUNT + 1))
    fi
done

if [ "$COUNT" -eq 0 ]; then
    echo "Deploying Containerlab network..."
    sudo containerlab deploy -t "$TOPO"
elif [ "$COUNT" -ne 4 ]; then
    echo "ERROR: Only $COUNT/4 nodes are running."
    echo "Partial lab detected. No changes made."
    exit 1
else
    echo "All 4 nodes are already running."
fi

for node in "${NODES[@]}"; do
    if ! running "$node"; then
        echo "ERROR: $node is not running"
        exit 1
    fi
done

echo "[3] Configuring Blockchain network..."

PID=$(sudo docker inspect \
    -f '{{.State.Pid}}' "$BLOCKCHAIN")

sudo nsenter -t "$PID" -n \
    ip addr replace 10.10.3.2/24 dev eth1

sudo nsenter -t "$PID" -n \
    ip link set eth1 up

echo "Blockchain IP configured."

echo "[4] Checking Ethereum Smart Contract..."

CODE=$(sudo docker run --rm \
    --network "container:$BLOCKCHAIN" \
    --entrypoint cast \
    "$IMAGE" \
    code "$CONTRACT" \
    --rpc-url http://127.0.0.1:8545)

if [ "$CODE" = "0x" ] || [ -z "$CODE" ]; then

    echo "Contract not found."
    echo "Restoring Blockchain backup..."

    if ! sudo test -s backups/anvil-state.hex; then
        echo "ERROR: Blockchain backup missing."
        exit 1
    fi

    sudo docker run --rm -i \
      --network "container:$BLOCKCHAIN" \
      -v "$AUTH_DIR/backups:/backup:ro" \
      --entrypoint python \
      wireless-auth-python - <<'PY'
import json
from pathlib import Path
from urllib.request import Request, urlopen

state = Path(
    "/backup/anvil-state.hex"
).read_text().strip()

payload = {
    "jsonrpc": "2.0",
    "method": "anvil_loadState",
    "params": [state],
    "id": 1
}

request = Request(
    "http://127.0.0.1:8545",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"}
)

with urlopen(request, timeout=30) as response:
    result = json.load(response)

if result.get("result") is not True:
    raise RuntimeError(
        f"Blockchain restore failed: {result}"
    )

print("Blockchain state restored.")
PY

    CODE=$(sudo docker run --rm \
        --network "container:$BLOCKCHAIN" \
        --entrypoint cast \
        "$IMAGE" \
        code "$CONTRACT" \
        --rpc-url http://127.0.0.1:8545)

    if [ "$CODE" = "0x" ] || [ -z "$CODE" ]; then
        echo "ERROR: Contract restoration failed."
        exit 1
    fi
fi

echo "Smart Contract FOUND"

echo "[5] Checking Authentication Gateway..."

if running "$AUTH"; then
    echo "Authentication Gateway already running."
else
    sudo docker rm -f "$AUTH" >/dev/null 2>&1 || true

    sudo docker run -d \
      --name "$AUTH" \
      --cap-add NET_ADMIN \
      --network "container:$GATEWAY" \
      -v "$AUTH_DIR:/app:ro" \
      wireless-auth-python \
      python gateway_auth.py >/dev/null

    sleep 2

    if ! running "$AUTH"; then
        echo "ERROR: Authentication Gateway failed."
        sudo docker logs "$AUTH"
        exit 1
    fi

    echo "Authentication Gateway started."
fi

echo ""
echo "======================================"
echo " SETUP COMPLETED SUCCESSFULLY"
echo "======================================"
echo "Blockchain: 10.10.3.2:8545"
echo "Authentication: Port 8080"
echo "Protected Service: Port 9090"
echo ""
echo "Ready for testing."
