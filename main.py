import asyncio
import logging
import argparse
import sys
from app.core.config import Config
from app.server import SignalingServer

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        stream=sys.stdout
    )

async def main():
    parser = argparse.ArgumentParser(description="iCam Signaling Server")
    parser.add_argument("--config", default=".conf", help="Path to config file")
    parser.add_argument("--host", help="Override signaling host")
    parser.add_argument("--port", type=int, help="Override signaling port")
    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger("main")

    config = Config(args.config)
    if not config.load():
        logger.error("Failed to load configuration. Exiting.")
        sys.exit(1)

    if args.host:
        config.signaling_host = args.host
    if args.port:
        config.signaling_port = args.port

    server = SignalingServer(config)
    try:
        await server.run()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
