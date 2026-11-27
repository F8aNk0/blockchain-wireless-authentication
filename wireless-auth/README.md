
# Blockchain-Based Wireless Authentication and Access Control

## 1. Project Overview

This project demonstrates a blockchain-based device authentication
and access control system in a simulated wireless networking environment.

It extends an existing Ethereum-based IoT security framework by integrating:

- Containerlab network emulation
- Ethereum smart contract authorization
- Cryptographic challenge-response authentication
- Python authentication gateway
- Dynamic Linux iptables firewall rules
- Time-limited authentication sessions
- Automatic blockchain-based access revocation
- Security testing against replay and identity spoofing attacks

The goal is to show how blockchain authorization can be integrated
with network access control in a controlled educational environment.

**Scope:** This is an application-level wireless authentication simulation.
It does not implement real Wi-Fi radio communication, IEEE 802.11,
IEEE 802.1X, EAP, or RADIUS.

## 2. Original Open-Source Project

Original repository:
https://github.com/mhdwasimpm/secure-iot-framework-with-blockchain

The original project is called "Secure IoT Framework with Blockchain".

It demonstrates Ethereum smart contracts for IoT security, including
device authorization, communication permissions, data integrity,
and audit logging.

Our project reuses the original Solidity smart contract and extends
its application through a working network authentication prototype.

The original smart contract is located at:

`../contracts/IoTSecurityContract.sol`

## 3. Project Objectives

1. Simulate a network containing multiple client devices and a gateway.
2. Authenticate clients using Ethereum digital signatures.
3. Verify device authorization through an Ethereum smart contract.
4. Allow or deny access to a protected gateway service.
5. Automatically expire authenticated sessions.
6. Revoke access when blockchain authorization changes.
7. Evaluate protection against replay and identity spoofing attacks.
8. Demonstrate the system using Containerlab.

## 4. Technologies Used

| Component | Technology |
|---|---|
| Network emulation | Containerlab |
| Containers | Docker |
| Operating system | Ubuntu Server |
| Blockchain | Ethereum-compatible Anvil |
| Smart contract | Solidity |
| Contract tools | Foundry (Forge and Cast) |
| Authentication gateway | Python 3.12 |
| Digital signatures | eth-account |
| Access control | Linux iptables |
| Communication | HTTP and Ethereum JSON-RPC |
| Automation | Bash scripts |

## 5. Network Architecture

The Containerlab topology contains four nodes:

- Device 1: Authorized client
- Device 2: Unauthorized client
- Gateway: Authentication and access control
- Blockchain: Local Ethereum-compatible Anvil node

Logical topology:

```text
                 +---------------------+
                 |      Gateway        |
                 | Authentication API  |
                 | Firewall + Service  |
                 +---------------------+
                    |       |       |
              eth1  | eth2  |       | eth3
                    |       |       |
             +------+--+ +--+-------+  +---------------+
             | Device 1| | Device 2 |  |  Blockchain   |
             |Authorized| |Unauthorized| | Anvil +       |
             |10.10.1.2| |10.10.2.2 |  | Smart Contract|
             +---------+ +----------+  |10.10.3.2      |
                                        +---------------+
```

Network addressing:

| Node | Interface | IP Address |
|---|---|---|
| Gateway | eth1 | 10.10.1.1/24 |
| Gateway | eth2 | 10.10.2.1/24 |
| Gateway | eth3 | 10.10.3.1/24 |
| Device 1 | eth1 | 10.10.1.2/24 |
| Device 2 | eth1 | 10.10.2.2/24 |
| Blockchain | eth1 | 10.10.3.2/24 |

Containerlab also provides a shared Docker management network.

Authentication API: TCP port 8080

Protected gateway service: TCP port 9090

Blockchain JSON-RPC: TCP port 8545

## 6. Authentication Workflow

The system uses a challenge-response authentication mechanism.

1. A device sends its Ethereum address to the gateway.
2. The gateway generates a temporary random challenge.
3. The device signs the challenge using its private key.
4. The device sends the signature back to the gateway.
5. The gateway recovers the signing Ethereum address.
6. The gateway verifies that the recovered address matches
   the claimed device identity.
7. The gateway calls the Ethereum smart contract to check
   whether the device is authorized.
8. If authorized, the gateway installs an iptables ACCEPT rule.
9. The device receives access to the protected service.
10. The session expires automatically after 60 seconds.

The challenge is single-use and expires after 60 seconds.

An invalid signature or unauthorized blockchain identity
causes authentication to be denied.

## 7. Blockchain Authorization

The smart contract provides the authorization status of each device.

Main functions used by the prototype:

- `authorizeDevice(address)`
- `deauthorizeDevice(address)`
- `isDeviceAuthorized(address)`

The gateway performs a read-only Ethereum JSON-RPC call
to determine whether a device is authorized.

Authorization decisions are enforced locally by the gateway.

Example contract address in the local Anvil deployment:

`0x5FbDB2315678afecb367f032d93F642f64180aa3`

Anvil chain ID: `31337`

The example contract address is specific to the demonstrated
local deployment and may change after a fresh deployment.

## 8. Firewall-Based Access Control

The protected service runs on TCP port 9090.

Before successful authentication, access is denied.

After authentication, the gateway adds an interface-specific
firewall rule for the authenticated device IP address.

Example rule for Device 1:

```bash
iptables -A WIRELESS_AUTH -i eth1 -s 10.10.1.2 -j ACCEPT
```

A final REJECT rule blocks unmatched traffic to the
protected service.

The firewall permits access based on the configured network
interface and source IP after cryptographic authentication.

## 9. Session Management and Revocation

An authenticated session lasts 60 seconds.

A background monitoring process periodically checks session status.

The monitor:

- Removes expired access rules.
- Rechecks authorization against the blockchain.
- Removes access when a device is deauthorized.

The authorization check interval is 2 seconds in the current
gateway implementation.

This demonstrates how changes in blockchain authorization
can affect active network access.

## 10. Security Tests

The following tests were executed successfully.

| Test | Expected Result | Observed Result |
|---|---|---|
| Device 1 before authentication | Blocked | PASS |
| Device 1 valid authentication | Granted | PASS |
| Device 2 unauthorized | Denied | PASS |
| Session expiration | Access removed | PASS |
| Blockchain revocation | Access removed | PASS |
| Replay attack | Rejected | PASS |
| Identity spoofing | Rejected | PASS |
| Management IP access attempt | Blocked | PASS |
| Blockchain backup restoration | Contract restored | PASS |

### 10.1 Authorized Device

Device 1 presents a valid digital signature and is authorized
by the smart contract.

Result: GRANTED.

The protected service becomes accessible.

### 10.2 Unauthorized Device

Device 2 presents its own valid identity but is not authorized
by the smart contract.

Result: DENIED.

The protected service remains blocked.

### 10.3 Replay Attack

The attacker attempts to reuse an already accepted
authentication signature.

The gateway rejects the reused challenge.

Observed result:

`DENIED: Missing or reused challenge`

### 10.4 Identity Spoofing

Device 2 attempts to claim Device 1's Ethereum address
while signing with Device 2's private key.

The gateway detects the identity mismatch.

Observed result:

`DENIED: Invalid signature`

### 10.5 Blockchain Revocation

Device 1 is initially authenticated and receives access.

Its authorization is then removed from the blockchain.

The gateway monitor detects the change and removes
the corresponding firewall permission.

### 10.6 Management Network Access

Attempts to access the protected service through the
Gateway's Docker management IP were rejected during testing.

This result does not establish complete network isolation.

## 11. Project Files

Main project directory:

`wireless-auth/`

Files:

```text
wireless-auth/
├── Dockerfile
├── gateway_auth.py
├── device_client.py
├── replay_test.py
├── spoof_test.py
├── start.sh
├── setup.sh
├── test.sh
├── README.md
├── wallets/
│   ├── device1.json
│   └── device2.json
└── backups/
    └── anvil-state.hex
```

The Containerlab topology file is located at:

`~/blockchain-wireless/blockchain.clab.yml`

Wallets contain private keys and must not be published.

Blockchain backup data may also contain sensitive test-state
information and should not be committed publicly.

## 12. Running the Project

### Requirements

- Ubuntu Server
- Docker
- Containerlab
- Python authentication Docker image
- Foundry Docker image
- The existing project files and test wallets
- A deployed contract or a verified compatible Anvil backup

The current automation scripts are designed for the
project's local directory layout.

### Step 1: Open the Project Directory

```bash
cd ~/blockchain-wireless/secure-iot-framework-with-blockchain/wireless-auth
```

### Step 2: Start or Check the Environment

```bash
chmod +x setup.sh start.sh test.sh
./setup.sh
```

The setup script:

- Checks Docker.
- Checks the four Containerlab nodes.
- Deploys the topology if all lab nodes are absent.
- Configures the blockchain interface.
- Checks the smart contract.
- Restores the saved Anvil state if the contract is absent.
- Starts the authentication gateway if necessary.

A partially running topology is intentionally not
recreated automatically.

### Step 3: Run the Tests

```bash
./test.sh
```

The test script runs:

1. Blockchain connectivity check.
2. Device 1 authorization check.
3. Authorized Device 1 authentication.
4. Unauthorized Device 2 authentication.
5. Replay attack test.
6. Identity spoofing test.

Session expiration and blockchain revocation were tested
separately and are not part of the automated test script.

### Step 4: Inspect Gateway Logs

```bash
sudo docker logs wireless-auth-gateway
```

### Step 5: Inspect Firewall Rules

```bash
sudo docker exec wireless-auth-gateway \
  iptables -L WIRELESS_AUTH -n -v --line-numbers
```

## 13. Backup and Recovery

The local blockchain state can be backed up using
the Anvil `anvil_dumpState` JSON-RPC method.

The resulting backup is stored as:

`backups/anvil-state.hex`

The backup was successfully tested by:

1. Starting a separate temporary Anvil instance.
2. Restoring the saved state using `anvil_loadState`.
3. Checking that the deployed smart contract exists.
4. Verifying chain ID 31337.

The original blockchain was not destroyed during this test.

Full recovery after deleting the Containerlab topology
has not yet been end-to-end tested.

## 14. Improvements Over the Original Project

The original repository provides an Ethereum-based
IoT security smart contract framework.

Our extension adds a functioning simulated network
and a gateway that enforces contract authorization.

Main extensions:

1. Four-node Containerlab network topology.
2. Python challenge-response authentication server.
3. Ethereum signature verification.
4. Integration with on-chain device authorization.
5. Dynamic firewall enforcement.
6. Expiring access sessions.
7. Automatic revocation monitoring.
8. Replay attack test.
9. Identity spoofing test.
10. Management network access testing.
11. Startup and testing automation.
12. Blockchain state backup and recovery testing.

## 15. Security Limitations

This project is an educational prototype.

Important limitations:

- It does not implement actual wireless radio communication.
- It does not implement IEEE 802.1X, EAP, or RADIUS.
- Client-to-gateway HTTP traffic is not protected by TLS.
- Firewall permissions depend on network interface and IP address.
- IP spoofing and network-layer attacks are not comprehensively prevented.
- Docker's shared management network is not completely isolated.
- The local Anvil chain is a single development node, not a
  production decentralized blockchain network.
- Wallet files require secure storage.
- Full recovery after deleting all containers still requires testing.

Therefore, successful security tests demonstrate protection
against the specific tested scenarios, not complete security.

## 16. Future Work

Potential improvements include:

- Integration with FreeRADIUS or IEEE 802.1X.
- Testing with real wireless access points.
- TLS for client-to-gateway communication.
- Stronger session binding to cryptographic identities.
- Management network isolation.
- Improved wallet and key management.
- Persistent blockchain storage.
- Expanded automated security tests.
- Performance and scalability evaluation.

## 17. Conclusion

This project demonstrates the integration of Ethereum-based
device authorization with practical network access enforcement
using Containerlab, Python, and iptables.

The implementation successfully distinguishes authorized
from unauthorized devices, verifies digital signatures,
prevents challenge replay, rejects tested identity spoofing
attempts, expires sessions, and responds to blockchain revocation.

The prototype provides a foundation for further research into
blockchain-assisted authentication and access control in
wireless networking environments.

## 18. Attribution

Original open-source project:

https://github.com/mhdwasimpm/secure-iot-framework-with-blockchain

Original project: Secure IoT Framework with Blockchain.

This work is an educational extension built on top of the
original Ethereum smart contract framework.

The original repository includes an MIT license.
Refer to the original LICENSE file for its terms.
