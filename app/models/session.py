import time
from dataclasses import dataclass, field

@dataclass
class Session:
    id: str
    client_id: str
    device_id: str
    created_at: float = field(default_factory=time.time)

    def get_other_id(self, my_id: str) -> str:
        if my_id == self.client_id:
            return self.device_id
        if my_id == self.device_id:
            return self.client_id
        return ""
