import json
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class Peer:
    def __init__(self, websocket, peer_id: str = ""):
        self.websocket = websocket
        self.id = peer_id

    async def send_json(self, data: dict):
        if "timestamp" not in data:
            data["timestamp"] = int(time.time() * 1000)
        
        try:
            logger.info(f"📤 [SEND] To {self.id or 'unknown'} ({self.websocket.remote_address}):\n{json.dumps(data, indent=2)}")
            message = json.dumps(data)
            await self.websocket.send(message)
        except Exception as e:
            logger.error(f"Failed to send message to peer {self.id}: {e}")

    def __repr__(self):
        return f"Peer(id={self.id})"
