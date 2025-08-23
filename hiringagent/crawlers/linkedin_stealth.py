"""
LinkedIn Stealth and Anti-Detection System
Advanced rate limiting, behavioral patterns, and stealth techniques
"""

import asyncio
import json
import logging
import os
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum

import numpy as np
from playwright.async_api import Page, Browser, BrowserContext


class ActionType(Enum):
    PAGE_LOAD = "page_load"
    SCROLL = "scroll"
    CLICK = "click"
    TYPE = "type"
    HOVER = "hover"
    WAIT = "wait"
    API_REQUEST = "api_request"


@dataclass
class ActionRecord:
    action_type: ActionType
    timestamp: float
    duration: float
    success: bool
    page_url: str = ""
    details: Dict = None


class HumanBehaviorSimulator:
    """Simulates human-like behavior patterns"""
    
    def __init__(self):
        self.session_start = time.time()
        self.total_actions = 0
        self.break_probability = 0.02  # 2% chance of taking a break
        self.fatigue_factor = 0.0
        
    async def human_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0) -> float:
        """Generate human-like delays with variability"""
        # Add fatigue factor - delays get longer as session progresses
        session_duration = time.time() - self.session_start
        fatigue_multiplier = 1 + (session_duration / 3600) * 0.5  # 50% slower after 1 hour
        
        # Use beta distribution for more realistic timing
        alpha, beta = 2, 5  # Skewed towards shorter delays
        random_factor = np.random.beta(alpha, beta)
        
        base_delay = min_seconds + (max_seconds - min_seconds) * random_factor
        adjusted_delay = base_delay * fatigue_multiplier
        
        # Add random micro-pauses
        micro_pause = random.uniform(0.05, 0.2)
        total_delay = adjusted_delay + micro_pause
        
        await asyncio.sleep(total_delay)
        self.total_actions += 1
        
        # Random break simulation
        if random.random() < self.break_probability:
            await self._simulate_break()
        
        return total_delay
    
    async def _simulate_break(self):
        """Simulate human breaks during browsing"""
        break_types = [
            ("micro_break", 5, 15),      # 5-15 seconds
            ("short_break", 30, 120),    # 30 seconds - 2 minutes
            ("medium_break", 300, 900),  # 5-15 minutes
            ("long_break", 1800, 3600)   # 30-60 minutes
        ]
        
        # Choose break type based on session duration and action count
        session_duration = time.time() - self.session_start
        
        if session_duration > 3600 and random.random() < 0.3:  # 30% chance of long break after 1 hour
            break_type, min_time, max_time = break_types[3]
        elif session_duration > 1800 and random.random() < 0.4:  # 40% chance of medium break after 30 min
            break_type, min_time, max_time = break_types[2]
        elif self.total_actions > 50 and random.random() < 0.6:  # 60% chance of short break after 50 actions
            break_type, min_time, max_time = break_types[1]
        else:
            break_type, min_time, max_time = break_types[0]
        
        break_duration = random.uniform(min_time, max_time)
        logging.info(f"Simulating {break_type} for {break_duration:.1f} seconds")
        
        await asyncio.sleep(break_duration)
    
    async def simulate_reading_time(self, content_length: int) -> float:
        """Simulate time spent reading content"""
        # Average reading speed: 200-300 words per minute
        words = content_length / 5  # Rough estimate of words
        reading_speed = random.uniform(200, 300)  # words per minute
        
        base_time = (words / reading_speed) * 60  # Convert to seconds
        
        # Add variability and minimum time
        reading_time = max(base_time * random.uniform(0.5, 1.5), 1.0)
        
        await asyncio.sleep(reading_time)
        return reading_time
    
    async def simulate_mouse_movement(self, page: Page):
        """Simulate natural mouse movements"""
        try:
            # Get viewport size
            viewport = await page.viewport_size()
            if not viewport:
                return
            
            # Generate random mouse path
            current_x, current_y = viewport['width'] // 2, viewport['height'] // 2
            
            for _ in range(random.randint(2, 5)):  # 2-5 mouse movements
                # Generate next position with some randomness
                next_x = max(0, min(viewport['width'], current_x + random.randint(-200, 200)))
                next_y = max(0, min(viewport['height'], current_y + random.randint(-200, 200)))
                
                # Move mouse naturally (not in a straight line)
                steps = random.randint(5, 15)
                for step in range(steps):
                    progress = step / steps
                    # Bezier curve for natural movement
                    curve_factor = 0.3 * np.sin(progress * np.pi)
                    
                    x = current_x + (next_x - current_x) * progress
                    y = current_y + (next_y - current_y) * progress + curve_factor * random.randint(-50, 50)
                    
                    await page.mouse.move(x, y)
                    await asyncio.sleep(random.uniform(0.01, 0.03))
                
                current_x, current_y = next_x, next_y
                await asyncio.sleep(random.uniform(0.1, 0.3))
                
        except Exception as e:
            logging.warning(f"Error simulating mouse movement: {e}")
    
    async def simulate_scrolling(self, page: Page, scroll_distance: int = None):
        """Simulate natural scrolling behavior"""
        try:
            if scroll_distance is None:
                scroll_distance = random.randint(300, 800)
            
            # Natural scrolling with pauses
            total_scrolled = 0
            while total_scrolled < scroll_distance:
                chunk = random.randint(50, 150)
                await page.evaluate(f"window.scrollBy(0, {chunk})")
                total_scrolled += chunk
                
                # Random pause during scrolling
                await asyncio.sleep(random.uniform(0.1, 0.3))
                
                # Sometimes pause longer (reading)
                if random.random() < 0.3:
                    await asyncio.sleep(random.uniform(0.5, 2.0))
                    
        except Exception as e:
            logging.warning(f"Error simulating scrolling: {e}")


class RateLimiter:
    """Advanced rate limiting with adaptive behavior"""
    
    def __init__(self):
        self.action_history: List[ActionRecord] = []
        self.rate_limits = {
            ActionType.PAGE_LOAD: {"count": 30, "window": 3600},    # 30 page loads per hour
            ActionType.SCROLL: {"count": 200, "window": 3600},       # 200 scrolls per hour
            ActionType.CLICK: {"count": 150, "window": 3600},        # 150 clicks per hour
            ActionType.API_REQUEST: {"count": 100, "window": 3600},   # 100 API requests per hour
        }
        self.cooldown_periods = {
            "minor": 60,      # 1 minute
            "moderate": 300,  # 5 minutes
            "severe": 1800,   # 30 minutes
            "extreme": 3600   # 1 hour
        }
        
    def record_action(self, action_type: ActionType, duration: float, success: bool, 
                     page_url: str = "", details: Dict = None):
        """Record an action for rate limiting analysis"""
        record = ActionRecord(
            action_type=action_type,
            timestamp=time.time(),
            duration=duration,
            success=success,
            page_url=page_url,
            details=details or {}
        )
        self.action_history.append(record)
        
        # Keep only last 24 hours of history
        cutoff_time = time.time() - 86400  # 24 hours
        self.action_history = [r for r in self.action_history if r.timestamp > cutoff_time]
    
    async def check_rate_limit(self, action_type: ActionType) -> Dict[str, Any]:
        """Check if action is within rate limits"""
        current_time = time.time()
        rate_limit = self.rate_limits.get(action_type, {"count": 100, "window": 3600})
        
        # Count recent actions of this type
        window_start = current_time - rate_limit["window"]
        recent_actions = [
            r for r in self.action_history 
            if r.action_type == action_type and r.timestamp > window_start
        ]
        
        current_count = len(recent_actions)
        limit_count = rate_limit["count"]
        
        # Calculate violation severity
        violation_ratio = current_count / limit_count if limit_count > 0 else 0
        
        status = {
            "allowed": violation_ratio < 1.0,
            "current_count": current_count,
            "limit": limit_count,
            "window_seconds": rate_limit["window"],
            "violation_ratio": violation_ratio,
            "recommended_delay": 0
        }
        
        if not status["allowed"]:
            # Calculate recommended delay based on violation severity
            if violation_ratio >= 2.0:
                severity = "extreme"
            elif violation_ratio >= 1.5:
                severity = "severe"
            elif violation_ratio >= 1.2:
                severity = "moderate"
            else:
                severity = "minor"
            
            base_delay = self.cooldown_periods[severity]
            # Add randomness to avoid patterns
            status["recommended_delay"] = base_delay * random.uniform(0.8, 1.2)
        
        return status
    
    async def wait_if_needed(self, action_type: ActionType) -> bool:
        """Wait if rate limit exceeded, return True if waited"""
        limit_check = await self.check_rate_limit(action_type)
        
        if not limit_check["allowed"]:
            delay = limit_check["recommended_delay"]
            logging.warning(f"Rate limit exceeded for {action_type.value}. "
                          f"Waiting {delay:.1f} seconds.")
            
            # Break long waits into smaller chunks to allow for interruption
            if delay > 300:  # If more than 5 minutes
                chunks = int(delay // 60)  # 1-minute chunks
                for i in range(chunks):
                    await asyncio.sleep(60)
                    logging.info(f"Rate limit cooldown: {i+1}/{chunks} minutes elapsed")
                await asyncio.sleep(delay % 60)  # Remaining seconds
            else:
                await asyncio.sleep(delay)
            
            return True
        
        return False
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics"""
        current_time = time.time()
        stats = {}
        
        for action_type in ActionType:
            rate_limit = self.rate_limits.get(action_type, {"count": 100, "window": 3600})
            window_start = current_time - rate_limit["window"]
            
            recent_actions = [
                r for r in self.action_history 
                if r.action_type == action_type and r.timestamp > window_start
            ]
            
            stats[action_type.value] = {
                "current_count": len(recent_actions),
                "limit": rate_limit["count"],
                "usage_percentage": (len(recent_actions) / rate_limit["count"]) * 100,
                "time_until_reset": rate_limit["window"] - (current_time - min([r.timestamp for r in recent_actions], default=current_time))
            }
        
        return stats


class StealthBrowserConfig:
    """Configuration for stealth browser settings"""
    
    @staticmethod
    def get_stealth_args() -> List[str]:
        """Get comprehensive stealth browser arguments"""
        return [
            '--no-sandbox',
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--disable-gpu',
            '--disable-extensions',
            '--disable-plugins-discovery',
            '--disable-web-security',
            '--disable-features=VizDisplayCompositor',
            '--no-first-run',
            '--no-default-browser-check',
            '--disable-default-apps',
            '--disable-popup-blocking',
            '--disable-infobars',
            '--disable-backgrounding-occluded-windows',
            '--disable-renderer-backgrounding',
            '--disable-field-trial-config',
            '--disable-back-forward-cache',
            '--disable-hang-monitor',
            '--disable-prompt-on-repost',
            '--disable-sync',
            '--disable-translate',
            '--disable-logging',
            '--disable-permissions-api',
            '--disable-notifications',
            '--hide-scrollbars',
            '--mute-audio',
            '--no-zygote',
            '--disable-reading-from-canvas',
            '--disable-webgl',
            '--disable-threaded-animation',
            '--disable-threaded-scrolling',
            '--disable-composited-antialiasing',
            '--disable-accelerated-2d-canvas',
            '--disable-accelerated-video-decode'
        ]
    
    @staticmethod
    def get_random_user_agent() -> str:
        """Get a random realistic user agent"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        return random.choice(user_agents)
    
    @staticmethod
    def get_random_viewport() -> Dict[str, int]:
        """Get a random realistic viewport size"""
        viewports = [
            {'width': 1920, 'height': 1080},
            {'width': 1366, 'height': 768},
            {'width': 1536, 'height': 864},
            {'width': 1440, 'height': 900},
            {'width': 1280, 'height': 720},
            {'width': 1600, 'height': 900}
        ]
        return random.choice(viewports)
    
    @staticmethod
    def get_stealth_headers() -> Dict[str, str]:
        """Get realistic HTTP headers"""
        return {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0'
        }
    
    @staticmethod
    async def apply_stealth_settings(context: BrowserContext):
        """Apply advanced stealth settings to browser context"""
        # Override navigator properties
        await context.add_init_script("""
            // Override webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            // Override automation indicators
            delete navigator.__proto__.webdriver;
            
            // Mock Chrome runtime
            window.chrome = {
                runtime: {},
                loadTimes: function() {
                    return {
                        commitLoadTime: Date.now() / 1000 - Math.random() * 100,
                        finishDocumentLoadTime: Date.now() / 1000 - Math.random() * 100,
                        finishLoadTime: Date.now() / 1000 - Math.random() * 100,
                        firstPaintAfterLoadTime: 0,
                        firstPaintTime: Date.now() / 1000 - Math.random() * 100,
                        navigationType: 'Other',
                        npnNegotiatedProtocol: 'h2',
                        requestTime: Date.now() / 1000 - Math.random() * 100,
                        startLoadTime: Date.now() / 1000 - Math.random() * 100,
                        connectionInfo: 'h2',
                        wasFetchedViaSpdy: true,
                        wasNpnNegotiated: true
                    };
                }
            };
            
            // Mock realistic navigator properties
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
            
            Object.defineProperty(navigator, 'plugins', {
                get: () => [
                    {0: {type: "application/x-google-chrome-pdf", suffixes: "pdf", description: "Portable Document Format"}},
                    {1: {type: "application/pdf", suffixes: "pdf", description: "Portable Document Format"}},
                    {length: 2}
                ],
            });
            
            // Mock realistic hardware
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: () => 8,
            });
            
            Object.defineProperty(navigator, 'deviceMemory', {
                get: () => 8,
            });
            
            // Override permission queries
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // Mock WebGL
            const getParameter = WebGLRenderingContext.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) {
                    return 'Intel Inc.';
                }
                if (parameter === 37446) {
                    return 'Intel(R) Iris(TM) Graphics 6100';
                }
                return getParameter(parameter);
            };
            
            // Mock realistic screen properties
            Object.defineProperty(screen, 'colorDepth', {
                get: () => 24,
            });
            
            Object.defineProperty(screen, 'pixelDepth', {
                get: () => 24,
            });
            
            // Add realistic timing properties
            if (!window.performance.timing.connectEnd) {
                const now = Date.now();
                window.performance.timing.connectEnd = now - Math.random() * 100;
                window.performance.timing.connectStart = window.performance.timing.connectEnd - Math.random() * 50;
            }
        """)


class DetectionMonitor:
    """Monitor for detection events and adaptive responses"""
    
    def __init__(self):
        self.detection_events: List[Dict] = []
        self.risk_score = 0.0
        self.max_risk_score = 100.0
        
    def record_detection_event(self, event_type: str, severity: float, details: Dict = None):
        """Record a potential detection event"""
        event = {
            'timestamp': time.time(),
            'type': event_type,
            'severity': severity,
            'details': details or {}
        }
        self.detection_events.append(event)
        
        # Update risk score
        self.risk_score = min(self.max_risk_score, self.risk_score + severity)
        
        # Decay old events
        self._decay_risk_score()
        
        logging.warning(f"Detection event: {event_type} (severity: {severity}, risk_score: {self.risk_score:.1f})")
    
    def _decay_risk_score(self):
        """Decay risk score over time"""
        current_time = time.time()
        
        # Remove events older than 1 hour
        self.detection_events = [
            e for e in self.detection_events 
            if current_time - e['timestamp'] < 3600
        ]
        
        # Decay risk score (halve every hour)
        if self.detection_events:
            oldest_event_age = current_time - min(e['timestamp'] for e in self.detection_events)
            decay_factor = 0.5 ** (oldest_event_age / 3600)  # Halve every hour
            self.risk_score *= decay_factor
        else:
            self.risk_score = 0.0
    
    def get_current_risk_level(self) -> str:
        """Get current risk level"""
        self._decay_risk_score()
        
        if self.risk_score < 20:
            return "low"
        elif self.risk_score < 50:
            return "medium"
        elif self.risk_score < 80:
            return "high"
        else:
            return "critical"
    
    def should_take_break(self) -> bool:
        """Determine if a break should be taken based on risk"""
        risk_level = self.get_current_risk_level()
        
        # Probability of taking a break based on risk
        break_probabilities = {
            "low": 0.05,     # 5%
            "medium": 0.15,  # 15%
            "high": 0.40,    # 40%
            "critical": 0.80 # 80%
        }
        
        return random.random() < break_probabilities[risk_level]
    
    async def monitor_page_for_detection(self, page: Page) -> List[str]:
        """Monitor page for signs of detection"""
        detection_indicators = []
        
        try:
            # Check for common detection indicators
            detection_selectors = [
                # Captcha
                '[id*="captcha"]', '.captcha', '.g-recaptcha',
                # Rate limiting messages
                '[class*="rate-limit"]', '[class*="too-many"]', '[class*="slow-down"]',
                # Security challenges
                '.challenge-form', '.security-challenge', '.verification-challenge',
                # LinkedIn specific
                '.authwall', '.guest-authwall', '.security-challenge-form'
            ]
            
            for selector in detection_selectors:
                try:
                    if await page.locator(selector).is_visible(timeout=1000):
                        detection_indicators.append(selector)
                        self.record_detection_event(
                            event_type="visual_indicator",
                            severity=25.0,
                            details={"selector": selector, "page_url": page.url}
                        )
                except:
                    continue
            
            # Check for suspicious redirects
            current_url = page.url
            if "challenge" in current_url or "captcha" in current_url or "verify" in current_url:
                detection_indicators.append("suspicious_redirect")
                self.record_detection_event(
                    event_type="suspicious_redirect",
                    severity=30.0,
                    details={"url": current_url}
                )
            
            # Check for blocked content (empty or minimal page)
            page_content = await page.content()
            if len(page_content) < 1000 and "linkedin" in current_url:  # Very small page on LinkedIn
                detection_indicators.append("minimal_content")
                self.record_detection_event(
                    event_type="minimal_content",
                    severity=15.0,
                    details={"content_length": len(page_content), "url": current_url}
                )
            
        except Exception as e:
            logging.warning(f"Error monitoring for detection: {e}")
        
        return detection_indicators


class LinkedInStealthManager:
    """Main stealth management class that orchestrates all stealth techniques"""
    
    def __init__(self):
        self.behavior_simulator = HumanBehaviorSimulator()
        self.rate_limiter = RateLimiter()
        self.detection_monitor = DetectionMonitor()
        self.session_stats = {
            'start_time': time.time(),
            'total_actions': 0,
            'breaks_taken': 0,
            'detections': 0
        }
        
    async def setup_stealth_browser(self, browser_context: BrowserContext):
        """Setup browser with all stealth configurations"""
        await StealthBrowserConfig.apply_stealth_settings(browser_context)
        
    async def safe_action(self, action_type: ActionType, action_func: Callable, 
                         page: Page = None, **kwargs) -> Any:
        """Perform an action with full stealth protection"""
        start_time = time.time()
        
        try:
            # Check rate limits
            await self.rate_limiter.wait_if_needed(action_type)
            
            # Monitor for detection before action
            detection_indicators = []
            if page:
                detection_indicators = await self.detection_monitor.monitor_page_for_detection(page)
            
            # Take break if risk is high
            if self.detection_monitor.should_take_break():
                break_time = random.uniform(30, 300)  # 30 seconds to 5 minutes
                logging.info(f"Taking precautionary break for {break_time:.1f} seconds")
                await asyncio.sleep(break_time)
                self.session_stats['breaks_taken'] += 1
            
            # Add pre-action delay
            await self.behavior_simulator.human_delay(0.5, 2.0)
            
            # Simulate mouse movement before action
            if page and action_type in [ActionType.CLICK, ActionType.SCROLL]:
                await self.behavior_simulator.simulate_mouse_movement(page)
            
            # Execute the actual action
            result = await action_func(**kwargs)
            
            # Record successful action
            duration = time.time() - start_time
            self.rate_limiter.record_action(
                action_type, duration, True, 
                page.url if page else "", 
                {"detection_indicators": detection_indicators}
            )
            
            # Post-action delay
            await self.behavior_simulator.human_delay(0.3, 1.5)
            
            # Monitor for detection after action
            if page:
                post_detection = await self.detection_monitor.monitor_page_for_detection(page)
                if post_detection:
                    logging.warning(f"Detection indicators after action: {post_detection}")
            
            self.session_stats['total_actions'] += 1
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            self.rate_limiter.record_action(
                action_type, duration, False,
                page.url if page else "",
                {"error": str(e)}
            )
            
            # Longer delay after errors
            await self.behavior_simulator.human_delay(2.0, 5.0)
            raise e
    
    async def safe_navigate(self, page: Page, url: str, **kwargs) -> bool:
        """Safely navigate to a URL"""
        async def navigate():
            await page.goto(url, wait_until='domcontentloaded', timeout=30000, **kwargs)
            return True
        
        return await self.safe_action(ActionType.PAGE_LOAD, navigate, page)
    
    async def safe_click(self, page: Page, selector: str, **kwargs) -> None:
        """Safely click an element"""
        async def click():
            element = page.locator(selector)
            await element.click(**kwargs)
        
        await self.safe_action(ActionType.CLICK, click, page)
    
    async def safe_scroll(self, page: Page, distance: int = None) -> None:
        """Safely scroll the page"""
        async def scroll():
            await self.behavior_simulator.simulate_scrolling(page, distance)
        
        await self.safe_action(ActionType.SCROLL, scroll, page)
    
    async def safe_type(self, page: Page, selector: str, text: str, **kwargs) -> None:
        """Safely type text into an element"""
        async def type_text():
            element = page.locator(selector)
            await element.fill(text, **kwargs)
            # Simulate natural typing delay
            await self.behavior_simulator.human_delay(0.1, 0.3)
        
        await self.safe_action(ActionType.TYPE, type_text, page)
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get comprehensive session statistics"""
        current_time = time.time()
        session_duration = current_time - self.session_stats['start_time']
        
        stats = {
            'session_duration_minutes': session_duration / 60,
            'total_actions': self.session_stats['total_actions'],
            'actions_per_minute': self.session_stats['total_actions'] / (session_duration / 60) if session_duration > 0 else 0,
            'breaks_taken': self.session_stats['breaks_taken'],
            'current_risk_level': self.detection_monitor.get_current_risk_level(),
            'risk_score': self.detection_monitor.risk_score,
            'detection_events': len(self.detection_monitor.detection_events),
            'rate_limiter_stats': self.rate_limiter.get_usage_stats()
        }
        
        return stats
    
    def export_session_data(self, filepath: str):
        """Export session data for analysis"""
        export_data = {
            'session_stats': self.get_session_stats(),
            'action_history': [asdict(action) for action in self.rate_limiter.action_history],
            'detection_events': self.detection_monitor.detection_events,
            'exported_at': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logging.info(f"Session data exported to {filepath}")