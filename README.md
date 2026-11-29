
# Blockchain-Based Wireless Authentication and Access Control Using Containerlab

**Author:** Waseem Ahmad  
**Student ID:** 12326183  
**University:** An-Najah National University  
**Course:** Wireless Networks and Security

## Project Overview

This project extends an existing Ethereum-based IoT security framework by integrating blockchain authorization with cryptographic device authentication and practical network service access control.

The original smart contract is reused as an on-chain device authorization registry. A Python authentication gateway verifies client identities, queries the contract, and dynamically manages Linux iptables rules.

The system is implemented and tested using Docker and Containerlab on Ubuntu Linux.

> This is an educational wireless-authentication scenario simulated over virtual Ethernet. It is not a real Wi-Fi, IEEE 802.1X, EAP, or RADIUS implementation.

## Original Project and Attribution

Original project:
https://github.com/mhdwasimpm/secure-iot-framework-with-blockchain

Original author: Muhammed Wasim P M

Reused component:
- `contracts/IoTSecurityContract.sol`

The original contract provides device authorization functionality. This extension builds the network authentication and access-control system around it.

## My Implemented Extensions

- Four-node Containerlab topology
- Python challenge-response authentication gateway
- Ethereum ECDSA signature verification
- Blockchain-based authorization queries
- Dynamic Linux iptables access control
- 60-second authenticated sessions
- Automatic on-chain revocation monitoring
- Replay attack testing
- Identity spoofing testing
- Blockchain state persistence and recovery
- Automated setup and testing scripts

## System Architecture

```text
 Device 1 (Authorized)          Device 2 (Unauthorized)
      10.10.1.2                       10.10.2.2
          |                               |
          |                               |
      eth1|                               |eth2
          +------ Authentication Gateway --+
                        |
                   10.10.3.1
                        |
                        | eth3
                        |
               Blockchain Node
                  10.10.3.2
                 Anvil :8545
```

The gateway exposes:

- TCP 8080: Authentication API
- TCP 9090: Protected HTTP service

## Technologies

| Component | Technology |
|---|---|
| Host operating system | Ubuntu Linux |
| Container runtime | Docker |
| Network emulation | Containerlab |
| Smart contract language | Solidity 0.8.24 |
| Local blockchain | Anvil |
| Blockchain tools | Foundry (forge, cast) |
| Gateway | Python 3.12 |
| Signature verification | eth-account |
| Network enforcement | Linux iptables |
| Version control | Git and GitHub |

## Authentication and Authorization Workflow

1. The client sends its Ethereum address to the gateway.
2. The gateway creates a random, single-use challenge.
3. The client signs the challenge using its private key.
4. The gateway verifies the signature using `Account.recover_message()`.
5. The gateway queries `isDeviceAuthorized(address)` through Ethereum JSON-RPC.
6. An authorized client receives temporary access to TCP port 9090.
7. Access is removed after session expiration or blockchain authorization revocation.

Authentication proves control of the corresponding private key.

Authorization determines whether the authenticated address is permitted by the smart contract.

## Test Results

| Test | Observed Result |
|---|---|
| Authorized Device 1 | GRANTED |
| Unauthorized Device 2 | DENIED |
| Replay Attack | Rejected, HTTP 403 |
| Identity Spoofing | Rejected, HTTP 403 |
| Session Expiration | Temporary access revoked |
| Blockchain Revocation | Firewall rule removed |
| Management IP Check | Tested connection rejected |
| Anvil State Recovery | Contract and authorization state restored |

These are functional test results from an isolated laboratory environment, not a formal security audit.

## How to Run

### Requirements

- Ubuntu Linux
- Docker
- Containerlab
- Access to the required Docker images

### Existing Configured Lab

Navigate to:

```bash
cd wireless-auth
```

Check the environment:

```bash
./setup.sh
```

Run the automated test suite:

```bash
./test.sh
```

Inspect the authentication gateway:

```bash
sudo docker logs --tail 30 wireless-auth-gateway
```

Inspect the firewall:

```bash
sudo docker exec wireless-auth-gateway \
  iptables -L WIRELESS_AUTH -n --line-numbers
```

**Important:** A fresh installation also requires creating local device wallets, deploying the contract, and authorizing the intended test device. Existing lab state and wallet files are not included in this repository.

## Project Files

```text
contracts/
  IoTSecurityContract.sol

wireless-auth/
  gateway_auth.py
  device_client.py
  replay_test.py
  spoof_test.py
  setup.sh
  test.sh
  Dockerfile

blockchain.clab.yml
foundry.toml
README.md
LICENSE
```

Additional local scripts may be present for startup and state recovery.

## Security Limitations

- Network links are virtual Ethernet, not real Wi-Fi.
- Client-to-gateway HTTP traffic is not protected by TLS.
- The gateway enforces access using source IP and ingress interface.
- Only one local Anvil node is used.
- The deployment does not demonstrate production blockchain consensus.
- The shared Docker management network requires stronger isolation for production use.
- The original smart contract has not undergone a formal security audit.

## Future Work

- Integrate IEEE 802.1X and FreeRADIUS.
- Add TLS or mutual TLS.
- Strengthen session-to-device binding.
- Evaluate multiple blockchain nodes.
- Perform more extensive security and performance testing.

## License and Credits

This project builds upon the original Secure IoT Framework with Blockchain.

Original author: Muhammed Wasim P M.

The original license and attribution are preserved.
