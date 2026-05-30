import asyncio
import logging
import websockets
from app.core.config import Config
from app.core.manager import SignalingManager
from app.handlers.signaling import SignalingHandler
from app.models.peer import Peer
from app.core.constants import Protocol

logger = logging.getLogger(__name__)

class SignalingServer:
    def __init__(self, config: Config):
        self.config = config
        self.manager = SignalingManager()
        self.handler = SignalingHandler(self.manager, self.config)
        self.protocol = Protocol.DEFAULT_SUBPROTOCOL

    async def ws_handler(self, websocket):
        peer = Peer(websocket)
        logger.info(f"New connection from {websocket.remote_address}")
        
        try:
            async for message in websocket:
                await self.handler.handle_message(peer, message)
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Connection closed for {peer.id or 'unknown'}")
        except Exception as e:
            logger.error(f"Error in connection {peer.id or 'unknown'}: {e}")
        finally:
            if peer.id:
                self.manager.unregister_peer(peer.id)

    async def run(self):
        async with websockets.serve(
            self.ws_handler,
            self.config.signaling_host,
            self.config.signaling_port
        ):
            logger.info(f"Signaling server started on {self.config.signaling_host}:{self.config.signaling_port}")
            await asyncio.Future()  # run forever
