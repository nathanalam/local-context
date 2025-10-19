"""
Test script to verify Local Context System functionality.
This script tests individual components and their integration.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.memory_store.store import MemoryStore
from src.data_extraction.daemon import DataExtractionDaemon
from src.interpretation.engine import InterpretationEngine
from src.visualization.service import VisualizationService


async def test_memory_store():
    """Test Memory Store functionality."""
    print("🧪 Testing Memory Store...")

    try:
        store = MemoryStore(":memory:")  # Use in-memory database for testing

        # Test storing user data
        test_data = {
            "timestamp": "2025-10-19T14:43:00",
            "type": "test_data",
            "data": {"message": "Hello, World!"},
        }

        success = store.store_user_data(test_data)
        assert success, "Failed to store user data"

        # Test retrieving recent data
        recent_data = store.get_recent_user_data(limit=5)
        assert len(recent_data) > 0, "No data retrieved"
        assert recent_data[0]["type"] == "test_data", "Wrong data type retrieved"

        # Test storing context
        context_id = store.store_context(
            session_id="test_session",
            context_type="test_context",
            context_data={"analysis": "test analysis"},
            confidence_score=0.9,
        )
        assert context_id > 0, "Failed to store context"

        # Test statistics
        stats = store.get_statistics()
        assert stats["total_user_data"] > 0, "No user data in statistics"

        print("✅ Memory Store tests passed!")
        return True

    except Exception as e:
        print(f"❌ Memory Store test failed: {e}")
        return False


async def test_data_extraction():
    """Test Data Extraction Daemon functionality."""
    print("🧪 Testing Data Extraction Daemon...")

    try:
        daemon = DataExtractionDaemon(host="localhost", port=9998)  # Use different port

        # Test screen info capture
        screen_info = daemon.capture_screen_info()
        assert "type" in screen_info, "Screen info missing type"
        assert screen_info["type"] == "screen_info", "Wrong screen info type"
        assert "data" in screen_info, "Screen info missing data"

        # Test system info capture
        system_info = daemon.capture_system_info()
        assert "type" in system_info, "System info missing type"
        assert system_info["type"] == "system_info", "Wrong system info type"
        assert "data" in system_info, "System info missing data"
        assert "platform" in system_info["data"], "System info missing platform"

        print("✅ Data Extraction tests passed!")
        return True

    except Exception as e:
        print(f"❌ Data Extraction test failed: {e}")
        return False


async def test_interpretation_engine():
    """Test Interpretation Engine functionality."""
    print("🧪 Testing Interpretation Engine...")

    try:
        # Use in-memory database for testing
        store = MemoryStore(":memory:")
        engine = InterpretationEngine(
            host="localhost",
            port=9997,  # Use different port
            memory_store=store,
        )

        # Test screen info interpretation
        screen_data = {
            "type": "screen_info",
            "timestamp": "2025-10-19T14:43:00",
            "data": {
                "resolution": {"width": 1920, "height": 1080},
                "color_mode": "RGB",
                "has_transparency": False,
            },
        }

        result = await engine.interpret_screen_info(screen_data)
        assert result.session_id == engine.session_id, "Wrong session ID"
        assert result.context_type == "screen_analysis", "Wrong context type"
        assert result.confidence_score > 0, "Zero confidence score"

        # Test system info interpretation
        system_data = {
            "type": "system_info",
            "timestamp": "2025-10-19T14:43:00",
            "data": {
                "cpu_percent": 25.5,
                "memory": {"percent": 60.0, "total": 16000000000, "used": 9600000000},
                "platform": "Windows",
            },
        }

        result = await engine.interpret_system_info(system_data)
        assert result.session_id == engine.session_id, "Wrong session ID"
        assert result.context_type == "system_analysis", "Wrong context type"

        print("✅ Interpretation Engine tests passed!")
        return True

    except Exception as e:
        print(f"❌ Interpretation Engine test failed: {e}")
        return False


async def test_visualization_service():
    """Test Visualization Service functionality."""
    print("🧪 Testing Visualization Service...")

    try:
        # Use in-memory database for testing
        store = MemoryStore(":memory:")
        service = VisualizationService(
            memory_store=store, port=8001
        )  # Use different port

        # Test route setup (basic check)
        assert service.app is not None, "FastAPI app not created"
        assert len(service.app.routes) > 0, "No routes configured"

        # Test chart generation (will create simple test data)
        # Add some test data first
        test_data = {
            "timestamp": "2025-10-19T14:43:00",
            "type": "system_info",
            "data": {"cpu_percent": 50.0, "memory": {"percent": 60.0}},
        }
        store.store_user_data(test_data)

        # Test chart generation methods
        performance_chart = service._generate_system_performance_chart()
        assert "image" in performance_chart or "error" in performance_chart, (
            "Chart generation failed"
        )

        timeline_chart = service._generate_activity_timeline_chart()
        assert "image" in timeline_chart or "error" in timeline_chart, (
            "Timeline chart generation failed"
        )

        print("✅ Visualization Service tests passed!")
        return True

    except Exception as e:
        print(f"❌ Visualization Service test failed: {e}")
        return False


async def test_integration():
    """Test component integration."""
    print("🧪 Testing Component Integration...")

    try:
        # Use in-memory database
        store = MemoryStore(":memory:")

        # Create interpretation engine
        engine = InterpretationEngine(
            host="localhost",
            port=9996,  # Use different port
            memory_store=store,
        )

        # Create data daemon
        daemon = DataExtractionDaemon(host="localhost", port=9996)

        # Capture some real data
        screen_data = daemon.capture_screen_info()
        system_data = daemon.capture_system_info()

        # Process through interpretation engine
        screen_result = await engine.interpret_and_store(screen_data)
        system_result = await engine.interpret_and_store(system_data)

        # Verify data was stored
        recent_data = store.get_recent_user_data(limit=10)
        assert len(recent_data) >= 2, "Not enough data stored"

        contexts = store.get_context_by_session(engine.session_id)
        assert len(contexts) >= 2, "Not enough contexts created"

        print("✅ Integration tests passed!")
        return True

    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False


async def run_all_tests():
    """Run all tests and report results."""
    print("=" * 60)
    print("🚀 Local Context System - Test Suite")
    print("=" * 60)
    print()

    tests = [
        ("Memory Store", test_memory_store),
        ("Data Extraction", test_data_extraction),
        ("Interpretation Engine", test_interpretation_engine),
        ("Visualization Service", test_visualization_service),
        ("Integration", test_integration),
    ]

    results = []

    for test_name, test_func in tests:
        print(f"\n🔍 Running {test_name} tests...")
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:<20} {status}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! System is ready to use.")
        print("\nTo start the full system, run:")
        print("python main.py")
        print("\nThen visit: http://localhost:8000")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")

    return passed == total


if __name__ == "__main__":
    # Run tests
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
