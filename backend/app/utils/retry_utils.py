import asyncio
import time
import logging
from typing import Type, Tuple, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime
from collections import deque

logger = logging.getLogger(__name__)


DEFAULT_RETRY_EXCEPTIONS = (
    Exception,
)


@dataclass
class RetryStats:
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    retry_count: int = 0
    total_latency_ms: float = 0.0
    errors_by_type: dict = field(default_factory=dict)
    
    def record_call(self, success: bool, latency_ms: float = 0.0, exception: Optional[Exception] = None):
        self.total_calls += 1
        self.total_latency_ms += latency_ms
        
        if success:
            self.successful_calls += 1
        else:
            self.failed_calls += 1
            if exception:
                error_type = type(exception).__name__
                self.errors_by_type[error_type] = self.errors_by_type.get(error_type, 0) + 1
    
    def record_retry(self):
        self.retry_count += 1
    
    @property
    def average_latency_ms(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return self.total_latency_ms / self.total_calls
    
    @property
    def success_rate(self) -> float:
        if self.total_calls == 0:
            return 1.0
        return self.successful_calls / self.total_calls
    
    def get_summary(self) -> dict:
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "retry_count": self.retry_count,
            "success_rate": round(self.success_rate * 100, 2),
            "average_latency_ms": round(self.average_latency_ms, 2),
            "errors_by_type": self.errors_by_type.copy()
        }


class AsyncRateLimiter:
    def __init__(
        self,
        max_per_minute: int = 60,
        max_per_hour: int = 1000,
        enabled: bool = True
    ):
        self.max_per_minute = max_per_minute
        self.max_per_hour = max_per_hour
        self.enabled = enabled
        
        self._minute_requests: deque = deque()
        self._hour_requests: deque = deque()
        self._lock: Optional[asyncio.Lock] = None
        
        logger.info(
            f"Rate limiter initialized: {max_per_minute}/min, {max_per_hour}/hour, "
            f"enabled={enabled}"
        )
    
    @property
    def lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock
    
    def _cleanup_old_requests(self, now: float):
        while self._minute_requests and self._minute_requests[0] < now - 60:
            self._minute_requests.popleft()
        
        while self._hour_requests and self._hour_requests[0] < now - 3600:
            self._hour_requests.popleft()
    
    def _can_acquire(self, now: float) -> Tuple[bool, str]:
        if not self.enabled:
            return True, ""
        
        self._cleanup_old_requests(now)
        
        if len(self._minute_requests) >= self.max_per_minute:
            return False, f"Rate limit exceeded: {self.max_per_minute} requests per minute"
        
        if len(self._hour_requests) >= self.max_per_hour:
            return False, f"Rate limit exceeded: {self.max_per_hour} requests per hour"
        
        return True, ""
    
    async def acquire(self) -> Tuple[bool, str]:
        async with self.lock:
            now = time.time()
            can_acquire, reason = self._can_acquire(now)
            
            if can_acquire:
                self._minute_requests.append(now)
                self._hour_requests.append(now)
            
            return can_acquire, reason
    
    async def wait_for_slot(self, timeout: float = 30.0) -> bool:
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            can_acquire, _ = await self.acquire()
            if can_acquire:
                return True
            
            await asyncio.sleep(1.0)
        
        logger.warning(f"Rate limit wait timeout after {timeout}s")
        return False
    
    def get_stats(self) -> dict:
        now = time.time()
        self._cleanup_old_requests(now)
        
        return {
            "enabled": self.enabled,
            "minute_limit": self.max_per_minute,
            "hour_limit": self.max_per_hour,
            "minute_used": len(self._minute_requests),
            "hour_used": len(self._hour_requests),
            "minute_remaining": max(0, self.max_per_minute - len(self._minute_requests)),
            "hour_remaining": max(0, self.max_per_hour - len(self._hour_requests))
        }


class ErrorTracker:
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self._errors: deque = deque(maxlen=max_history)
        self._error_counts: dict = {}
        self._lock: Optional[asyncio.Lock] = None
    
    @property
    def lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock
    
    async def record_error(
        self,
        error: Exception,
        context: Optional[dict] = None
    ):
        async with self.lock:
            error_info = {
                "timestamp": datetime.now().isoformat(),
                "type": type(error).__name__,
                "message": str(error),
                "context": context or {}
            }
            
            self._errors.append(error_info)
            
            error_key = type(error).__name__
            self._error_counts[error_key] = self._error_counts.get(error_key, 0) + 1
    
    async def get_error_stats(self, last_minutes: int = 60) -> dict:
        from datetime import datetime, timedelta
        
        async with self.lock:
            cutoff_time = (datetime.now() - timedelta(minutes=last_minutes)).isoformat()
            
            recent_errors = [
                e for e in self._errors
                if e["timestamp"] >= cutoff_time
            ]
            
            recent_counts = {}
            for e in recent_errors:
                key = e["type"]
                recent_counts[key] = recent_counts.get(key, 0) + 1
            
            return {
                "total_errors_tracked": len(self._errors),
                "errors_in_window": len(recent_errors),
                "window_minutes": last_minutes,
                "error_distribution": recent_counts,
                "all_time_distribution": self._error_counts.copy(),
                "recent_errors": list(recent_errors[-10:])
            }
    
    async def clear_errors(self):
        async with self.lock:
            self._errors.clear()
            self._error_counts.clear()


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 30,
        half_open_attempts: int = 3
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_attempts = half_open_attempts
        
        self._state = "closed"
        self._failure_count = 0
        self._last_failure_time: Optional[float] = None
        self._half_open_success = 0
        self._lock: Optional[asyncio.Lock] = None
        
        logger.info(
            f"Circuit breaker initialized: threshold={failure_threshold}, "
            f"recovery={recovery_timeout}s"
        )
    
    @property
    def lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock
    
    async def can_execute(self) -> Tuple[bool, str]:
        async with self.lock:
            now = time.time()
            
            if self._state == "open":
                if self._last_failure_time and (now - self._last_failure_time) >= self.recovery_timeout:
                    logger.info("Circuit breaker transitioning to half-open state")
                    self._state = "half_open"
                    self._half_open_success = 0
                    return True, ""
                
                remaining = self.recovery_timeout - (now - self._last_failure_time) if self._last_failure_time else 0
                return False, f"Circuit breaker open. Try again in {remaining:.1f}s"
            
            return True, ""
    
    async def record_success(self):
        async with self.lock:
            self._failure_count = 0
            
            if self._state == "half_open":
                self._half_open_success += 1
                if self._half_open_success >= self.half_open_attempts:
                    logger.info("Circuit breaker transitioning to closed state")
                    self._state = "closed"
                    self._half_open_success = 0
    
    async def record_failure(self, exception: Optional[Exception] = None):
        async with self.lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            
            if self._state == "half_open":
                logger.warning("Circuit breaker transitioning back to open state (half-open failure)")
                self._state = "open"
            elif self._failure_count >= self.failure_threshold:
                logger.warning(
                    f"Circuit breaker opening after {self._failure_count} failures. "
                    f"Last error: {str(exception) if exception else 'Unknown'}"
                )
                self._state = "open"
    
    def get_status(self) -> dict:
        return {
            "state": self._state,
            "failure_count": self._failure_count,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "last_failure_time": self._last_failure_time,
            "half_open_success": self._half_open_success
        }


global_retry_stats = RetryStats()
global_rate_limiter = AsyncRateLimiter()
global_error_tracker = ErrorTracker()
global_circuit_breaker = CircuitBreaker()
