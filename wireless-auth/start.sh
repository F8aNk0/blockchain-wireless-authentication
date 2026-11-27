
#!/usr/bin/env bash
set -euo pipefail

PROJECT="$HOME/blockchain-wireless/secure-iot-framework-with-blockchain/wireless-auth"

BLOCKCHAIN="clab-blockchain-auth-blockchain"
GATEWAY="clab-blockchain-auth-gateway"
AUTH="wireless-auth-gateway"

CONTRACT="0x5FbDB2315678afecb367f032d93F642f64180aa3"

cd "$PROJECT"

echo "====================================="
echo " BLOCKCHAIN WIRELESS AUTH STARTUP"
echo "====================================="

# 1. Check Docker
echo "[1] Checking Docker..."

sudo docker info >/dev/null
echo "Docker: OK"

# 2. Check Containerlab nodes
echo "[2] Checking network containers..."

for node in \
  clab-blockchain-auth-device1 \
  clab-blockchain-auth-device2 \
  "$GATEWAY" \
  "$BLOCKCHAIN"
do
    state=$(sudo docker inspect \
      -f '{{.State.Running}}' "$node" 2>/dev/null || true)

    if [ "$state" != "true" ]; then
        echo "ERROR: $node is not running"
        echo "Network recovery is required."
        exit 1
    fi

    echo "$node: RUNNING"
done

# 3. Restore Blockchain interface address
echo "[3] Configuring Blockchain IP..."

PID=$(sudo docker inspect \
  -f '{{.State.Pid}}' "$BLOCKCHAIN")

sudo nsenter -t "$PID" -n \
  ip addr replace 10.10.3.2/24 dev eth1

sudo nsenter -t "$PID" -n \
  ip link set eth1 up

echo "Blockchain IP: 10.10.3.2"

# 4. Check Smart Contract
echo "[4] Checking deployed Smart Contract..."

CODE=$(sudo docker run --rm \
  --network "container:$BLOCKCHAIN" \
  --entrypoint cast \
  ghcr.io/foundry-rs/foundry:latest \
  code "$CONTRACT" \
  --rpc-url http://127.0.0.1:8545)

if [ -z "$CODE" ] || [ "$CODE" = "0x" ]; then
    echo "ERROR: Smart Contract is not deployed!"
    echo "Restore Blockchain backup before continuing."
    exit 1
fi

echo "Smart Contract: FOUND"

# 5. Start Authentication Gateway
echo "[5] Checking Authentication Gateway..."

AUTH_STATE=$(sudo docker inspect \
  -f '{{.State.Running}}' "$AUTH" 2>/dev/null || true)

if [ "$AUTH_STATE" = "true" ]; then
    echo "Authentication Gateway: ALREADY RUNNING"
else
    sudo docker rm -f "$AUTH" >/dev/null 2>&1 || true

    sudo docker run -d \
      --name "$AUTH" \
      --cap-add NET_ADMIN \
      --network "container:$GATEWAY" \
      -v "$PROJECT:/app:ro" \
      wireless-auth-python \
      python gateway_auth.py >/dev/null

    sleep 2

    if [ "$(sudo docker inspect \
      -f '{{.State.Running}}' "$AUTH")" != "true" ]; then
        echo "ERROR: Authentication Gateway failed"
        sudo docker logs "$AUTH"
        exit 1
    fi

    echo "Authentication Gateway: STARTED"
fi

echo ""
echo "====================================="
echo "STARTUP CHECKS COMPLETED"
echo "====================================="
echo "Blockchain: 10.10.3.2:8545"
echo "Authentication: Port 8080"
echo "Protected Service: Port 9090"
echo ""
echo "Check logs with:"
echo "sudo docker logs wireless-auth-gateway"
