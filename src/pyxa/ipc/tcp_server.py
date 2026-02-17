import asyncio
import json
import logging
import threading
from typing import Set

logger = logging.getLogger("AvatarBridge")

class AvatarBridge:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(AvatarBridge, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        self.clients: Set[asyncio.StreamWriter] = set()
        self.loop = None
        self.server = None
        self.port = 5556
        self._initialized = True
        logger.info("[AvatarBridge] Initialized.")

    async def start_server(self):
        """Starts the TCP Server in the running asyncio loop."""
        self.loop = asyncio.get_running_loop()
        self.server = await asyncio.start_server(
            self.handle_client, '127.0.0.1', self.port
        )
        addr = self.server.sockets[0].getsockname()
        logger.info(f'[AvatarBridge] Serving on {addr}')
        
        async with self.server:
            await self.server.serve_forever()

    async def handle_client(self, reader, writer):
        """Handles a new Godot connection."""
        addr = writer.get_extra_info('peername')
        logger.info(f"[AvatarBridge] New connection from {addr}")
        self.clients.add(writer)

        try:
            while True:
                # We expect Godot to listen mostly, but if it sends data (e.g. status), read it here
                data = await reader.read(1024)
                if not data:
                    break
                # Process received data if needed
                pass
        except Exception as e:
            logger.error(f"[AvatarBridge] Connection Error: {e}")
        finally:
            logger.info(f"[AvatarBridge] Closing connection from {addr}")
            self.clients.remove(writer)
            writer.close()
            await writer.wait_closed()

    def broadcast(self, message: dict):
        """
        Thread-safe broadcast method. 
        Can be called from API (async) or AgentLoop (thread).
        """
        if not self.loop:
            logger.warning("[AvatarBridge] Loop not ready. Dropping message.")
            return

        # Prepare payload
        payload = json.dumps(message) + "\n" # Line delimited JSON
        
        # Schedule sending in the event loop
        asyncio.run_coroutine_threadsafe(self._broadcast_async(payload), self.loop)

    async def _broadcast_async(self, payload: str):
        """Internal async broadcast."""
        to_remove = set()
        encoded = payload.encode('utf-8')
        
        for writer in self.clients:
            try:
                writer.write(encoded)
                await writer.drain()
            except Exception as e:
                logger.error(f"[AvatarBridge] Write failed: {e}")
                to_remove.add(writer)
        
        for writer in to_remove:
            self.clients.remove(writer)
            writer.close()

# Global Singleton Accessor
bridge = AvatarBridge()
