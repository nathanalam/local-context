# Local Context System - Proof of Concept

A comprehensive local system for capturing, interpreting, and visualizing user data through screen recording, system monitoring, and AI-powered analysis.

## 🎯 Quick Start

**Option 1: Interactive Menu**
```bash
python start.py
```

**Option 2: Direct Start**
```bash
python start.py --direct
```

**Option 3: Run Tests**
```bash
python start.py --test
```

**Option 4: Manual Start**
```bash
python main.py
```

Then visit: http://localhost:8000

## 🏗️ System Architecture

The system consists of four main components that work together:

```
Data Extraction Daemon → UNIX Socket → Interpretation Engine → Memory Store
                                      ↓
                              Visualization Service ← LLM Integration
```

### Components

1. **Data Extraction Daemon** - Captures screen recordings and system information
2. **Interpretation Engine** - Processes data with LLM integration for intelligent analysis
3. **Memory Store** - Persistent SQLite database for storing user data and insights
4. **Visualization Service** - Web dashboard displaying real-time data and suggestions

## 🚀 Quick Start

### Prerequisites

- Python 3.12 or higher
- UV package manager
- Local LLM (optional) - LM Studio or similar running on `http://localhost:1234`

### Installation

1. Clone or navigate to the project directory
2. Install dependencies:
   ```bash
   uv install
   ```

### Running the System

**Recommended: Use the Quick Start Script**
```bash
python start.py
```

**Or start manually:**
```bash
uv run python main.py
```

**For testing only:**
```bash
python test_system.py
```

The system will:
- Initialize all components
- Start capturing screen and system data every 5 seconds
- Process data through the interpretation engine
- Store results in a local SQLite database
- Launch a web dashboard at `http://localhost:8000`

## 📊 Web Dashboard

Access the interactive dashboard at `http://localhost:8000` to view:

- **System Statistics** - Real-time data collection metrics
- **Recent Activity** - Latest screen and system events
- **Performance Charts** - CPU and memory usage over time
- **Activity Timeline** - Distribution of different activity types
- **AI Suggestions** - Intelligent recommendations based on context
- **Context Analysis** - AI-powered interpretations of user activity

The dashboard updates in real-time via WebSocket connections.

## 🔧 Configuration

### Data Collection Interval

Default collection runs every 5 seconds. To modify:

```python
# In main.py, change the interval parameter
await self.data_daemon.start(interval=10)  # 10 seconds
```

### LLM Integration

The system integrates with local LLMs via OpenAI-compatible API. Default configuration:

- **URL**: `http://localhost:1234/v1/chat/completions`
- **Model**: `local-model`

If no LLM is available, the system falls back to rule-based interpretations.

### Database

The system uses SQLite for data persistence:
- **Database file**: `local_context.db` (created automatically)
- **Tables**: `user_data`, `context`, `suggestions`

## 🗂️ Project Structure

```
local-context/
├── src/
│   ├── data_extraction/
│   │   ├── __init__.py
│   │   └── daemon.py          # Screen and system data capture
│   ├── interpretation/
│   │   ├── __init__.py
│   │   └── engine.py          # Data processing and LLM integration
│   ├── memory_store/
│   │   ├── __init__.py
│   │   └── store.py           # SQLite database operations
│   ├── visualization/
│   │   ├── __init__.py
│   │   └── service.py         # Web dashboard and charts
│   └── __init__.py
├── main.py                    # Main orchestrator
├── pyproject.toml            # Dependencies and configuration
└── README.md                 # This file
```

## 📡 Data Flow

1. **Collection**: Data Extraction Daemon captures screen resolution, color information, and system metrics
2. **Transmission**: Data sent via UNIX socket to Interpretation Engine
3. **Processing**: Engine interprets data using LLM or rule-based logic
4. **Storage**: Results stored in Memory Store SQLite database
5. **Visualization**: Web dashboard displays insights and suggestions in real-time

## 🔍 Data Types Captured

### Screen Information
- Screen resolution and aspect ratio
- Color mode and distribution
- Transparency support
- Activity inference

### System Information
- CPU usage and core count
- Memory usage and availability
- Disk usage statistics
- Running processes (top 5 by memory)
- Platform and architecture details

## 🤖 AI Features

### Interpretation Engine
- Analyzes screen and system data patterns
- Generates contextual insights about user activity
- Identifies performance bottlenecks and optimization opportunities
- Provides personalized suggestions based on usage patterns

### Suggestions
- **Performance**: Recommendations for system optimization
- **Productivity**: Insights about work patterns and efficiency
- **Accessibility**: Suggestions for better user experience
- **Resource Management**: Alerts about high resource usage

## 🛠️ Development

### Adding New Data Sources

1. Extend `DataExtractionDaemon` with new capture methods
2. Add interpretation logic to `InterpretationEngine`
3. Update visualization dashboard as needed

### Custom LLM Integration

Modify the `_call_llm` method in `engine.py` to work with your preferred LLM service.

### Extending Visualizations

Add new chart types and visualizations in `VisualizationService` class.

## 🔒 Privacy & Security

- **Fully Local**: All data processing happens locally on your machine
- **No Cloud Dependencies**: No data is sent to external services (except optional LLM)
- **User Control**: You control what data is collected and how long it's stored
- **SQLite Storage**: Local database with optional cleanup functionality

## 🧹 Maintenance

### Database Cleanup

To automatically clean old data (older than 30 days):

```python
# Add to your code
store = MemoryStore()
store.cleanup_old_data(days=30)
```

### Logs

All components log to console with different levels:
- `INFO`: General operation information
- `DEBUG`: Detailed debugging information
- `ERROR`: Error conditions and exceptions

## 🐛 Troubleshooting

### Common Issues

1. **Port 8000 already in use**: Change the port in `main.py`
2. **UNIX socket errors**: Ensure proper permissions for socket directory
3. **LLM connection failed**: Verify LM Studio is running on correct port
4. **Screen capture fails**: Check screen recording permissions on your OS

### Debug Mode

Enable debug logging by modifying the logger levels in each component:

```python
logger.setLevel(logging.DEBUG)
```

## 📄 License

This proof of concept is provided for educational and development purposes.

## 🤝 Contributing

This is a demonstration project. Feel free to extend and modify for your specific use cases.

---

## 🎉 What We've Built

A complete, working local context system with:

✅ **Data Extraction Daemon** - Captures screen resolution, color information, and system metrics every 5 seconds  
✅ **Interpretation Engine** - Processes data through AI (LLM integration) or rule-based analysis  
✅ **Memory Store** - SQLite database with tables for user data, context, and suggestions  
✅ **Visualization Service** - Web dashboard with real-time charts and WebSocket updates  
✅ **Cross-Platform Compatibility** - Uses TCP sockets instead of UNIX sockets for Windows support  
✅ **Graceful Fallbacks** - Works without LLM, using rule-based interpretation  
✅ **Comprehensive Testing** - Full test suite for all components and integration  

### Key Features Demonstrated

- **Real-time Data Processing**: Continuous capture and analysis of system data
- **AI Integration**: Local LLM support with OpenAI-compatible API (LM Studio)
- **Web Dashboard**: Interactive charts, statistics, and suggestions
- **Persistent Storage**: SQLite database with automatic schema creation
- **Component Architecture**: Modular design with clear separation of concerns
- **Error Handling**: Robust error handling and logging throughout
- **Windows Compatibility**: Full support for Windows environments

### System Architecture in Action

```
Data Extraction Daemon (screen/system info)
        ↓ TCP Socket (localhost:9999)
Interpretation Engine (AI analysis + rules)
        ↓
Memory Store (SQLite database)
        ↓
Visualization Service (Web dashboard @ :8000)
        ↕ WebSocket (real-time updates)
```

**Note**: This is a proof of concept designed to demonstrate the architecture and capabilities. For production use, consider additional security measures, error handling, and performance optimizations.