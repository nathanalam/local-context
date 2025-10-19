import asyncio
import logging
import signal
import sys
import os
from pathlib import Path

# Add src to path so we can import our modules
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.data_extraction.daemon import DataExtractionDaemon
from src.interpretation.engine import InterpretationEngine
from src.memory_store.store import MemoryStore
from src.visualization.service import VisualizationService


class LocalContextOrchestrator:
    """
    Main orchestrator that manages all components of the local context system.
    Coordinates the data flow between extraction, interpretation, storage, and visualization.
    """

    def __init__(self):
        self.logger = self._setup_logger()
        self.memory_store = MemoryStore()
        self.data_daemon = None
        self.interpretation_engine = None
        self.visualization_service = None
        self.running = False
        self.tasks = []

    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger("LocalContextOrchestrator")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    async def initialize_components(self):
        """Initialize all system components."""
        self.logger.info("Initializing Local Context System components...")

        # Initialize components with TCP socket configuration
        self.data_daemon = DataExtractionDaemon(host="localhost", port=9999)
        self.interpretation_engine = InterpretationEngine(
            host="localhost",
            port=9999,
            memory_store=self.memory_store,
        )
        self.visualization_service = VisualizationService(
            memory_store=self.memory_store, port=8000
        )

        self.logger.info("All components initialized successfully")

    async def start_components(self):
        """Start all system components."""
        self.logger.info("Starting Local Context System...")

        # Start interpretation engine first (it needs to be ready to receive data)
        self.tasks.append(
            asyncio.create_task(
                self._run_component_with_error_handling(
                    self.interpretation_engine.start, "Interpretation Engine"
                )
            )
        )

        # Small delay to ensure socket server is ready
        await asyncio.sleep(1)

        # Start data extraction daemon
        self.tasks.append(
            asyncio.create_task(
                self._run_component_with_error_handling(
                    self.data_daemon.start, "Data Extraction Daemon"
                )
            )
        )

        # Start visualization service
        self.tasks.append(
            asyncio.create_task(
                self._run_component_with_error_handling(
                    self.visualization_service.start, "Visualization Service"
                )
            )
        )

        self.running = True
        self.logger.info("All components started successfully")
        self.logger.info("Dashboard available at: http://localhost:8000")

    async def _run_component_with_error_handling(self, component_func, component_name):
        """Run a component with error handling and logging."""
        try:
            self.logger.info(f"Starting {component_name}...")
            await component_func()
        except Exception as e:
            self.logger.error(f"Error in {component_name}: {e}")
            # Don't stop the entire system if one component fails
            # Just log the error and continue
            await asyncio.sleep(5)  # Wait before potentially retrying

    async def stop_components(self):
        """Stop all system components."""
        self.logger.info("Stopping Local Context System...")

        self.running = False

        # Stop individual components
        if self.data_daemon:
            self.data_daemon.stop()
        if self.interpretation_engine:
            self.interpretation_engine.stop()

        # Cancel all tasks
        for task in self.tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        self.logger.info("All components stopped")

    async def run(self):
        """Main run loop for the orchestrator."""
        try:
            await self.initialize_components()
            await self.start_components()

            # Keep the orchestrator running
            while self.running:
                await asyncio.sleep(1)

        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        except Exception as e:
            self.logger.error(f"Unexpected error in orchestrator: {e}")
        finally:
            await self.stop_components()

    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""

        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, shutting down...")
            self.running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """Main entry point for the Local Context System."""
    print("=" * 60)
    print("Local Context System - Proof of Concept")
    print("=" * 60)
    print()
    print("This system consists of:")
    print("1. Data Extraction Daemon - Captures screen and system info")
    print("2. Interpretation Engine - Processes data with LLM integration")
    print("3. Memory Store - Persistent data storage")
    print("4. Visualization Service - Web dashboard at http://localhost:8000")
    print()
    print("Starting all components...")
    print("-" * 60)

    orchestrator = LocalContextOrchestrator()
    orchestrator.setup_signal_handlers()

    try:
        await orchestrator.run()
    except KeyboardInterrupt:
        print("\nShutdown requested by user")
    except Exception as e:
        print(f"\nFatal error: {e}")
        return 1

    print("Local Context System stopped")
    return 0


if __name__ == "__main__":
    # Run the main async function
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
