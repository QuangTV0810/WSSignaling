import json
import logging
from dataclasses import dataclass, field
from typing import Dict, Any

logger = logging.getLogger(__name__)

@dataclass
class StunConfig:
    host: str = ""
    port: int = 0

@dataclass
class TurnConfig:
    host: str = ""
    port: int = 0
    username: str = ""
    password: str = ""

@dataclass
class IceConfig:
    relay_only: bool = False
    stun: StunConfig = field(default_factory=StunConfig)
    turn: TurnConfig = field(default_factory=TurnConfig)

class Config:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.ice = IceConfig()
        self.signaling_host: str = "0.0.0.0"
        self.signaling_port: int = 0

    def load(self) -> bool:
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
                
                signaling = data.get("signaling", {})
                self.signaling_host = signaling.get("host", self.signaling_host)
                self.signaling_port = signaling.get("port", self.signaling_port)
                
                self.ice.relay_only = data.get("relay_only", False)
                
                stun_data = data.get("stun", {})
                self.ice.stun.host = stun_data.get("host", "")
                self.ice.stun.port = stun_data.get("port", 0)
                
                turn_data = data.get("turn", {})
                self.ice.turn.host = turn_data.get("host", "")
                self.ice.turn.port = turn_data.get("port", 0)
                self.ice.turn.username = turn_data.get("username", "")
                self.ice.turn.password = turn_data.get("credential", turn_data.get("password", ""))
                
            logger.info(f"Loaded configuration from {self.config_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to load config {self.config_path}: {e}")
            return False

    def get_ice_servers(self) -> list:
        servers = []
        if self.ice.stun.host:
            servers.append({"urls": f"stun:{self.ice.stun.host}:{self.ice.stun.port}"})
        
        if self.ice.turn.host:
            servers.append({
                "urls": f"turn:{self.ice.turn.host}:{self.ice.turn.port}?transport=udp",
                "username": self.ice.turn.username,
                "credential": self.ice.turn.password
            })
        return servers
