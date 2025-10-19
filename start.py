"""
Quick Start Script for Local Context System

This script provides an easy way to start the Local Context System
with user-friendly options and status information.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from main import LocalContextOrchestrator


def print_banner():
    """Print a welcome banner."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                Local Context System - Quick Start             ║
║                                                              ║
║  A comprehensive local system for capturing, interpreting,   ║
║  and visualizing user data through screen recording,         ║
║  system monitoring, and AI-powered analysis.                 ║
╚══════════════════════════════════════════════════════════════╝
    """)


def print_system_info():
    """Print system information and requirements."""
    print("📋 System Information:")
    print("   • Data Collection: Screen resolution, colors, system metrics")
    print("   • AI Processing: Local LLM integration (LM Studio compatible)")
    print("   • Storage: SQLite database (local_context.db)")
    print("   • Dashboard: Web interface at http://localhost:8000")
    print()
    print("🔧 Requirements:")
    print("   • Python 3.12+")
    print("   • Local LLM (optional) - LM Studio on port 1234")
    print("   • Screen capture permissions")
    print()
    print("📊 Dashboard Features:")
    print("   • Real-time system monitoring")
    print("   • Performance charts and graphs")
    print("   • AI-powered insights and suggestions")
    print("   • Activity timeline analysis")
    print()


def print_menu():
    """Print the main menu."""
    print("🚀 Choose an option:")
    print("   1. Start Full System (Recommended)")
    print("   2. Start with Test Mode")
    print("   3. Run System Tests Only")
    print("   4. View System Status")
    print("   5. Exit")
    print()


def check_database():
    """Check if database exists and show stats."""
    db_path = Path(__file__).parent / "local_context.db"
    if db_path.exists():
        size_mb = db_path.stat().st_size / (1024 * 1024)
        print(f"💾 Database found: {db_path.name} ({size_mb:.2f} MB)")
        return True
    else:
        print("📄 No existing database found (new one will be created)")
        return False


async def start_system(test_mode=False):
    """Start the Local Context System."""
    print("\n🔄 Starting Local Context System...")
    print("   Press Ctrl+C to stop the system")
    print("   Dashboard will be available at: http://localhost:8000")
    print("   " + "─" * 50)

    orchestrator = LocalContextOrchestrator()
    orchestrator.setup_signal_handlers()

    if test_mode:
        print("🧪 Running in TEST MODE (faster intervals)")
        # In test mode, you could modify intervals for faster testing
        # For now, we'll run the normal system

    try:
        await orchestrator.run()
    except KeyboardInterrupt:
        print("\n\n✋ System stopped by user")
    except Exception as e:
        print(f"\n\n❌ System error: {e}")
        return 1

    print("\n👋 Local Context System shut down gracefully")
    return 0


async def run_tests():
    """Run the test suite."""
    print("\n🧪 Running System Tests...")
    print("   " + "─" * 30)

    try:
        # Import and run the test suite
        from test_system import run_all_tests

        success = await run_all_tests()
        return 0 if success else 1
    except ImportError:
        print("❌ Test module not found")
        return 1
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return 1


def show_status():
    """Show current system status."""
    print("\n📊 System Status:")
    print("   " + "─" * 20)

    # Check database
    db_exists = check_database()

    # Check if main files exist
    main_files = [
        "main.py",
        "src/data_extraction/daemon.py",
        "src/interpretation/engine.py",
        "src/memory_store/store.py",
        "src/visualization/service.py",
    ]

    print("\n📁 System Files:")
    for file_path in main_files:
        full_path = Path(__file__).parent / file_path
        status = "✅" if full_path.exists() else "❌"
        print(f"   {status} {file_path}")

    # Check dependencies
    print("\n📦 Dependencies Check:")
    try:
        import psutil

        print("   ✅ psutil (system monitoring)")
    except ImportError:
        print("   ❌ psutil (system monitoring)")

    try:
        import matplotlib

        print("   ✅ matplotlib (charts)")
    except ImportError:
        print("   ❌ matplotlib (charts)")

    try:
        import fastapi

        print("   ✅ fastapi (web server)")
    except ImportError:
        print("   ❌ fastapi (web server)")

    try:
        import PIL

        print("   ✅ PIL (screen capture)")
    except ImportError:
        print("   ❌ PIL (screen capture)")

    print("\n🌐 Network Status:")
    print("   • Dashboard: http://localhost:8000 (will be available when running)")
    print("   • LLM API: http://localhost:1234 (optional, for AI features)")
    print("   • Internal Socket: localhost:9999 (component communication)")

    print()


async def main():
    """Main entry point for the quick start script."""
    print_banner()
    print_system_info()

    while True:
        print_menu()

        try:
            choice = input("Enter your choice (1-5): ").strip()

            if choice == "1":
                return await start_system(test_mode=False)
            elif choice == "2":
                return await start_system(test_mode=True)
            elif choice == "3":
                return await run_tests()
            elif choice == "4":
                show_status()
                input("\nPress Enter to continue...")
            elif choice == "5":
                print("\n👋 Goodbye!")
                return 0
            else:
                print("\n❌ Invalid choice. Please enter 1-5.")
                input("Press Enter to continue...")

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            return 0
        except EOFError:
            print("\n\n👋 Goodbye!")
            return 0


if __name__ == "__main__":
    # For direct launch without menu
    if len(sys.argv) > 1:
        if sys.argv[1] == "--direct":
            print_banner()
            print("🚀 Starting system directly...")
            exit_code = asyncio.run(start_system())
            sys.exit(exit_code)
        elif sys.argv[1] == "--test":
            print_banner()
            print("🧪 Running tests...")
            exit_code = asyncio.run(run_tests())
            sys.exit(exit_code)
        elif sys.argv[1] == "--help":
            print("Usage:")
            print("  python start.py           # Interactive menu")
            print("  python start.py --direct  # Start system directly")
            print("  python start.py --test    # Run tests only")
            print("  python start.py --help    # Show this help")
            sys.exit(0)

    # Default: run interactive menu
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
