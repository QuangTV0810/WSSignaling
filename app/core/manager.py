import time
import logging
from typing import Dict, Optional, Set
from app.models.peer import Peer
from app.models.session import Session

logger = logging.getLogger(__name__)

class SignalingManager:
    def __init__(self):
        self.peers: Dict[str, Peer] = {}
        self.sessions: Dict[str, Session] = {}
        self.peer_to_sessions: Dict[str, Set[str]] = {} # peer_id -> set(session_id)
        self.client_counter = 0
        self.session_counter = 0
        self.last_cleanup = time.time()

    def register_peer(self, peer: Peer):
        if peer.id:
            self.peers[peer.id] = peer
            if peer.id not in self.peer_to_sessions:
                self.peer_to_sessions[peer.id] = set()
            logger.info(f"Registered peer: {peer}")

    def unregister_peer(self, peer_id: str):
        # 1. Clean up associated sessions first
        if peer_id in self.peer_to_sessions:
            session_ids = list(self.peer_to_sessions[peer_id])
            for sid in session_ids:
                self.remove_session(sid)
            self.peer_to_sessions.pop(peer_id, None)

        # 2. Unregister the peer
        if peer_id in self.peers:
            peer = self.peers.pop(peer_id)
            logger.info(f"Unregistered peer: {peer}")

    def get_peer(self, peer_id: str) -> Optional[Peer]:
        return self.peers.get(peer_id)

    def create_session(self, client_id: str, device_id: str) -> Session:
        # Periodic cleanup (every 10 minutes)
        if time.time() - self.last_cleanup > 600:
            self.cleanup_expired_sessions()

        self.session_counter += 1
        session_id = f"sess-{int(time.time())}-{self.session_counter}"
        session = Session(session_id, client_id, device_id)
        self.sessions[session_id] = session
        
        # Track session per peer for efficient cleanup
        for pid in [client_id, device_id]:
            if pid not in self.peer_to_sessions:
                self.peer_to_sessions[pid] = set()
            self.peer_to_sessions[pid].add(session_id)
            
        logger.info(f"Created session: {session}")
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        return self.sessions.get(session_id)

    def remove_session(self, session_id: str):
        session = self.sessions.pop(session_id, None)
        if session:
            logger.info(f"Removing session: {session_id}")
            # Remove from tracking maps
            for pid in [session.client_id, session.device_id]:
                if pid in self.peer_to_sessions:
                    self.peer_to_sessions[pid].discard(session_id)

    def cleanup_expired_sessions(self, timeout_seconds: int = 3600):
        """Remove sessions older than timeout_seconds (default 1 hour)"""
        now = time.time()
        expired_ids = [
            sid for sid, s in self.sessions.items() 
            if now - s.created_at > timeout_seconds
        ]
        for sid in expired_ids:
            logger.info(f"Session {sid} expired, cleaning up")
            self.remove_session(sid)
        self.last_cleanup = now

    def generate_client_id(self) -> str:
        self.client_counter += 1
        return f"client-{self.client_counter}"
