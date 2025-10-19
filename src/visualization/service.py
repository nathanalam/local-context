import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from pathlib import Path

from ..memory_store.store import MemoryStore


class VisualizationService:
    """
    Visualization Service that provides web-based dashboard for displaying
    user data, insights, and suggestions.
    """

    def __init__(self, memory_store: Optional[MemoryStore] = None, port: int = 8000):
        self.memory_store = memory_store or MemoryStore()
        self.port = port
        self.app = FastAPI(title="Local Context Visualization")
        self.logger = self._setup_logger()
        self.active_connections: List[WebSocket] = []
        self._setup_routes()
        self._setup_static_files()

    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger("VisualizationService")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def _setup_routes(self):
        """Setup FastAPI routes."""

        @self.app.get("/", response_class=HTMLResponse)
        async def get_dashboard():
            """Serve the main dashboard HTML."""
            return self._get_dashboard_html()

        @self.app.get("/api/data/recent")
        async def get_recent_data(limit: int = 10, data_type: Optional[str] = None):
            """Get recent user data."""
            return self.memory_store.get_recent_user_data(
                limit=limit, data_type=data_type
            )

        @self.app.get("/api/context/{session_id}")
        async def get_context(session_id: str):
            """Get context for a specific session."""
            return self.memory_store.get_context_by_session(session_id)

        @self.app.get("/api/suggestions/{context_id}")
        async def get_suggestions(context_id: int):
            """Get suggestions for a specific context."""
            return self.memory_store.get_suggestions_for_context(context_id)

        @self.app.get("/api/statistics")
        async def get_statistics():
            """Get system statistics."""
            return self.memory_store.get_statistics()

        @self.app.get("/api/charts/system-performance")
        async def get_system_performance_chart():
            """Generate system performance chart."""
            return self._generate_system_performance_chart()

        @self.app.get("/api/charts/activity-timeline")
        async def get_activity_timeline_chart():
            """Generate activity timeline chart."""
            return self._generate_activity_timeline_chart()

        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket endpoint for real-time updates."""
            await self._handle_websocket(websocket)

    def _setup_static_files(self):
        """Setup static file serving."""
        static_dir = Path(__file__).parent / "static"
        static_dir.mkdir(exist_ok=True)

        # Create CSS and JS directories
        (static_dir / "css").mkdir(exist_ok=True)
        (static_dir / "js").mkdir(exist_ok=True)

    def _get_dashboard_html(self) -> str:
        """Generate the main dashboard HTML."""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Local Context Dashboard</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .dashboard {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
        }
        .card {
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .card h3 {
            margin-top: 0;
            color: #333;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
            margin-top: 10px;
        }
        .stat-item {
            text-align: center;
            padding: 10px;
            background: #f8f9fa;
            border-radius: 5px;
        }
        .stat-value {
            font-size: 24px;
            font-weight: bold;
            color: #667eea;
        }
        .stat-label {
            font-size: 12px;
            color: #666;
        }
        .suggestion {
            padding: 10px;
            margin: 5px 0;
            background: #e8f4fd;
            border-left: 4px solid #2196F3;
            border-radius: 3px;
        }
        .suggestion.high {
            border-left-color: #f44336;
            background: #ffebee;
        }
        .suggestion.medium {
            border-left-color: #ff9800;
            background: #fff3e0;
        }
        .chart-container {
            margin-top: 20px;
            text-align: center;
        }
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .status-indicator.active {
            background-color: #4CAF50;
        }
        .status-indicator.inactive {
            background-color: #f44336;
        }
        .refresh-btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            margin: 5px;
        }
        .refresh-btn:hover {
            background: #5a6fd8;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>Local Context Dashboard</h1>
        <p>Real-time monitoring and insights for your local system</p>
        <div>
            <span class="status-indicator" id="status-indicator"></span>
            <span id="status-text">Connecting...</span>
            <button class="refresh-btn" onclick="refreshData()">Refresh Data</button>
        </div>
    </div>

    <div class="dashboard">
        <div class="card">
            <h3>System Statistics</h3>
            <div class="stats-grid" id="stats-grid">
                Loading...
            </div>
        </div>

        <div class="card">
            <h3>Recent Activity</h3>
            <div id="recent-activity">
                Loading...
            </div>
        </div>

        <div class="card">
            <h3>System Performance</h3>
            <div class="chart-container">
                <img id="performance-chart" src="/api/charts/system-performance" alt="Performance Chart" />
            </div>
        </div>

        <div class="card">
            <h3>Activity Timeline</h3>
            <div class="chart-container">
                <img id="timeline-chart" src="/api/charts/activity-timeline" alt="Timeline Chart" />
            </div>
        </div>

        <div class="card">
            <h3>Latest Suggestions</h3>
            <div id="suggestions">
                Loading...
            </div>
        </div>

        <div class="card">
            <h3>Context Analysis</h3>
            <div id="context-analysis">
                Loading...
            </div>
        </div>
    </div>

    <script>
        let ws;

        function connectWebSocket() {
            ws = new WebSocket('ws://localhost:8000/ws');

            ws.onopen = function() {
                document.getElementById('status-indicator').className = 'status-indicator active';
                document.getElementById('status-text').textContent = 'Connected';
                console.log('WebSocket connected');
            };

            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                handleRealtimeUpdate(data);
            };

            ws.onclose = function() {
                document.getElementById('status-indicator').className = 'status-indicator inactive';
                document.getElementById('status-text').textContent = 'Disconnected';
                console.log('WebSocket disconnected');
                // Try to reconnect after 3 seconds
                setTimeout(connectWebSocket, 3000);
            };

            ws.onerror = function(error) {
                console.error('WebSocket error:', error);
            };
        }

        function handleRealtimeUpdate(data) {
            console.log('Received update:', data);
            refreshData();
        }

        async function refreshData() {
            try {
                // Load statistics
                const statsResponse = await fetch('/api/statistics');
                const stats = await statsResponse.json();
                updateStatistics(stats);

                // Load recent activity
                const recentResponse = await fetch('/api/data/recent?limit=5');
                const recent = await recentResponse.json();
                updateRecentActivity(recent);

                // Load suggestions
                await updateSuggestions();

                // Update charts
                document.getElementById('performance-chart').src = '/api/charts/system-performance?' + new Date().getTime();
                document.getElementById('timeline-chart').src = '/api/charts/activity-timeline?' + new Date().getTime();

            } catch (error) {
                console.error('Error refreshing data:', error);
            }
        }

        function updateStatistics(stats) {
            const grid = document.getElementById('stats-grid');
            grid.innerHTML = `
                <div class="stat-item">
                    <div class="stat-value">${stats.total_user_data || 0}</div>
                    <div class="stat-label">Data Points</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">${stats.total_contexts || 0}</div>
                    <div class="stat-label">Contexts</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">${stats.total_suggestions || 0}</div>
                    <div class="stat-label">Suggestions</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">${Object.keys(stats.user_data_counts || {}).length}</div>
                    <div class="stat-label">Data Types</div>
                </div>
            `;
        }

        function updateRecentActivity(recent) {
            const container = document.getElementById('recent-activity');
            if (recent.length === 0) {
                container.innerHTML = '<p>No recent activity</p>';
                return;
            }

            container.innerHTML = recent.map(item => `
                <div style="padding: 8px; border-bottom: 1px solid #eee;">
                    <strong>${item.type}</strong>
                    <div style="font-size: 12px; color: #666;">
                        ${new Date(item.created_at).toLocaleString()}
                    </div>
                </div>
            `).join('');
        }

        async function updateSuggestions() {
            const container = document.getElementById('suggestions');
            try {
                // Get recent contexts first
                const recentResponse = await fetch('/api/data/recent?limit=1');
                const recent = await recentResponse.json();

                if (recent.length === 0) {
                    container.innerHTML = '<p>No suggestions available</p>';
                    return;
                }

                // This is a simplified approach - in a real implementation,
                // you'd track session IDs and get suggestions for recent contexts
                container.innerHTML = `
                    <div class="suggestion medium">
                        <strong>System Monitoring</strong><br>
                        Your system is being monitored. Check performance charts for insights.
                    </div>
                    <div class="suggestion low">
                        <strong>Data Collection</strong><br>
                        Continue collecting data to get more personalized suggestions.
                    </div>
                `;
            } catch (error) {
                container.innerHTML = '<p>Error loading suggestions</p>';
            }
        }

        // Initialize
        connectWebSocket();
        refreshData();

        // Auto-refresh every 30 seconds
        setInterval(refreshData, 30000);
    </script>
</body>
</html>
        """

    async def _handle_websocket(self, websocket: WebSocket):
        """Handle WebSocket connections for real-time updates."""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.logger.info("WebSocket client connected")

        try:
            while True:
                # Keep connection alive and handle any incoming messages
                await websocket.receive_text()
        except WebSocketDisconnect:
            self.active_connections.remove(websocket)
            self.logger.info("WebSocket client disconnected")

    async def broadcast_update(self, data: Dict[str, Any]):
        """Broadcast updates to all connected WebSocket clients."""
        if self.active_connections:
            message = json.dumps(data)
            for connection in self.active_connections:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    self.logger.error(f"Error sending WebSocket message: {e}")

    def _generate_system_performance_chart(self) -> Dict[str, Any]:
        """Generate system performance chart."""
        try:
            # Get recent system data
            recent_data = self.memory_store.get_recent_user_data(
                limit=20, data_type="system_info"
            )

            if not recent_data:
                return {"error": "No system data available"}

            # Extract performance metrics
            timestamps = []
            cpu_usage = []
            memory_usage = []

            for item in recent_data:
                try:
                    data = item.get("data", {})
                    timestamps.append(item.get("created_at"))
                    cpu_usage.append(data.get("cpu_percent", 0))
                    memory_usage.append(data.get("memory", {}).get("percent", 0))
                except Exception:
                    continue

            if not timestamps:
                return {"error": "No valid performance data"}

            # Create chart
            plt.figure(figsize=(10, 6))
            plt.plot(timestamps, cpu_usage, label="CPU Usage (%)", marker="o")
            plt.plot(timestamps, memory_usage, label="Memory Usage (%)", marker="s")

            plt.title("System Performance Over Time")
            plt.xlabel("Time")
            plt.ylabel("Usage (%)")
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()

            # Save chart to base64
            import base64
            from io import BytesIO

            buffer = BytesIO()
            plt.savefig(buffer, format="png", dpi=100)
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close()

            return {"image": image_base64, "format": "base64"}

        except Exception as e:
            self.logger.error(f"Error generating performance chart: {e}")
            return {"error": str(e)}

    def _generate_activity_timeline_chart(self) -> Dict[str, Any]:
        """Generate activity timeline chart."""
        try:
            # Get recent data of all types
            recent_data = self.memory_store.get_recent_user_data(limit=50)

            if not recent_data:
                return {"error": "No activity data available"}

            # Count activities by type and time
            activity_counts = {}
            for item in recent_data:
                data_type = item.get("type", "unknown")
                if data_type not in activity_counts:
                    activity_counts[data_type] = 0
                activity_counts[data_type] += 1

            # Create pie chart
            plt.figure(figsize=(8, 8))
            colors = plt.cm.Set3(range(len(activity_counts)))
            plt.pie(
                activity_counts.values(),
                labels=activity_counts.keys(),
                autopct="%1.1f%%",
                colors=colors,
                startangle=90,
            )
            plt.title("Activity Distribution by Type")
            plt.axis("equal")

            # Save chart to base64
            import base64
            from io import BytesIO

            buffer = BytesIO()
            plt.savefig(buffer, format="png", dpi=100)
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close()

            return {"image": image_base64, "format": "base64"}

        except Exception as e:
            self.logger.error(f"Error generating timeline chart: {e}")
            return {"error": str(e)}

    async def start(self):
        """Start the visualization service."""
        self.logger.info(f"Starting Visualization Service on port {self.port}")

        config = uvicorn.Config(
            app=self.app, host="0.0.0.0", port=self.port, log_level="info"
        )
        server = uvicorn.Server(config)

        await server.serve()

    async def update_visualization(self, new_data: Dict[str, Any]):
        """Update visualization with new data."""
        await self.broadcast_update(
            {
                "type": "data_update",
                "data": new_data,
                "timestamp": datetime.now().isoformat(),
            }
        )


async def main():
    """Main entry point for the visualization service."""
    service = VisualizationService()

    try:
        await service.start()
    except KeyboardInterrupt:
        print("Visualization service stopped")


if __name__ == "__main__":
    asyncio.run(main())
