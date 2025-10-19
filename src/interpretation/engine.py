import asyncio
import json
import socket
import logging
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import requests
import uuid

from ..memory_store.store import MemoryStore


@dataclass
class InterpretationResult:
    """Result of data interpretation."""

    session_id: str
    context_type: str
    context_data: Dict[str, Any]
    confidence_score: float
    timestamp: str


class InterpretationEngine:
    """
    Interpretation Engine that processes data from UNIX socket,
    interprets it using LLM, and stores results in memory store.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 9999,
        llm_url: str = "http://localhost:1234/v1/chat/completions",
        memory_store: Optional[MemoryStore] = None,
    ):
        self.host = host
        self.port = port
        self.llm_url = llm_url
        self.memory_store = memory_store or MemoryStore()
        self.running = False
        self.session_id = str(uuid.uuid4())
        self.logger = self._setup_logger()

    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger("InterpretationEngine")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    async def create_tcp_socket_server(self):
        """Create and manage TCP socket server."""
        # Create TCP socket server
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((self.host, self.port))
        server_socket.listen(5)
        server_socket.setblocking(False)

        self.logger.info(f"TCP socket server listening on {self.host}:{self.port}")

        loop = asyncio.get_event_loop()

        while self.running:
            try:
                client_socket, addr = await loop.sock_accept(server_socket)
                self.logger.debug(f"Client connected from {addr}")
                loop.create_task(self.handle_client(client_socket))
            except Exception as e:
                if self.running:
                    self.logger.error(f"Error accepting connection: {e}")
                await asyncio.sleep(0.1)

        server_socket.close()
        self.logger.info("TCP socket server stopped")

    async def handle_client(self, client_socket):
        """Handle individual client connections."""
        loop = asyncio.get_event_loop()

        try:
            while self.running:
                try:
                    data = await loop.sock_recv(client_socket, 4096)
                    if not data:
                        break

                    # Process each line separately
                    lines = data.decode("utf-8").strip().split("\n")
                    for line in lines:
                        if line.strip():
                            await self.process_data_line(line)

                except Exception as e:
                    self.logger.error(f"Error handling client data: {e}")
                    break

        finally:
            client_socket.close()

    async def process_data_line(self, line: str):
        """Process a single line of data from the socket."""
        try:
            data = json.loads(line)
            await self.interpret_and_store(data)
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON received: {e}")
        except Exception as e:
            self.logger.error(f"Error processing data line: {e}")

    async def interpret_and_store(self, data: Dict[str, Any]) -> InterpretationResult:
        """Interpret incoming data and store the results."""
        try:
            # Store raw data first
            self.memory_store.store_user_data(data)

            # Interpret the data
            interpretation = await self.interpret_data(data)

            # Store interpretation in memory store
            context_id = self.memory_store.store_context(
                session_id=self.session_id,
                context_type=interpretation.context_type,
                context_data=interpretation.context_data,
                confidence_score=interpretation.confidence_score,
            )

            self.logger.info(f"Stored interpretation with context_id: {context_id}")
            return interpretation

        except Exception as e:
            self.logger.error(f"Error interpreting and storing data: {e}")
            # Return a fallback interpretation
            return InterpretationResult(
                session_id=self.session_id,
                context_type="error",
                context_data={"error": str(e), "original_data": data},
                confidence_score=0.0,
                timestamp=datetime.now().isoformat(),
            )

    async def interpret_data(self, data: Dict[str, Any]) -> InterpretationResult:
        """Interpret data using LLM or rule-based logic."""
        data_type = data.get("type", "unknown")

        if data_type == "screen_info":
            return await self.interpret_screen_info(data)
        elif data_type == "system_info":
            return await self.interpret_system_info(data)
        else:
            return await self.interpret_generic_data(data)

    async def interpret_screen_info(self, data: Dict[str, Any]) -> InterpretationResult:
        """Interpret screen information."""
        try:
            screen_data = data.get("data", {})

            # Create interpretation prompt for LLM
            prompt = self._create_screen_interpretation_prompt(screen_data)

            # Try to get LLM interpretation
            llm_response = await self._call_llm(prompt)

            if llm_response:
                interpretation_data = {
                    "screen_analysis": llm_response,
                    "screen_data": screen_data,
                    "interpretation_type": "screen_activity",
                }
                confidence_score = 0.8
            else:
                # Fallback to rule-based interpretation
                interpretation_data = self._rule_based_screen_interpretation(
                    screen_data
                )
                confidence_score = 0.6

            return InterpretationResult(
                session_id=self.session_id,
                context_type="screen_analysis",
                context_data=interpretation_data,
                confidence_score=confidence_score,
                timestamp=datetime.now().isoformat(),
            )

        except Exception as e:
            self.logger.error(f"Error interpreting screen info: {e}")
            return InterpretationResult(
                session_id=self.session_id,
                context_type="screen_analysis_error",
                context_data={"error": str(e), "screen_data": data},
                confidence_score=0.0,
                timestamp=datetime.now().isoformat(),
            )

    async def interpret_system_info(self, data: Dict[str, Any]) -> InterpretationResult:
        """Interpret system information."""
        try:
            system_data = data.get("data", {})

            # Create interpretation prompt for LLM
            prompt = self._create_system_interpretation_prompt(system_data)

            # Try to get LLM interpretation
            llm_response = await self._call_llm(prompt)

            if llm_response:
                interpretation_data = {
                    "system_analysis": llm_response,
                    "system_data": system_data,
                    "interpretation_type": "system_performance",
                }
                confidence_score = 0.8
            else:
                # Fallback to rule-based interpretation
                interpretation_data = self._rule_based_system_interpretation(
                    system_data
                )
                confidence_score = 0.7

            return InterpretationResult(
                session_id=self.session_id,
                context_type="system_analysis",
                context_data=interpretation_data,
                confidence_score=confidence_score,
                timestamp=datetime.now().isoformat(),
            )

        except Exception as e:
            self.logger.error(f"Error interpreting system info: {e}")
            return InterpretationResult(
                session_id=self.session_id,
                context_type="system_analysis_error",
                context_data={"error": str(e), "system_data": data},
                confidence_score=0.0,
                timestamp=datetime.now().isoformat(),
            )

    async def interpret_generic_data(
        self, data: Dict[str, Any]
    ) -> InterpretationResult:
        """Interpret generic/unknown data types."""
        try:
            prompt = f"""
            Analyze the following data and provide insights:

            Data: {json.dumps(data, indent=2)}

            Provide a brief analysis of what this data might represent and any notable patterns.
            """

            llm_response = await self._call_llm(prompt)

            interpretation_data = {
                "generic_analysis": llm_response or "Unable to analyze data",
                "original_data": data,
                "interpretation_type": "generic",
            }

            return InterpretationResult(
                session_id=self.session_id,
                context_type="generic_analysis",
                context_data=interpretation_data,
                confidence_score=0.5,
                timestamp=datetime.now().isoformat(),
            )

        except Exception as e:
            self.logger.error(f"Error interpreting generic data: {e}")
            return InterpretationResult(
                session_id=self.session_id,
                context_type="generic_analysis_error",
                context_data={"error": str(e), "data": data},
                confidence_score=0.0,
                timestamp=datetime.now().isoformat(),
            )

    def _create_screen_interpretation_prompt(self, screen_data: Dict[str, Any]) -> str:
        """Create a prompt for screen interpretation."""
        return f"""
        Analyze the following screen information and provide insights about the user's current activity:

        Screen Resolution: {screen_data.get("resolution", "Unknown")}
        Color Mode: {screen_data.get("color_mode", "Unknown")}
        Has Transparency: {screen_data.get("has_transparency", False)}
        Color Distribution: {screen_data.get("color_distribution", "Not available")}

        Based on this information, what might the user be doing? What kind of applications might be in use?
        Provide a brief, insightful analysis.
        """

    def _create_system_interpretation_prompt(self, system_data: Dict[str, Any]) -> str:
        """Create a prompt for system interpretation."""
        cpu_percent = system_data.get("cpu_percent", 0)
        memory = system_data.get("memory", {})
        top_processes = system_data.get("top_processes", [])

        return f"""
        Analyze the following system performance information:

        CPU Usage: {cpu_percent}%
        Memory Usage: {memory.get("percent", 0)}% ({memory.get("used", 0)} / {memory.get("total", 0)})
        Disk Usage: {system_data.get("disk", {}).get("percent", 0)}%

        Top Processes by Memory: {top_processes[:3]}

        What does this suggest about the user's current activities and system workload?
        Are there any performance concerns or notable patterns?
        Provide a concise analysis.
        """

    def _rule_based_screen_interpretation(
        self, screen_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback rule-based screen interpretation."""
        resolution = screen_data.get("resolution", {})
        width, height = resolution.get("width", 0), resolution.get("height", 0)

        # Simple rule-based analysis
        if width >= 1920 and height >= 1080:
            resolution_category = "high_resolution"
        elif width >= 1280 and height >= 720:
            resolution_category = "standard_resolution"
        else:
            resolution_category = "low_resolution"

        return {
            "analysis_type": "rule_based",
            "resolution_category": resolution_category,
            "color_mode": screen_data.get("color_mode"),
            "activity_inference": "Standard computing activity detected",
            "confidence_note": "Rule-based interpretation (lower confidence)",
        }

    def _rule_based_system_interpretation(
        self, system_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback rule-based system interpretation."""
        cpu_percent = system_data.get("cpu_percent", 0)
        memory_percent = system_data.get("memory", {}).get("percent", 0)

        # Performance assessment
        if cpu_percent > 80 or memory_percent > 80:
            performance_status = "high_load"
        elif cpu_percent > 50 or memory_percent > 50:
            performance_status = "moderate_load"
        else:
            performance_status = "low_load"

        return {
            "analysis_type": "rule_based",
            "performance_status": performance_status,
            "cpu_usage": f"{cpu_percent}%",
            "memory_usage": f"{memory_percent}%",
            "activity_inference": f"System under {performance_status.replace('_', ' ')}",
            "confidence_note": "Rule-based interpretation (moderate confidence)",
        }

    async def _call_llm(self, prompt: str) -> Optional[str]:
        """Call the local LLM for interpretation."""
        try:
            payload = {
                "model": "local-model",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an AI assistant that analyzes system data and provides concise, insightful interpretations. Keep responses brief and focused.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 200,
                "temperature": 0.3,
            }

            response = requests.post(self.llm_url, json=payload, timeout=5.0)

            if response.status_code == 200:
                result = response.json()
                return (
                    result.get("choices", [{}])[0].get("message", {}).get("content", "")
                )
            else:
                self.logger.warning(
                    f"LLM request failed with status {response.status_code}"
                )
                return None

        except Exception as e:
            self.logger.warning(f"Error calling LLM: {e}")
            return None

    async def start(self):
        """Start the interpretation engine."""
        self.running = True
        self.logger.info("Starting Interpretation Engine")

        try:
            await self.create_tcp_socket_server()
        except Exception as e:
            self.logger.error(f"Error in interpretation engine: {e}")
        finally:
            self.running = False
            self.logger.info("Interpretation Engine stopped")

    def stop(self):
        """Stop the interpretation engine."""
        self.running = False
        self.logger.info("Interpretation Engine stop requested")


async def main():
    """Main entry point for the interpretation engine."""
    engine = InterpretationEngine()

    try:
        await engine.start()
    except KeyboardInterrupt:
        engine.stop()


if __name__ == "__main__":
    import os

    asyncio.run(main())
