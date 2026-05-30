# Phase 1 WebSocket Signaling Protocol

This protocol is the first development version for the P2P camera signaling
flow. It uses WebSocket text frames containing JSON.

The `token` field carries a JWT. It is intentionally not verified in phase 1,
and is kept so the message shape can evolve into the authenticated version.

## Transport

- WebSocket protocol name: `isdk-signaling`
- Message encoding: UTF-8 JSON text
- Server binary: `main.py`
- Camera sample: `test/bin/host_sample`
- User sample: `test/bin/client_sample`
- Every signaling message includes `timestamp` as the last JSON field. It is
  Unix epoch time in milliseconds.

## ICE Config

The server reads STUN/TURN values from a runtime JSON config file:

```text
.conf
```

Current fields:

```json
{
  "signaling": {
    "host": "127.0.0.1",
    "port": 23002
  },
  "relay_only": false,
  "stun": {
    "host": "stun.l.google.com",
    "port": 19302
  },
  "turn": {
    "host": "turn.example.com",
    "port": 3478,
    "username": "your-username",
    "credential": "your-password"
  }
  }
  ```

  The server returns this config to both peers during `connect`.
## Error Codes

| Code | Name | Meaning |
| ---: | --- | --- |
| 0    | `OK` | Success. |
| 4001 | `INVALID_ROLE` | `role` is not `device` or `client`. |
| 4002 | `ONLY_USER_CAN_CONNECT` | Camera/device tried to start `connect`; only user can start it. |
| 4003 | `CAMERA_OFFLINE` | Requested camera `connect_to` is not online. |
| 4004 | `UNKNOWN_SESSION` | `session_id` does not exist. |
| 4005 | `TARGET_OFFLINE` | Session exists, but the other peer is offline. |
| 4006 | `UNKNOWN_MESSAGE_TYPE` | Message `type` is unsupported. |
| 4007 | `INVALID_JSON` | WebSocket payload is not valid JSON. |

## token vs session_id

`token` carries the JWT. It identifies and authorizes the peer when the peer
registers or starts a connection. In phase 1 the field exists but is not
verified yet.

`session_id` identifies one P2P connection attempt between one user and one
camera. After `connect` succeeds, all `offer`, `answer`, and `trickle` messages
use `session_id` so the signaling server can relay them to the correct peer.

## Happy Path

```text
camera -> signaling: register(device_id, role="device")
signaling -> camera: register(device_id, error_code=0)

user -> signaling: register(device_id, role="client")
signaling -> user: register(device_id, error_code=0)

user -> signaling: connect(device_id, connect_to)
signaling -> user: connect(device_id, session_id, msg: {ice_servers...})
signaling -> camera: connect(device_id, session_id, msg: {ice_servers...})

camera -> signaling: connect(device_id, session_id, error_code=0)
signaling -> user: connect(device_id, session_id, error_code=0)

camera -> signaling: offer(device_id, session_id, msg: "sdp...")
signaling -> user: offer(device_id, session_id, msg: "sdp...")

user -> signaling: answer(device_id, session_id, msg: "sdp...")
signaling -> camera: answer(device_id, session_id, msg: "sdp...")

user <-> signaling <-> camera: trickle(device_id, session_id, msg: "candidate...")
```

## Messages

### register

Peer request:

```json
{
  "type": "register",
  "device_id": "camera-001",
  "token": "",
  "timestamp": 1778303141000
}
```

Server response OK:

```json
{
  "type": "register",
  "device_id": "camera-001",
  "error_code": 0,
  "msg": "OK",
  "timestamp": 1778303141000
}
```

Server response NG:

```json
{
  "type": "register",
  "device_id": "camera-001",
  "error_code": 4001,
  "msg": "Mô tả lỗi",
  "timestamp": 1778303141000
}
```

### keepalive

Request:

```json
{
  "type": "ping",
  "device_id": "camera-001",
  "timestamp": 1778303141000
}
```

Response:

```json
{
  "type": "pong",
  "device_id": "camera-001",
  "timestamp": 1778303141000
}
```

### connect

User request:

```json
{
  "type": "connect",
  "device_id": "mobile-001",
  "connect_to": "camera-001",
  "timestamp": 1778303141000
}
```

Server response to user NG (e.g. Camera offline):

```json
{
  "type": "connect",
  "device_id": "mobile-001",
  "error_code": 4003,
  "msg": "Target device is offline",
  "timestamp": 1778303141000
}
```

Server response to user OK / Forwarded request to camera:

```json
{
  "type": "connect",
  "device_id": "mobile-001",
  "session_id": "sess-1778303141-1",
  "msg": {
    "relay_only": false,
    "ice_servers": [
      { "urls": "stun:stun.l.google.com:19302"},
      {
        "urls": "turn:turn.example.com:3478?transport=udp",
        "username": "your-username",
        "credential": "your-password"
      }
    ]
  },
  "timestamp": 1778303141000
}
```

(Lưu ý: Trong trường hợp xử lý thành công, Camera không cần phản hồi bản tin connect này mà tiến hành khởi tạo PeerConnection và gửi thẳng bản tin `offer` cho User.)

Camera response NG (Forwarded to user):

```json
{
  "type": "connect",
  "device_id": "camera-001",
  "session_id": "sess-1778303141-1",
  "error_code": 403,
  "msg": "Camera is busy",
  "timestamp": 1778303141000
}
```

### offer

Request (Forwarded to the other side):

```json
{
  "type": "offer",
  "device_id": "camera-001",
  "session_id": "sess-1778303141-1",
  "msg": "v=0...",
  "timestamp": 1778303141000
}
```

Server response NG (e.g. unknown session / target offline):

```json
{
  "type": "offer",
  "device_id": "camera-001",
  "session_id": "sess-1778303141-1",
  "error_code": 4004,
  "msg": "Unknown session",
  "timestamp": 1778303141000
}
```

### answer

Request (Forwarded to the other side):

```json
{
  "type": "answer",
  "device_id": "mobile-001",
  "session_id": "sess-1778303141-1",
  "msg": "v=0...",
  "timestamp": 1778303141000
}
```

Server response NG (e.g. unknown session / target offline):

```json
{
  "type": "answer",
  "device_id": "mobile-001",
  "session_id": "sess-1778303141-1",
  "error_code": 4004,
  "msg": "Unknown session",
  "timestamp": 1778303141000
}
```

### trickle

Request (Forwarded to the other side):

```json
{
  "type": "trickle",
  "device_id": "camera-001",
  "session_id": "sess-1778303141-1",
  "msg": "candidate:1 1 udp ...",
  "timestamp": 1778303141000
}
```

Server response NG (e.g. unknown session / target offline):

```json
{
  "type": "trickle",
  "device_id": "camera-001",
  "session_id": "sess-1778303141-1",
  "error_code": 4005,
  "msg": "Target offline",
  "timestamp": 1778303141000
}
```

### Generic Errors

```json
{
  "type": "error",
  "device_id": "unknown",
  "error_code": 4006,
  "msg": "Mô tả lỗi",
  "timestamp": 1778303141000
}
```

```
2026-05-17 22:10:51.554 [I] P2PPeerManager (onSignalingConnected:164): 📤 [SEND] to signaling:
{
  "device_id": "camera-001",
  "timestamp": 1779030651554,
  "token": "",
  "type": "register"
}

2026-05-17 22:10:51 [INFO] app.handlers.signaling: 📥 [RECV] From unknown (('1.2.3.4', 40448)):
{
  "type": "register",
  "device_id": "camera-001",
  "token": "",
  "timestamp": 1779030651554
}

2026-05-17 22:10:51 [INFO] app.models.peer: 📤 [SEND] To camera-001 (('1.2.3.4', 40448)):
{
  "type": "register",
  "device_id": "camera-001",
  "msg": "OK",
  "error_code": 0,
  "timestamp": 1779030651570
}

2026-05-17 22:10:51.567 [I] P2PPeerManager (operator():85): 📥 [RECV] from signaling:
{
  "device_id": "camera-001",
  "error_code": 0,
  "msg": "OK",
  "timestamp": 1779030651570,
  "type": "register"
}
```