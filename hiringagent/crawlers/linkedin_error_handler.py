"""
LinkedIn Crawler Error Handling and Logging System
Comprehensive error handling, logging, monitoring, and recovery mechanisms
"""

import asyncio
import functools
import json
import logging
import os
import time
import traceback
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

import requests
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError


class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    AUTHENTICATION = "authentication"
    RATE_LIMITING = "rate_limiting"
    NETWORK = "network"
    PARSING = "parsing"
    DETECTION = "detection"
    BROWSER = "browser"
    DATA_VALIDATION = "data_validation"
    SYSTEM = "system"


class ErrorAction(Enum):
    RETRY = "retry"
    SKIP = "skip"
    ABORT = "abort"
    WAIT_AND_RETRY = "wait_and_retry"
    SWITCH_STRATEGY = "switch_strategy"
    ESCALATE = "escalate"


class CrawlerError(Exception):
    """Base exception for LinkedIn crawler errors"""
    
    def __init__(self, message: str, error_category: ErrorCategory, 
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM, 
                 details: Dict = None, original_error: Exception = None):
        super().__init__(message)
        self.message = message
        self.error_category = error_category
        self.severity = severity
        self.details = details or {}
        self.original_error = original_error
        self.timestamp = datetime.now()
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            'message': self.message,
            'category': self.error_category.value,
            'severity': self.severity.value,
            'details': self.details,
            'timestamp': self.timestamp.isoformat(),
            'original_error': str(self.original_error) if self.original_error else None,
            'traceback': traceback.format_exc() if self.original_error else None
        }


class AuthenticationError(CrawlerError):
    """Authentication-related errors"""
    
    def __init__(self, message: str, details: Dict = None, original_error: Exception = None):
        super().__init__(
            message, 
            ErrorCategory.AUTHENTICATION, 
            ErrorSeverity.CRITICAL,
            details, 
            original_error
        )


class RateLimitError(CrawlerError):
    """Rate limiting errors"""
    
    def __init__(self, message: str, retry_after: int = None, details: Dict = None, 
                 original_error: Exception = None):
        details = details or {}
        if retry_after:
            details['retry_after'] = retry_after
        super().__init__(
            message, 
            ErrorCategory.RATE_LIMITING, 
            ErrorSeverity.HIGH,
            details, 
            original_error
        )


class DetectionError(CrawlerError):
    """Bot detection errors"""
    
    def __init__(self, message: str, detection_type: str = None, details: Dict = None, 
                 original_error: Exception = None):
        details = details or {}
        if detection_type:
            details['detection_type'] = detection_type
        super().__init__(
            message, 
            ErrorCategory.DETECTION, 
            ErrorSeverity.HIGH,
            details, 
            original_error
        )


class NetworkError(CrawlerError):
    """Network-related errors"""
    
    def __init__(self, message: str, url: str = None, status_code: int = None, 
                 details: Dict = None, original_error: Exception = None):
        details = details or {}
        if url:
            details['url'] = url
        if status_code:
            details['status_code'] = status_code
        super().__init__(
            message, 
            ErrorCategory.NETWORK, 
            ErrorSeverity.MEDIUM,
            details, 
            original_error
        )


class ParsingError(CrawlerError):
    """Data parsing errors"""
    
    def __init__(self, message: str, element_selector: str = None, page_url: str = None,
                 details: Dict = None, original_error: Exception = None):
        details = details or {}
        if element_selector:
            details['element_selector'] = element_selector
        if page_url:
            details['page_url'] = page_url
        super().__init__(
            message, 
            ErrorCategory.PARSING, 
            ErrorSeverity.LOW,
            details, 
            original_error
        )


class BrowserError(CrawlerError):
    """Browser-related errors"""
    
    def __init__(self, message: str, browser_action: str = None, details: Dict = None, 
                 original_error: Exception = None):
        details = details or {}
        if browser_action:
            details['browser_action'] = browser_action
        super().__init__(
            message, 
            ErrorCategory.BROWSER, 
            ErrorSeverity.HIGH,
            details, 
            original_error
        )


class LinkedInLoggerSetup:
    """Centralized logging setup for LinkedIn crawler"""
    
    @staticmethod
    def setup_logging(log_dir: str = "./logs", log_level: str = "INFO") -> logging.Logger:
        """Setup comprehensive logging configuration"""
        
        # Create logs directory
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        
        # Configure main logger
        logger = logging.getLogger("linkedin_crawler")
        logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers to avoid duplicates
        logger.handlers.clear()
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(funcName)s - %(message)s'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        logger.addHandler(console_handler)
        
        # Main log file handler
        main_log_file = log_path / f"linkedin_crawler_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(main_log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)
        
        # Error log file handler
        error_log_file = log_path / f"linkedin_errors_{datetime.now().strftime('%Y%m%d')}.log"
        error_handler = logging.FileHandler(error_log_file, encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        logger.addHandler(error_handler)
        
        # Performance log file handler
        perf_log_file = log_path / f"linkedin_performance_{datetime.now().strftime('%Y%m%d')}.log"
        perf_handler = logging.FileHandler(perf_log_file, encoding='utf-8')
        perf_handler.setLevel(logging.INFO)
        perf_formatter = logging.Formatter(
            '%(asctime)s - PERFORMANCE - %(message)s'
        )
        perf_handler.setFormatter(perf_formatter)
        
        # Create performance logger
        perf_logger = logging.getLogger("linkedin_crawler.performance")
        perf_logger.addHandler(perf_handler)
        perf_logger.setLevel(logging.INFO)
        
        return logger


class ErrorRecoveryManager:
    """Manages error recovery strategies and retry logic"""
    
    def __init__(self):
        self.error_history: List[CrawlerError] = []
        self.recovery_strategies = {
            ErrorCategory.AUTHENTICATION: self._handle_authentication_error,
            ErrorCategory.RATE_LIMITING: self._handle_rate_limit_error,
            ErrorCategory.NETWORK: self._handle_network_error,
            ErrorCategory.PARSING: self._handle_parsing_error,
            ErrorCategory.DETECTION: self._handle_detection_error,
            ErrorCategory.BROWSER: self._handle_browser_error,
        }
        self.logger = logging.getLogger("linkedin_crawler.error_recovery")
    
    def add_error(self, error: CrawlerError):
        """Add error to history for pattern analysis"""
        self.error_history.append(error)
        
        # Keep only recent errors (last 100)
        if len(self.error_history) > 100:
            self.error_history = self.error_history[-100:]
    
    async def handle_error(self, error: CrawlerError) -> ErrorAction:
        """Determine and execute recovery action for error"""
        self.add_error(error)
        
        # Log the error
        self.logger.error(f"Handling error: {error.message}", extra=error.to_dict())
        
        # Get recovery strategy for this error category
        strategy = self.recovery_strategies.get(error.error_category)
        if strategy:
            return await strategy(error)
        else:
            self.logger.warning(f"No recovery strategy for error category: {error.error_category}")
            return ErrorAction.RETRY
    
    async def _handle_authentication_error(self, error: AuthenticationError) -> ErrorAction:
        """Handle authentication errors"""
        self.logger.critical("Authentication error detected - manual intervention required")
        
        # Check if this is a repeated authentication failure
        recent_auth_errors = [
            e for e in self.error_history[-10:] 
            if e.error_category == ErrorCategory.AUTHENTICATION
        ]
        
        if len(recent_auth_errors) >= 3:
            self.logger.critical("Multiple authentication failures - aborting")
            return ErrorAction.ABORT
        
        # For now, require manual intervention for auth errors
        return ErrorAction.ESCALATE
    
    async def _handle_rate_limit_error(self, error: RateLimitError) -> ErrorAction:
        """Handle rate limiting errors"""
        retry_after = error.details.get('retry_after', 300)  # Default 5 minutes
        
        self.logger.warning(f"Rate limit hit - waiting {retry_after} seconds before retry")
        
        # Check for rate limit patterns
        recent_rate_limits = [
            e for e in self.error_history[-5:] 
            if e.error_category == ErrorCategory.RATE_LIMITING
        ]
        
        if len(recent_rate_limits) >= 3:
            # Multiple recent rate limits - extend wait time
            extended_wait = retry_after * 2
            self.logger.warning(f"Multiple rate limits detected - extending wait to {extended_wait} seconds")
            await asyncio.sleep(extended_wait)
        else:
            await asyncio.sleep(retry_after)
        
        return ErrorAction.RETRY
    
    async def _handle_network_error(self, error: NetworkError) -> ErrorAction:
        """Handle network errors"""
        status_code = error.details.get('status_code')
        
        if status_code in [429, 503]:  # Rate limiting or service unavailable
            self.logger.warning("Network error indicates rate limiting - waiting before retry")
            await asyncio.sleep(30)
            return ErrorAction.RETRY
        elif status_code in [404, 403]:  # Not found or forbidden
            self.logger.warning("Resource not accessible - skipping")
            return ErrorAction.SKIP
        elif status_code in [500, 502, 504]:  # Server errors
            self.logger.warning("Server error - retrying with backoff")
            await asyncio.sleep(10)
            return ErrorAction.RETRY
        else:
            # Generic network error
            recent_network_errors = [
                e for e in self.error_history[-5:] 
                if e.error_category == ErrorCategory.NETWORK
            ]
            
            if len(recent_network_errors) >= 3:
                self.logger.error("Multiple network errors - may indicate connectivity issues")
                return ErrorAction.WAIT_AND_RETRY
            
            return ErrorAction.RETRY
    
    async def _handle_parsing_error(self, error: ParsingError) -> ErrorAction:
        """Handle parsing errors"""
        # Parsing errors are usually non-fatal - log and continue
        self.logger.warning(f"Parsing error: {error.message}")
        
        # Check if we're seeing too many parsing errors (might indicate page structure changes)
        recent_parsing_errors = [
            e for e in self.error_history[-10:] 
            if e.error_category == ErrorCategory.PARSING
        ]
        
        if len(recent_parsing_errors) >= 5:
            self.logger.error("Multiple parsing errors - page structure may have changed")
            return ErrorAction.SWITCH_STRATEGY
        
        return ErrorAction.SKIP
    
    async def _handle_detection_error(self, error: DetectionError) -> ErrorAction:
        """Handle bot detection errors"""
        detection_type = error.details.get('detection_type', 'unknown')
        
        self.logger.error(f"Bot detection triggered: {detection_type}")
        
        # Check detection frequency
        recent_detections = [
            e for e in self.error_history[-5:] 
            if e.error_category == ErrorCategory.DETECTION
        ]
        
        if len(recent_detections) >= 2:
            # Multiple recent detections - take extended break
            break_time = 1800  # 30 minutes
            self.logger.critical(f"Multiple detections - taking {break_time/60} minute break")
            await asyncio.sleep(break_time)
            return ErrorAction.SWITCH_STRATEGY
        else:
            # Single detection - shorter break and retry with different strategy
            break_time = 300  # 5 minutes
            self.logger.warning(f"Detection triggered - taking {break_time/60} minute break")
            await asyncio.sleep(break_time)
            return ErrorAction.RETRY
    
    async def _handle_browser_error(self, error: BrowserError) -> ErrorAction:
        """Handle browser-related errors"""
        browser_action = error.details.get('browser_action', 'unknown')
        
        self.logger.error(f"Browser error during {browser_action}: {error.message}")
        
        # Browser errors might indicate connection issues or page problems
        recent_browser_errors = [
            e for e in self.error_history[-3:] 
            if e.error_category == ErrorCategory.BROWSER
        ]
        
        if len(recent_browser_errors) >= 2:
            self.logger.error("Multiple browser errors - may need to restart browser")
            return ErrorAction.ESCALATE
        
        return ErrorAction.RETRY
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring"""
        if not self.error_history:
            return {"total_errors": 0}
        
        stats = {
            "total_errors": len(self.error_history),
            "error_by_category": {},
            "error_by_severity": {},
            "recent_error_rate": 0,
            "most_common_errors": []
        }
        
        # Count by category
        for error in self.error_history:
            category = error.error_category.value
            severity = error.severity.value
            
            stats["error_by_category"][category] = stats["error_by_category"].get(category, 0) + 1
            stats["error_by_severity"][severity] = stats["error_by_severity"].get(severity, 0) + 1
        
        # Calculate recent error rate (last hour)
        one_hour_ago = datetime.now() - timedelta(hours=1)
        recent_errors = [e for e in self.error_history if e.timestamp > one_hour_ago]
        stats["recent_error_rate"] = len(recent_errors)
        
        # Most common error messages
        error_messages = {}
        for error in self.error_history:
            msg = error.message[:100]  # Truncate long messages
            error_messages[msg] = error_messages.get(msg, 0) + 1
        
        stats["most_common_errors"] = sorted(
            error_messages.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:5]
        
        return stats


class PerformanceMonitor:
    """Monitor and log performance metrics"""
    
    def __init__(self):
        self.metrics = {}
        self.operation_times = {}
        self.logger = logging.getLogger("linkedin_crawler.performance")
    
    @asynccontextmanager
    async def monitor_operation(self, operation_name: str):
        """Context manager to monitor operation performance"""
        start_time = time.time()
        
        try:
            yield
            success = True
        except Exception as e:
            success = False
            raise
        finally:
            duration = time.time() - start_time
            
            # Record metrics
            if operation_name not in self.operation_times:
                self.operation_times[operation_name] = []
            
            self.operation_times[operation_name].append({
                'duration': duration,
                'timestamp': datetime.now(),
                'success': success
            })
            
            # Keep only recent measurements
            if len(self.operation_times[operation_name]) > 100:
                self.operation_times[operation_name] = self.operation_times[operation_name][-100:]
            
            # Log performance
            status = "SUCCESS" if success else "FAILED"
            self.logger.info(f"{operation_name}: {duration:.2f}s - {status}")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        stats = {}
        
        for operation, times in self.operation_times.items():
            if not times:
                continue
            
            durations = [t['duration'] for t in times]
            successes = [t for t in times if t['success']]
            
            stats[operation] = {
                'total_operations': len(times),
                'successful_operations': len(successes),
                'success_rate': (len(successes) / len(times)) * 100,
                'avg_duration': sum(durations) / len(durations),
                'min_duration': min(durations),
                'max_duration': max(durations),
                'recent_avg_duration': sum(durations[-10:]) / min(len(durations), 10),
            }
        
        return stats


def retry_on_error(max_retries: int = 3, 
                  backoff_factor: float = 1.0,
                  exceptions: tuple = (Exception,),
                  recovery_manager: ErrorRecoveryManager = None):
    """Decorator for automatic retry with exponential backoff"""
    
    def decorator(func: Callable):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        # Final attempt failed
                        break
                    
                    # Convert to CrawlerError if needed
                    if isinstance(e, CrawlerError):
                        crawler_error = e
                    else:
                        # Create generic CrawlerError
                        crawler_error = CrawlerError(
                            f"Function {func.__name__} failed: {str(e)}",
                            ErrorCategory.SYSTEM,
                            ErrorSeverity.MEDIUM,
                            {"attempt": attempt + 1, "max_retries": max_retries},
                            e
                        )
                    
                    # Use recovery manager if available
                    if recovery_manager:
                        action = await recovery_manager.handle_error(crawler_error)
                        if action == ErrorAction.ABORT:
                            break
                        elif action == ErrorAction.SKIP:
                            return None
                    
                    # Calculate delay with exponential backoff
                    delay = backoff_factor * (2 ** attempt)
                    
                    logger = logging.getLogger("linkedin_crawler.retry")
                    logger.warning(f"Attempt {attempt + 1}/{max_retries + 1} failed for {func.__name__}. "
                                 f"Retrying in {delay:.1f} seconds...")
                    
                    await asyncio.sleep(delay)
            
            # All retries exhausted
            if isinstance(last_exception, CrawlerError):
                raise last_exception
            else:
                raise CrawlerError(
                    f"Function {func.__name__} failed after {max_retries + 1} attempts",
                    ErrorCategory.SYSTEM,
                    ErrorSeverity.HIGH,
                    {"max_retries": max_retries},
                    last_exception
                )
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For synchronous functions
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        break
                    
                    delay = backoff_factor * (2 ** attempt)
                    logger = logging.getLogger("linkedin_crawler.retry")
                    logger.warning(f"Attempt {attempt + 1}/{max_retries + 1} failed for {func.__name__}. "
                                 f"Retrying in {delay:.1f} seconds...")
                    
                    time.sleep(delay)
            
            raise last_exception
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


def convert_playwright_error(func: Callable):
    """Decorator to convert Playwright errors to CrawlerErrors"""
    
    @functools.wraps(func)
    async def async_wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except PlaywrightTimeoutError as e:
            raise NetworkError(
                f"Playwright timeout in {func.__name__}: {str(e)}",
                details={"timeout_type": "playwright", "function": func.__name__},
                original_error=e
            )
        except PlaywrightError as e:
            error_msg = str(e).lower()
            
            if "net::" in error_msg or "connection" in error_msg:
                raise NetworkError(
                    f"Network error in {func.__name__}: {str(e)}",
                    details={"playwright_error": True, "function": func.__name__},
                    original_error=e
                )
            elif "page closed" in error_msg or "context" in error_msg:
                raise BrowserError(
                    f"Browser context error in {func.__name__}: {str(e)}",
                    browser_action=func.__name__,
                    details={"playwright_error": True},
                    original_error=e
                )
            else:
                raise BrowserError(
                    f"Playwright error in {func.__name__}: {str(e)}",
                    browser_action=func.__name__,
                    details={"playwright_error": True},
                    original_error=e
                )
    
    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except PlaywrightError as e:
            raise BrowserError(
                f"Playwright error in {func.__name__}: {str(e)}",
                browser_action=func.__name__,
                details={"playwright_error": True},
                original_error=e
            )
    
    return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper


class ErrorReporter:
    """Report and export error data for analysis"""
    
    def __init__(self, export_dir: str = "./error_reports"):
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        
    def export_error_report(self, recovery_manager: ErrorRecoveryManager, 
                          performance_monitor: PerformanceMonitor) -> str:
        """Export comprehensive error report"""
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'error_statistics': recovery_manager.get_error_statistics(),
            'performance_statistics': performance_monitor.get_performance_stats(),
            'error_details': [error.to_dict() for error in recovery_manager.error_history],
            'recommendations': self._generate_recommendations(recovery_manager)
        }
        
        # Export to JSON file
        filename = f"error_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def _generate_recommendations(self, recovery_manager: ErrorRecoveryManager) -> List[str]:
        """Generate recommendations based on error patterns"""
        recommendations = []
        stats = recovery_manager.get_error_statistics()
        
        if stats.get("total_errors", 0) == 0:
            return ["No errors detected - system running smoothly"]
        
        # High error rate
        if stats.get("recent_error_rate", 0) > 10:
            recommendations.append(
                "High recent error rate detected. Consider reducing crawling speed or taking a break."
            )
        
        # Authentication issues
        auth_errors = stats.get("error_by_category", {}).get("authentication", 0)
        if auth_errors > 0:
            recommendations.append(
                "Authentication errors detected. Verify credentials and check for account restrictions."
            )
        
        # Rate limiting issues
        rate_limit_errors = stats.get("error_by_category", {}).get("rate_limiting", 0)
        if rate_limit_errors > 5:
            recommendations.append(
                "Frequent rate limiting detected. Implement longer delays between requests."
            )
        
        # Detection issues
        detection_errors = stats.get("error_by_category", {}).get("detection", 0)
        if detection_errors > 0:
            recommendations.append(
                "Bot detection triggered. Review stealth measures and behavioral patterns."
            )
        
        # Parsing issues
        parsing_errors = stats.get("error_by_category", {}).get("parsing", 0)
        if parsing_errors > 10:
            recommendations.append(
                "Multiple parsing errors suggest LinkedIn page structure changes. Update selectors."
            )
        
        return recommendations or ["System appears stable - monitor for emerging patterns"]