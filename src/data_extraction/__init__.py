"""
Data Extraction Module

This module provides components for capturing screen recordings and system information
from the local machine and transmitting them to other components via UNIX socket.
"""

from .daemon import DataExtractionDaemon

__all__ = ["DataExtractionDaemon"]
