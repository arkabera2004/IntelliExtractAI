"""
Health checks and monitoring for production.
Includes dependency health, queue status, and metrics.
"""
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class HealthChecker:
    """
    Comprehensive health checking for all services.
    """

    @staticmethod
    async def check_database() -> Dict[str, Any]:
        """Check database connectivity."""
        try:
            from app.database.session import SessionLocal
            from sqlalchemy import text

            db = SessionLocal()
            db.execute(text("SELECT 1"))
            db.close()

            return {
                "status": "healthy",
                "service": "database",
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "service": "database",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    @staticmethod
    async def check_gemini_api() -> Dict[str, Any]:
        """Check Gemini API connectivity."""
        try:
            from app.services.llm.gemini_service import GeminiService
            from app.core.tasks import gemini_circuit_breaker

            # Check circuit breaker state
            if gemini_circuit_breaker.state == "OPEN":
                return {
                    "status": "degraded",
                    "service": "gemini_api",
                    "reason": "Circuit breaker is open",
                    "circuit_breaker_status": gemini_circuit_breaker.get_status(),
                    "timestamp": datetime.now().isoformat(),
                }

            # Try a quick API call
            gemini_service = GeminiService()
            # Simple test call with minimal input
            result = await asyncio.to_thread(
                gemini_service.extract_structured,
                "Test document",
                "resume"
            )

            return {
                "status": "healthy",
                "service": "gemini_api",
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Gemini API health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "service": "gemini_api",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    @staticmethod
    async def check_ocr_service() -> Dict[str, Any]:
        """Check OCR service (pytesseract)."""
        try:
            import pytesseract

            # Check if tesseract is installed and accessible
            pytesseract.get_tesseract_version()

            return {
                "status": "healthy",
                "service": "ocr_service",
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"OCR service health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "service": "ocr_service",
                "error": "Tesseract not installed or not accessible",
                "timestamp": datetime.now().isoformat(),
            }

    @staticmethod
    async def check_all() -> Dict[str, Any]:
        """Check all services in parallel."""
        results = await asyncio.gather(
            HealthChecker.check_database(),
            HealthChecker.check_gemini_api(),
            HealthChecker.check_ocr_service(),
        )

        services = {r["service"]: r for r in results}
        unhealthy = [s for s in services.values() if s["status"] != "healthy"]
        degraded = [s for s in services.values() if s["status"] == "degraded"]

        overall_status = "healthy"
        if unhealthy:
            overall_status = "unhealthy"
        elif degraded:
            overall_status = "degraded"

        return {
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "services": services,
            "summary": {
                "total": len(services),
                "healthy": len([s for s in services.values() if s["status"] == "healthy"]),
                "degraded": len(degraded),
                "unhealthy": len(unhealthy),
            },
        }


class MetricsCollector:
    """
    Collect application metrics for monitoring.
    """

    def __init__(self):
        self.extractions_total = 0
        self.extractions_completed = 0
        self.extractions_failed = 0
        self.total_processing_time_ms = 0
        self.avg_confidence = 0.0

    async def update_metrics(self) -> Dict[str, Any]:
        """Update metrics from database."""
        try:
            from app.repositories.improved_extraction_repository import (
                ImprovedExtractionRepository,
            )

            stats = ImprovedExtractionRepository.get_stats()

            return {
                "total_extractions": stats.get("total", 0),
                "completed_extractions": stats.get("completed", 0),
                "failed_extractions": stats.get("failed", 0),
                "pending_extractions": stats.get("pending", 0),
                "completion_rate": stats.get("completion_rate", 0),
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to update metrics: {str(e)}")
            return {}
