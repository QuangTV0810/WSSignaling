import json
import logging
from typing import Dict, Any, Callable, Awaitable
from app.core.constants import Protocol, SignalingErrorCode
from app.core.manager import SignalingManager
from app.core.config import Config
from app.models.peer import Peer

logger = logging.getLogger(__name__)

class SignalingHandler:
    def __init__(self, manager: SignalingManager, config: Config):
        self.manager = manager
        self.config = config
        self.dispatch_map: Dict[str, Callable[[Peer, Dict[str, Any]], Awaitable[None]]] = {
            Protocol.TYPE_REGISTER: self.handle_register,
            Protocol.TYPE_PING: self.handle_ping,
            Protocol.TYPE_CONNECT: self.handle_connect,
            Protocol.TYPE_OFFER: self.handle_relay,
            Protocol.TYPE_ANSWER: self.handle_relay,
            Protocol.TYPE_TRICKLE: self.handle_relay,
        }

    async def handle_message(self, peer: Peer, raw_message: str):
        try:
            data = json.loads(raw_message)
            logger.info(f"📥 [RECV] From {peer.id or 'unknown'} ({peer.websocket.remote_address}):\n{json.dumps(data, indent=2)}")
            msg_type = data.get(Protocol.KEY_TYPE)
            
            handler = self.dispatch_map.get(msg_type)
            if handler:
                await handler(peer, data)
            else:
                await self.send_error(peer, SignalingErrorCode.UNKNOWN_MESSAGE_TYPE, 
                                    f"Unknown message type: {msg_type}")
        except json.JSONDecodeError:
            await self.send_error(peer, SignalingErrorCode.INVALID_JSON, "Invalid JSON format")
        except Exception as e:
            logger.exception(f"Error processing message from {peer.id}: {e}")

    async def handle_register(self, peer: Peer, data: Dict[str, Any]):
        peer.id = data.get(Protocol.KEY_DEVICE_ID)
        
        if not peer.id:
            peer.id = self.manager.generate_client_id()

        self.manager.register_peer(peer)
        
        await peer.send_json({
            Protocol.KEY_TYPE: Protocol.TYPE_REGISTER,
            Protocol.KEY_DEVICE_ID: peer.id,
            Protocol.KEY_ERROR_CODE: int(SignalingErrorCode.OK),
            Protocol.KEY_MSG: "OK"
        })

    async def handle_ping(self, peer: Peer, data: Dict[str, Any]):
        await peer.send_json({
            Protocol.KEY_TYPE: Protocol.TYPE_PONG,
            Protocol.KEY_DEVICE_ID: peer.id
        })

    async def handle_connect(self, peer: Peer, data: Dict[str, Any]):
        # Check if this is a response from the device or a request from the client
        session_id = data.get(Protocol.KEY_SESSION_ID)
        if session_id:
            # This is a response from the device
            await self.handle_connect_response(peer, data)
            return

        # This is a request from the client
        target_id = data.get(Protocol.KEY_CONNECT_TO, "")
        device = self.manager.get_peer(target_id)
        
        if not device:
            await self.send_error(peer, SignalingErrorCode.CAMERA_OFFLINE, "Target device is offline", 
                                  msg_type=Protocol.TYPE_CONNECT)
            return

        session = self.manager.create_session(peer.id, device.id)
        ice_servers = self.config.get_ice_servers()
        relay_only = self.config.ice.relay_only

        connect_msg = {
            Protocol.KEY_TYPE: Protocol.TYPE_CONNECT,
            Protocol.KEY_DEVICE_ID: peer.id,
            Protocol.KEY_SESSION_ID: session.id,
            Protocol.KEY_MSG: {
                "relay_only": relay_only,
                "ice_servers": ice_servers
            }
        }

        # Send to both user and device according to new protocol (or just one side if logic dictates)
        # Protocol says: "Server response to user / Forwarded request to camera"
        await peer.send_json(connect_msg)
        await device.send_json(connect_msg)

    async def handle_connect_response(self, peer: Peer, data: Dict[str, Any]):
        session_id = data.get(Protocol.KEY_SESSION_ID)
        session = self.manager.get_session(session_id)
        
        if not session:
            await self.send_error(peer, SignalingErrorCode.UNKNOWN_SESSION, "Unknown session", 
                                  msg_type=Protocol.TYPE_CONNECT)
            return

        client = self.manager.get_peer(session.client_id)
        if client:
            # Relay the device response back to the client
            response = {
                Protocol.KEY_TYPE: Protocol.TYPE_CONNECT,
                Protocol.KEY_DEVICE_ID: peer.id,
                Protocol.KEY_SESSION_ID: session_id,
                Protocol.KEY_ERROR_CODE: data.get(Protocol.KEY_ERROR_CODE, int(SignalingErrorCode.OK)),
                Protocol.KEY_MSG: data.get(Protocol.KEY_MSG, "OK")
            }
            await client.send_json(response)

    async def handle_relay(self, peer: Peer, data: Dict[str, Any]):
        session_id = data.get(Protocol.KEY_SESSION_ID)
        session = self.manager.get_session(session_id)
        
        msg_type = data.get(Protocol.KEY_TYPE)

        if not session:
            await self.send_error(peer, SignalingErrorCode.UNKNOWN_SESSION, "Unknown session", 
                                  msg_type=msg_type)
            return

        target_id = session.get_other_id(peer.id)
        target = self.manager.get_peer(target_id)
        
        if not target:
            await self.send_error(peer, SignalingErrorCode.TARGET_OFFLINE, "Target peer is offline", 
                                  msg_type=msg_type)
            return

        relayed = data.copy()
        relayed[Protocol.KEY_DEVICE_ID] = peer.id # Identify the sender
        await target.send_json(relayed)

    async def send_error(self, peer: Peer, code: SignalingErrorCode, reason: str, msg_type: str = Protocol.TYPE_ERROR):
        response = {
            Protocol.KEY_TYPE: msg_type,
            Protocol.KEY_DEVICE_ID: peer.id or "unknown",
            Protocol.KEY_ERROR_CODE: int(code),
            Protocol.KEY_MSG: reason
        }
        await peer.send_json(response)
