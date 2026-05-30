# iCam Signaling Server (Python Version)

A production-ready WebSocket signaling server for WebRTC P2P flows, refactored for scalability and maintainability.

## Features
- **Modular Architecture**: Separated concerns (Config, Models, Manager, Handlers).
- **Dispatcher Pattern**: Easy to add new message types without modifying core server logic.
- **Production Logging**: Structured logging with timestamps and levels.
- **Robust Config**: Decoupled ICE server configuration.

## Project Structure
```text
app/
├── core/
│   ├── config.py       # Configuration loading and validation
│   ├── constants.py    # Protocol constants and error codes
│   └── manager.py      # Peer and Session state management
├── handlers/
│   └── signaling.py    # Message dispatching and business logic
├── models/
│   ├── peer.py         # Peer representation
│   └── session.py      # Session representation
└── server.py           # WebSocket server implementation
main.py                 # Application entry point
.conf                   # Server and ICE configuration (JSON format)
test/                   # Integration tests and C++ samples
├── Makefile
├── client_sample.cpp
├── host_sample.cpp
└── ...
```

## Run

### Configuration

The server reads `.conf` by default. If `.conf` is missing, create it from `.default.conf`:

```bash
cp .default.conf .conf
```

For the easiest startup, use the helper script in the repository root:

```bash
./run_server.sh
```

This script will create `.conf` if needed, set up `.venv`, install dependencies, and launch the server.

### Python Server (Recommended)

Set up a Python virtual environment first:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Then run the server:

```bash
python3 main.py
```

### Samples / Testing

To build the C++ test samples:

```bash
cd test
make
cd ..
```

Terminal 2 (Device/Host simulation):

```bash
./test/bin/host_sample camera-001
```

Terminal 3 (Client/User simulation):

```bash
./test/bin/client_sample mobile-001 camera-001
```

## Message Flow

```text
camera -> signaling: register(udid, name, role="device")
signaling -> camera: register_result(udid)

user -> signaling: register(id, role="client")
signaling -> user: register_result(id)

user -> signaling: connect(peerId)
signaling -> user: connect_result(sessionId, ice_servers)
signaling -> camera: connect(sessionId, from, ice_servers)

camera -> signaling: offer(sessionId, sdp)
signaling -> user: offer(sessionId, from, sdp)

user -> signaling: answer(sessionId, sdp)
signaling -> camera: answer(sessionId, from, sdp)

user <-> signaling <-> camera: trickle(sessionId, candidate)
```
