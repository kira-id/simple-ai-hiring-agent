"""
LinkedIn Authenticator using Playwright
Handles secure login and session management for LinkedIn crawling
"""

import asyncio
import json
import logging
import os
import random
import time
from typing import Optional, Dict, Any

from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError


class LinkedInAuthenticator:
    def __init__(self, email: str, password: str, session_dir: str = "./linkedin_sessions"):
        self.email = email
        self.password = password
        self.session_dir = session_dir
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.is_authenticated = False
        
        # Create session directory
        os.makedirs(session_dir, exist_ok=True)
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(level=logging.INFO)
        
    async def __aenter__(self):
        await self.start_browser()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
        
    async def start_browser(self):
        """Initialize browser with stealth settings"""
        playwright = await async_playwright().start()
        
        # Launch browser with stealth settings
        self.browser = await playwright.chromium.launch(
            headless=False,  # Set to True for production
            args=[
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--disable-extensions-except=/path/to/extension',
                '--disable-extensions',
                '--disable-plugins-discovery',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--no-first-run',
                '--no-default-browser-check',
                '--disable-default-apps',
                '--disable-popup-blocking'
            ]
        )
        
        # Create context with session persistence
        session_file = os.path.join(self.session_dir, f"{self.email.replace('@', '_').replace('.', '_')}.json")
        
        if os.path.exists(session_file):
            # Load existing session
            with open(session_file, 'r') as f:
                storage_state = json.load(f)
            self.context = await self.browser.new_context(
                storage_state=storage_state,
                viewport={'width': 1366, 'height': 768},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
        else:
            # Create new context
            self.context = await self.browser.new_context(
                viewport={'width': 1366, 'height': 768},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
        
        # Add stealth scripts
        await self.context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            // Remove chrome automation indicators
            delete navigator.__proto__.webdriver;
            
            // Mock languages and plugins
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
            
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
        """)
        
        self.page = await self.context.new_page()
        
        # Set extra HTTP headers
        await self.page.set_extra_http_headers({
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
    async def login(self) -> bool:
        """Perform LinkedIn login"""
        try:
            self.logger.info("Starting LinkedIn login process...")
            
            # Navigate to LinkedIn login
            await self.page.goto('https://www.linkedin.com/login', wait_until='domcontentloaded')
            await self.human_delay()
            
            # Check if already logged in
            if await self.is_logged_in():
                self.logger.info("Already logged in!")
                self.is_authenticated = True
                return True
            
            # Fill login form
            await self.page.fill('input[name="session_key"]', self.email)
            await self.human_delay(0.5, 1.5)
            
            await self.page.fill('input[name="session_password"]', self.password)
            await self.human_delay(0.5, 1.5)
            
            # Submit login form
            await self.page.click('button[type="submit"]')
            await self.human_delay(2, 4)
            
            # Handle potential challenges
            await self.handle_login_challenges()
            
            # Verify login success
            if await self.is_logged_in():
                self.logger.info("Login successful!")
                self.is_authenticated = True
                
                # Save session state
                await self.save_session()
                return True
            else:
                self.logger.error("Login failed!")
                return False
                
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return False
    
    async def handle_login_challenges(self):
        """Handle various login challenges (2FA, captcha, etc.)"""
        try:
            # Wait for page to load and check for challenges
            await self.page.wait_for_load_state('domcontentloaded')
            await self.human_delay(2, 3)
            
            # Check for 2FA challenge
            if await self.page.locator('input[name="pin"]').is_visible():
                self.logger.info("2FA challenge detected")
                pin = input("Enter 2FA code: ")
                await self.page.fill('input[name="pin"]', pin)
                await self.page.click('button[type="submit"]')
                await self.human_delay(2, 4)
            
            # Check for email verification
            elif await self.page.locator('input[name="email_pin"]').is_visible():
                self.logger.info("Email verification challenge detected")
                pin = input("Enter email verification code: ")
                await self.page.fill('input[name="email_pin"]', pin)
                await self.page.click('button[type="submit"]')
                await self.human_delay(2, 4)
            
            # Check for phone verification
            elif await self.page.locator('input[name="phone_pin"]').is_visible():
                self.logger.info("Phone verification challenge detected")
                pin = input("Enter phone verification code: ")
                await self.page.fill('input[name="phone_pin"]', pin)
                await self.page.click('button[type="submit"]')
                await self.human_delay(2, 4)
            
            # Check for captcha (manual intervention required)
            elif await self.page.locator('[data-test-id="captcha"]').is_visible():
                self.logger.warning("Captcha detected - manual intervention required")
                input("Please solve the captcha and press Enter to continue...")
                
        except PlaywrightTimeoutError:
            # No challenges detected, continue
            pass
        except Exception as e:
            self.logger.warning(f"Error handling login challenges: {e}")
    
    async def is_logged_in(self) -> bool:
        """Check if user is currently logged in"""
        try:
            # Wait for potential redirect
            await self.page.wait_for_load_state('domcontentloaded', timeout=10000)
            
            # Check for LinkedIn feed or profile indicators
            selectors_to_check = [
                'div[data-test-id="global-nav"]',
                '.global-nav',
                '[data-test-id="nav-top-card"]',
                '.feed-container',
                '.scaffold-layout'
            ]
            
            for selector in selectors_to_check:
                try:
                    if await self.page.locator(selector).is_visible(timeout=2000):
                        return True
                except:
                    continue
                    
            # Also check URL
            current_url = self.page.url
            if '/feed/' in current_url or '/in/' in current_url or 'linkedin.com/home' in current_url:
                return True
                
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking login status: {e}")
            return False
    
    async def save_session(self):
        """Save current session state"""
        try:
            session_file = os.path.join(self.session_dir, f"{self.email.replace('@', '_').replace('.', '_')}.json")
            storage_state = await self.context.storage_state()
            
            with open(session_file, 'w') as f:
                json.dump(storage_state, f, indent=2)
                
            self.logger.info(f"Session saved to {session_file}")
            
        except Exception as e:
            self.logger.error(f"Error saving session: {e}")
    
    async def human_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """Add human-like delay"""
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)
    
    async def get_page(self) -> Page:
        """Get the current page instance"""
        if not self.is_authenticated:
            await self.login()
        return self.page
    
    async def navigate_to_url(self, url: str) -> bool:
        """Navigate to a URL with error handling"""
        try:
            await self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await self.human_delay(1, 2)
            return True
        except Exception as e:
            self.logger.error(f"Error navigating to {url}: {e}")
            return False
    
    async def close(self):
        """Clean up resources"""
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
        except Exception as e:
            self.logger.error(f"Error closing browser: {e}")


# Example usage and testing
async def test_authenticator():
    """Test the LinkedIn authenticator"""
    email = input("Enter LinkedIn email: ")
    password = input("Enter LinkedIn password: ")
    
    async with LinkedInAuthenticator(email, password) as auth:
        success = await auth.login()
        if success:
            print("✅ Authentication successful!")
            
            # Test navigation
            page = await auth.get_page()
            await page.goto('https://www.linkedin.com/feed/')
            await auth.human_delay(2, 3)
            
            print("✅ Successfully navigated to feed")
        else:
            print("❌ Authentication failed!")


if __name__ == "__main__":
    asyncio.run(test_authenticator())