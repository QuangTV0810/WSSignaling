from enum import IntEnum

class SignalingErrorCode(IntEnum):
    OK = 0
    INVALID_ROLE = 4001
    ONLY_USER_CAN_CONNECT = 4002
    CAMERA_OFFLINE = 4003
    UNKNOWN_SESSION = 4004
    TARGET_OFFLINE = 4005
    UNKNOWN_MESSAGE_TYPE = 4006
    INVALID_JSON = 4007

class Protocol:
    DEFAULT_SUBPROTOCOL = "isdk-signaling"
    
    TYPE_REGISTER = "register"
    TYPE_PING = "ping"
    TYPE_PONG = "pong"
    TYPE_CONNECT = "connect"
    TYPE_OFFER = "offer"
    TYPE_ANSWER = "answer"
    TYPE_TRICKLE = "trickle"
    TYPE_ERROR = "error"

    # Field names
    KEY_TYPE = "type"
    KEY_DEVICE_ID = "device_id"
    KEY_SESSION_ID = "session_id"
    KEY_MSG = "msg"
    KEY_ERROR_CODE = "error_code"
    KEY_TIMESTAMP = "timestamp"
    KEY_CONNECT_TO = "connect_to"
