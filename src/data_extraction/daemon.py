import asyncio
import json
import socket
import time
import psutil
import platform
from PIL import ImageGrab
from datetime import datetime
from typing import Dict, Any, Optional
import logging
import os


class DataExtractionDaemon:
    """
    Data Extraction Daemon that captures screen recordings and system information,
    then transmits data to a UNIX socket.
    """

    def __init__(self, host: str = "localhost", port: int = 9999):
        self.host = host
        self.port = port
        self.running = False
        self.logger = self._setup_logger()

    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger("DataExtractionDaemon")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def capture_screen_info(self) -> Dict[str, Any]:
        """Capture screen recording information."""
        try:
            # Capture screenshot
            screenshot = ImageGrab.grab()
            width, height = screenshot.size

            # Get screen resolution and color info
            screen_info = {
                "timestamp": datetime.now().isoformat(),
                "type": "screen_info",
                "data": {
                    "resolution": {"width": width, "height": height},
                    "color_mode": screenshot.mode,
                    "has_transparency": screenshot.mode in ("RGBA", "LA"),
                },
            }

            # Calculate a simple histogram for color distribution
            if screenshot.mode == "RGB":
                histogram = screenshot.histogram()
                screen_info["data"]["color_distribution"] = {
                    "red_mean": sum(histogram[0:256]) / 256,
                    "green_mean": sum(histogram[256:512]) / 256,
                    "blue_mean": sum(histogram[512:768]) / 256,
                }

            return screen_info

        except Exception as e:
            self.logger.error(f"Error capturing screen info: {e}")
            return {"error": str(e), "type": "screen_info"}

    def capture_system_info(self) -> Dict[str, Any]:
        """Capture system information."""
        try:
            system_info = {
                "timestamp": datetime.now().isoformat(),
                "type": "system_info",
                "data": {
                    "platform": platform.system(),
                    "platform_release": platform.release(),
                    "platform_version": platform.version(),
                    "architecture": platform.machine(),
                    "hostname": platform.node(),
                    "processor": platform.processor(),
                    "cpu_count": psutil.cpu_count(),
                    "cpu_percent": psutil.cpu_percent(interval=1),
                    "memory": {
                        "total": psutil.virtual_memory().total,
                        "available": psutil.virtual_memory().available,
                        "percent": psutil.virtual_memory().percent,
                        "used": psutil.virtual_memory().used,
                        "free": psutil.virtual_memory().free,
                    },
                    "disk": {
                        "total": psutil.disk_usage("/").total
                        if platform.system() != "Windows"
                        else psutil.disk_usage("C:").total,
                        "used": psutil.disk_usage("/").used
                        if platform.system() != "Windows"
                        else psutil.disk_usage("C:").used,
                        "free": psutil.disk_usage("/").free
                        if platform.system() != "Windows"
                        else psutil.disk_usage("C:").free,
                        "percent": psutil.disk_usage("/").percent
                        if platform.system() != "Windows"
                        else psutil.disk_usage("C:").percent,
                    },
                },
            }

            # Get running processes (top 5 by memory)
            processes = []
            for proc in psutil.process_iter(["pid", "name", "memory_percent"]):
                try:
                    processes.append(proc.info)
                except (
                    psutil.NoSuchProcess,
                    psutil.AccessDenied,
                    psutil.ZombieProcess,
                ):
                    pass

            processes.sort(key=lambda x: x["memory_percent"], reverse=True)
            system_info["data"]["top_processes"] = processes[:5]

            return system_info

        except Exception as e:
            self.logger.error(f"Error capturing system info: {e}")
            return {"error": str(e), "type": "system_info"}

    async def send_to_socket(self, data: Dict[str, Any]) -> bool:
        """Send data to TCP socket."""
        try:
            # Create a TCP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            # Connect to the socket
            sock.connect((self.host, self.port))

            # Send data as JSON
            message = json.dumps(data) + "\n"
            sock.send(message.encode("utf-8"))

            sock.close()
            self.logger.debug(f"Data sent to socket: {data['type']}")
            return True

        except Exception as e:
            self.logger.error(f"Error sending to socket: {e}")
            return False

    async def run_collection_cycle(self):
        """Run one collection cycle."""
        # Capture screen info
        screen_data = self.capture_screen_info()
        await self.send_to_socket(screen_data)

        # Capture system info
        system_data = self.capture_system_info()
        await self.send_to_socket(system_data)

        self.logger.info("Collection cycle completed")

    async def start(self, interval: int = 5):
        """Start the data extraction daemon."""
        self.running = True
        self.logger.info(f"Starting Data Extraction Daemon with {interval}s interval")

        while self.running:
            try:
                await self.run_collection_cycle()
                await asyncio.sleep(interval)
            except KeyboardInterrupt:
                self.logger.info("Received interrupt signal, stopping...")
                self.running = False
            except Exception as e:
                self.logger.error(f"Error in collection cycle: {e}")
                await asyncio.sleep(interval)

    def stop(self):
        """Stop the data extraction daemon."""
        self.running = False
        self.logger.info("Data Extraction Daemon stopped")


async def main():
    """Main entry point for the daemon."""
    daemon = DataExtractionDaemon()

    try:
        await daemon.start(interval=5)  # Collect data every 5 seconds
    except KeyboardInterrupt:
        daemon.stop()


if __name__ == "__main__":
    asyncio.run(main())
