"""
LinkedIn Activity and Posts Crawler using Playwright
Extracts activity feed, posts, comments, and engagement data
"""

import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urlparse, parse_qs, urlencode

from playwright.async_api import Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from .linkedin_authenticator import LinkedInAuthenticator


class LinkedInActivityCrawler:
    def __init__(self, authenticator: LinkedInAuthenticator):
        self.auth = authenticator
        self.logger = logging.getLogger(__name__)
        
    async def extract_activity_feed(self, max_posts: int = 50) -> Dict[str, Any]:
        """Extract posts from LinkedIn activity feed"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to feed
            feed_url = "https://www.linkedin.com/feed/"
            if not await self.auth.navigate_to_url(feed_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            activity_data = {
                'feed_posts': [],
                'engagement_metrics': {},
                'content_analysis': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract posts from feed
            posts = await self._scroll_and_extract_posts(page, max_posts)
            activity_data['feed_posts'] = posts
            
            # Analyze engagement and content
            activity_data['engagement_metrics'] = self._analyze_engagement_metrics(posts)
            activity_data['content_analysis'] = self._analyze_content_themes(posts)
            
            return activity_data
            
        except Exception as e:
            self.logger.error(f"Error extracting activity feed: {e}")
            return {}
    
    async def extract_user_posts(self, profile_url: str, max_posts: int = 30) -> Dict[str, Any]:
        """Extract posts from a specific user's profile"""
        try:
            page = await self.auth.get_page()
            
            # Navigate to profile
            if not await self.auth.navigate_to_url(profile_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            # Navigate to Activity tab
            try:
                activity_tab = page.locator('a:has-text("Activity"), button:has-text("Activity")')
                if await activity_tab.is_visible(timeout=5000):
                    await activity_tab.click()
                    await self.auth.human_delay(2, 3)
                else:
                    # Try alternative selectors
                    alt_selectors = [
                        'a[href*="/detail/recent-activity/"]',
                        'button[data-test-id="activity-tab"]',
                        '.pv-profile-section__actions-inline a:has-text("See all activity")'
                    ]
                    for selector in alt_selectors:
                        try:
                            element = page.locator(selector)
                            if await element.is_visible(timeout=2000):
                                await element.click()
                                await self.auth.human_delay(2, 3)
                                break
                        except:
                            continue
            except:
                pass
            
            user_activity_data = {
                'profile_url': profile_url,
                'user_posts': [],
                'posting_patterns': {},
                'engagement_analysis': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract user's posts
            posts = await self._extract_user_activity_posts(page, max_posts)
            user_activity_data['user_posts'] = posts
            
            # Analyze posting patterns
            user_activity_data['posting_patterns'] = self._analyze_posting_patterns(posts)
            user_activity_data['engagement_analysis'] = self._analyze_user_engagement(posts)
            
            return user_activity_data
            
        except Exception as e:
            self.logger.error(f"Error extracting user posts from {profile_url}: {e}")
            return {}
    
    async def extract_post_details(self, post_url: str) -> Dict[str, Any]:
        """Extract detailed information from a specific post"""
        try:
            page = await self.auth.get_page()
            
            if not await self.auth.navigate_to_url(post_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            post_details = {
                'url': post_url,
                'post_content': {},
                'author_info': {},
                'engagement_data': {},
                'comments': [],
                'reactions': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract post content
            await self._extract_post_content(page, post_details)
            
            # Extract author information
            await self._extract_post_author(page, post_details)
            
            # Extract engagement data
            await self._extract_post_engagement(page, post_details)
            
            # Extract comments
            await self._extract_post_comments(page, post_details)
            
            return post_details
            
        except Exception as e:
            self.logger.error(f"Error extracting post details from {post_url}: {e}")
            return {}
    
    async def extract_company_posts(self, company_url: str, max_posts: int = 20) -> Dict[str, Any]:
        """Extract posts from a company page"""
        try:
            page = await self.auth.get_page()
            
            if not await self.auth.navigate_to_url(company_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            # Navigate to Posts tab
            try:
                posts_tab = page.locator('a:has-text("Posts"), button:has-text("Posts")')
                if await posts_tab.is_visible(timeout=5000):
                    await posts_tab.click()
                    await self.auth.human_delay(2, 3)
            except:
                pass
            
            company_activity_data = {
                'company_url': company_url,
                'company_posts': [],
                'content_strategy_analysis': {},
                'engagement_trends': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract company posts
            posts = await self._extract_company_activity_posts(page, max_posts)
            company_activity_data['company_posts'] = posts
            
            # Analyze content strategy
            company_activity_data['content_strategy_analysis'] = self._analyze_content_strategy(posts)
            company_activity_data['engagement_trends'] = self._analyze_company_engagement_trends(posts)
            
            return company_activity_data
            
        except Exception as e:
            self.logger.error(f"Error extracting company posts from {company_url}: {e}")
            return {}
    
    async def extract_hashtag_posts(self, hashtag: str, max_posts: int = 30) -> Dict[str, Any]:
        """Extract posts related to a specific hashtag"""
        try:
            page = await self.auth.get_page()
            
            # Search for hashtag
            search_url = f"https://www.linkedin.com/feed/hashtag/{hashtag.replace('#', '')}"
            if not await self.auth.navigate_to_url(search_url):
                return {}
            
            await page.wait_for_load_state('domcontentloaded')
            await self.auth.human_delay(2, 4)
            
            hashtag_data = {
                'hashtag': hashtag,
                'posts': [],
                'hashtag_metrics': {},
                'top_contributors': {},
                'scraped_at': datetime.now().isoformat()
            }
            
            # Extract hashtag posts
            posts = await self._scroll_and_extract_posts(page, max_posts, context='hashtag')
            hashtag_data['posts'] = posts
            
            # Analyze hashtag metrics
            hashtag_data['hashtag_metrics'] = self._analyze_hashtag_metrics(posts)
            hashtag_data['top_contributors'] = self._analyze_hashtag_contributors(posts)
            
            return hashtag_data
            
        except Exception as e:
            self.logger.error(f"Error extracting hashtag posts for {hashtag}: {e}")
            return {}
    
    async def _scroll_and_extract_posts(self, page: Page, max_posts: int, context: str = 'feed') -> List[Dict]:
        """Scroll and extract posts from feed"""
        posts = []
        seen_post_ids = set()
        
        try:
            # Wait for posts to load
            post_selectors = [
                '.feed-shared-update-v2',
                '.occludable-update',
                '.feed-shared-update-v2__content'
            ]
            
            # Try to wait for any of the post selectors
            for selector in post_selectors:
                try:
                    await page.wait_for_selector(selector, timeout=10000)
                    break
                except:
                    continue
            
            scroll_attempts = 0
            max_scroll_attempts = max_posts // 5  # Assuming ~5 posts per scroll
            
            while len(posts) < max_posts and scroll_attempts < max_scroll_attempts:
                # Extract currently visible posts
                post_elements = page.locator('.feed-shared-update-v2, .occludable-update')
                
                count = await post_elements.count()
                for i in range(count):
                    try:
                        post_element = post_elements.nth(i)
                        
                        # Extract post ID to avoid duplicates
                        post_id = await self._extract_post_id(post_element)
                        if not post_id or post_id in seen_post_ids:
                            continue
                        
                        seen_post_ids.add(post_id)
                        
                        # Extract post data
                        post_data = await self._extract_post_data(post_element)
                        if post_data:
                            post_data['post_id'] = post_id
                            post_data['context'] = context
                            posts.append(post_data)
                            
                        if len(posts) >= max_posts:
                            break
                            
                    except Exception as e:
                        self.logger.warning(f"Error extracting post {i}: {e}")
                        continue
                
                # Scroll to load more posts
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await self.auth.human_delay(2, 4)
                
                scroll_attempts += 1
                
                # Check if new content loaded
                new_count = await post_elements.count()
                if new_count == count and scroll_attempts > 3:
                    # Try a few more scrolls in case content is lazy-loading
                    break
            
            return posts[:max_posts]
            
        except Exception as e:
            self.logger.error(f"Error scrolling and extracting posts: {e}")
            return posts
    
    async def _extract_post_data(self, post_element) -> Optional[Dict]:
        """Extract data from a post element"""
        try:
            post_data = {
                'author': {},
                'content': {},
                'engagement': {},
                'metadata': {},
                'extracted_at': datetime.now().isoformat()
            }
            
            # Author information
            author_selectors = [
                '.feed-shared-actor__name',
                '.update-components-actor__name',
                '.feed-shared-update-v2__actor-name'
            ]
            post_data['author']['name'] = await self._get_text_from_element(post_element, author_selectors)
            
            # Author profile link
            author_link_selectors = [
                '.feed-shared-actor__name a',
                '.update-components-actor__name a',
                'a[data-test-id="actor-name"]'
            ]
            post_data['author']['profile_url'] = await self._get_attribute_from_element(
                post_element, author_link_selectors, 'href'
            )
            
            # Author headline/title
            headline_selectors = [
                '.feed-shared-actor__description',
                '.update-components-actor__description',
                '.feed-shared-actor__sub-description'
            ]
            post_data['author']['headline'] = await self._get_text_from_element(post_element, headline_selectors)
            
            # Author image
            avatar_selectors = [
                '.feed-shared-actor__avatar img',
                '.update-components-actor__avatar img',
                '.presence-entity__image'
            ]
            post_data['author']['avatar_url'] = await self._get_attribute_from_element(
                post_element, avatar_selectors, 'src'
            )
            
            # Post timestamp
            timestamp_selectors = [
                '.feed-shared-actor__sub-description time',
                '.update-components-actor__sub-description time',
                'time[data-test-id="post-timestamp"]'
            ]
            post_data['metadata']['timestamp'] = await self._get_attribute_from_element(
                post_element, timestamp_selectors, 'datetime'
            )
            
            # Relative time text
            time_text_selectors = [
                '.feed-shared-actor__sub-description time',
                '.update-components-actor__sub-description time'
            ]
            post_data['metadata']['relative_time'] = await self._get_text_from_element(
                post_element, time_text_selectors
            )
            
            # Post content text
            content_selectors = [
                '.feed-shared-text__text-view span[dir="ltr"]',
                '.feed-shared-update-v2__description span[dir="ltr"]',
                '.update-components-text span[dir="ltr"]'
            ]
            post_data['content']['text'] = await self._get_text_from_element(post_element, content_selectors)
            
            # Media attachments
            await self._extract_post_media(post_element, post_data)
            
            # Hashtags
            post_data['content']['hashtags'] = await self._extract_hashtags(post_element)
            
            # Mentions
            post_data['content']['mentions'] = await self._extract_mentions(post_element)
            
            # Engagement metrics
            await self._extract_post_engagement_metrics(post_element, post_data)
            
            # Post type
            post_data['metadata']['post_type'] = await self._determine_post_type(post_element)
            
            # External link
            link_selectors = [
                '.feed-shared-external-video__meta a',
                '.feed-shared-article__meta a',
                'a[data-test-id="external-link"]'
            ]
            post_data['content']['external_link'] = await self._get_attribute_from_element(
                post_element, link_selectors, 'href'
            )
            
            return post_data if post_data['author']['name'] else None
            
        except Exception as e:
            self.logger.warning(f"Error extracting post data: {e}")
            return None
    
    async def _extract_post_media(self, post_element, post_data: Dict):
        """Extract media attachments from post"""
        try:
            media_data = {
                'images': [],
                'videos': [],
                'documents': [],
                'carousels': []
            }
            
            # Images
            image_selectors = [
                '.feed-shared-image__container img',
                '.feed-shared-single-image img',
                '.update-components-image img'
            ]
            
            for selector in image_selectors:
                try:
                    images = post_element.locator(selector)
                    count = await images.count()
                    for i in range(count):
                        img_src = await images.nth(i).get_attribute('src')
                        img_alt = await images.nth(i).get_attribute('alt')
                        if img_src:
                            media_data['images'].append({
                                'url': img_src,
                                'alt_text': img_alt or '',
                                'type': 'image'
                            })
                except:
                    continue
            
            # Videos
            video_selectors = [
                '.feed-shared-video video',
                '.feed-shared-external-video',
                '.update-components-video'
            ]
            
            for selector in video_selectors:
                try:
                    videos = post_element.locator(selector)
                    if await videos.count() > 0:
                        # Extract video info
                        video_thumb_selectors = [
                            '.feed-shared-video__thumbnail img',
                            '.video-thumbnail img'
                        ]
                        thumbnail = await self._get_attribute_from_element(
                            post_element, video_thumb_selectors, 'src'
                        )
                        
                        media_data['videos'].append({
                            'thumbnail': thumbnail,
                            'type': 'video'
                        })
                except:
                    continue
            
            # Documents/PDFs
            doc_selectors = [
                '.feed-shared-document',
                '.feed-shared-article',
                '.document-share'
            ]
            
            for selector in doc_selectors:
                try:
                    docs = post_element.locator(selector)
                    if await docs.count() > 0:
                        doc_title = await self._get_text_from_element(
                            post_element, 
                            ['.feed-shared-document__title', '.document-title']
                        )
                        doc_link = await self._get_attribute_from_element(
                            post_element,
                            ['.feed-shared-document a', '.document-link a'],
                            'href'
                        )
                        
                        if doc_title or doc_link:
                            media_data['documents'].append({
                                'title': doc_title,
                                'url': doc_link,
                                'type': 'document'
                            })
                except:
                    continue
            
            # Carousel/Multiple images
            carousel_selectors = [
                '.feed-shared-images-carousel',
                '.feed-shared-carousel'
            ]
            
            for selector in carousel_selectors:
                try:
                    carousels = post_element.locator(selector)
                    if await carousels.count() > 0:
                        carousel_images = []
                        carousel_imgs = post_element.locator(f'{selector} img')
                        count = await carousel_imgs.count()
                        for i in range(count):
                            img_src = await carousel_imgs.nth(i).get_attribute('src')
                            if img_src:
                                carousel_images.append(img_src)
                        
                        if carousel_images:
                            media_data['carousels'].append({
                                'images': carousel_images,
                                'count': len(carousel_images),
                                'type': 'carousel'
                            })
                except:
                    continue
            
            post_data['content']['media'] = media_data
            
        except Exception as e:
            self.logger.warning(f"Error extracting post media: {e}")
    
    async def _extract_hashtags(self, post_element) -> List[str]:
        """Extract hashtags from post"""
        try:
            hashtags = []
            hashtag_selectors = [
                'a[href*="/feed/hashtag/"]',
                '.feed-shared-hashtag',
                'a:has-text("#")'
            ]
            
            for selector in hashtag_selectors:
                try:
                    hashtag_elements = post_element.locator(selector)
                    count = await hashtag_elements.count()
                    for i in range(count):
                        hashtag_text = await hashtag_elements.nth(i).inner_text()
                        if hashtag_text and hashtag_text.startswith('#'):
                            hashtags.append(hashtag_text.strip())
                except:
                    continue
            
            return list(set(hashtags))  # Remove duplicates
            
        except Exception as e:
            self.logger.warning(f"Error extracting hashtags: {e}")
            return []
    
    async def _extract_mentions(self, post_element) -> List[Dict]:
        """Extract mentions from post"""
        try:
            mentions = []
            mention_selectors = [
                'a[href*="/in/"]',
                '.feed-shared-mention',
                'a[data-test-id="mention"]'
            ]
            
            for selector in mention_selectors:
                try:
                    mention_elements = post_element.locator(selector)
                    count = await mention_elements.count()
                    for i in range(count):
                        mention_element = mention_elements.nth(i)
                        mention_text = await mention_element.inner_text()
                        mention_url = await mention_element.get_attribute('href')
                        
                        # Check if it's actually a mention (not just a regular link)
                        if mention_text and mention_url and '/in/' in mention_url:
                            mentions.append({
                                'name': mention_text.strip(),
                                'profile_url': mention_url
                            })
                except:
                    continue
            
            # Remove duplicates
            unique_mentions = []
            seen_urls = set()
            for mention in mentions:
                if mention['profile_url'] not in seen_urls:
                    unique_mentions.append(mention)
                    seen_urls.add(mention['profile_url'])
            
            return unique_mentions
            
        except Exception as e:
            self.logger.warning(f"Error extracting mentions: {e}")
            return []
    
    async def _extract_post_engagement_metrics(self, post_element, post_data: Dict):
        """Extract engagement metrics from post"""
        try:
            engagement = {
                'reactions': {},
                'comments': 0,
                'shares': 0,
                'total_reactions': 0
            }
            
            # Total reactions
            reaction_selectors = [
                '.feed-shared-social-action-bar__reaction-count',
                '.social-counts-reactions__count',
                'button[data-test-id="social-actions-reactions"] span'
            ]
            reactions_text = await self._get_text_from_element(post_element, reaction_selectors)
            engagement['total_reactions'] = self._extract_number_from_text(reactions_text)
            
            # Comments count
            comment_selectors = [
                '.feed-shared-social-action-bar__comment-count',
                '.social-counts-comments__count',
                'button[data-test-id="social-actions-comments"] span'
            ]
            comments_text = await self._get_text_from_element(post_element, comment_selectors)
            engagement['comments'] = self._extract_number_from_text(comments_text)
            
            # Shares/Reposts count
            share_selectors = [
                '.feed-shared-social-action-bar__share-count',
                '.social-counts-shares__count',
                'button[data-test-id="social-actions-shares"] span'
            ]
            shares_text = await self._get_text_from_element(post_element, share_selectors)
            engagement['shares'] = self._extract_number_from_text(shares_text)
            
            # Individual reaction types (if visible)
            try:
                reaction_types = post_element.locator('.reactions-icon')
                count = await reaction_types.count()
                for i in range(count):
                    reaction_element = reaction_types.nth(i)
                    reaction_type = await reaction_element.get_attribute('alt') or await reaction_element.get_attribute('aria-label')
                    if reaction_type:
                        engagement['reactions'][reaction_type.lower()] = 1  # Placeholder count
            except:
                pass
            
            post_data['engagement'] = engagement
            
        except Exception as e:
            self.logger.warning(f"Error extracting engagement metrics: {e}")
    
    async def _extract_post_id(self, post_element) -> Optional[str]:
        """Extract unique post ID"""
        try:
            # Try to get post ID from data attributes
            post_id_attrs = [
                'data-urn',
                'data-post-id',
                'data-update-id',
                'data-activity-urn'
            ]
            
            for attr in post_id_attrs:
                post_id = await post_element.get_attribute(attr)
                if post_id:
                    return post_id
            
            # Fallback: extract from any URN in the element
            urn_elements = post_element.locator('[data-urn]')
            if await urn_elements.count() > 0:
                urn = await urn_elements.first.get_attribute('data-urn')
                if urn:
                    return urn
            
            # Last resort: use timestamp + author name as ID
            timestamp = await self._get_attribute_from_element(
                post_element, 
                ['time[datetime]'], 
                'datetime'
            )
            author = await self._get_text_from_element(
                post_element, 
                ['.feed-shared-actor__name']
            )
            
            if timestamp and author:
                return f"{author}_{timestamp}".replace(' ', '_').replace(':', '_')
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Error extracting post ID: {e}")
            return None
    
    async def _determine_post_type(self, post_element) -> str:
        """Determine the type of post"""
        try:
            # Check for different post types based on content
            if await post_element.locator('.feed-shared-video').count() > 0:
                return 'video'
            elif await post_element.locator('.feed-shared-images-carousel').count() > 0:
                return 'carousel'
            elif await post_element.locator('.feed-shared-image').count() > 0:
                return 'image'
            elif await post_element.locator('.feed-shared-document').count() > 0:
                return 'document'
            elif await post_element.locator('.feed-shared-article').count() > 0:
                return 'article'
            elif await post_element.locator('.feed-shared-poll').count() > 0:
                return 'poll'
            elif await post_element.locator('.feed-shared-celebration').count() > 0:
                return 'celebration'
            elif await post_element.locator('.feed-shared-job-posting').count() > 0:
                return 'job_posting'
            else:
                return 'text'
                
        except Exception as e:
            self.logger.warning(f"Error determining post type: {e}")
            return 'unknown'
    
    async def _extract_user_activity_posts(self, page: Page, max_posts: int) -> List[Dict]:
        """Extract posts from user activity page"""
        try:
            # Similar to feed extraction but for user activity
            return await self._scroll_and_extract_posts(page, max_posts, context='user_activity')
        except Exception as e:
            self.logger.error(f"Error extracting user activity posts: {e}")
            return []
    
    async def _extract_company_activity_posts(self, page: Page, max_posts: int) -> List[Dict]:
        """Extract posts from company page"""
        try:
            return await self._scroll_and_extract_posts(page, max_posts, context='company_activity')
        except Exception as e:
            self.logger.error(f"Error extracting company activity posts: {e}")
            return []
    
    async def _extract_post_content(self, page: Page, post_details: Dict):
        """Extract detailed post content"""
        try:
            content = {}
            
            # Post text
            text_selectors = [
                '.feed-shared-text__text-view span[dir="ltr"]',
                '.feed-shared-update-v2__description span[dir="ltr"]'
            ]
            content['text'] = await self._get_text_by_selectors(page, text_selectors)
            
            # Extract media using the existing method
            post_element = page.locator('.feed-shared-update-v2').first
            await self._extract_post_media(post_element, {'content': content})
            
            # Hashtags and mentions
            content['hashtags'] = await self._extract_hashtags(post_element)
            content['mentions'] = await self._extract_mentions(post_element)
            
            post_details['post_content'] = content
            
        except Exception as e:
            self.logger.error(f"Error extracting post content: {e}")
    
    async def _extract_post_author(self, page: Page, post_details: Dict):
        """Extract post author information"""
        try:
            author = {}
            
            # Author name
            name_selectors = [
                '.feed-shared-actor__name',
                '.update-components-actor__name'
            ]
            author['name'] = await self._get_text_by_selectors(page, name_selectors)
            
            # Author profile URL
            profile_selectors = [
                '.feed-shared-actor__name a',
                '.update-components-actor__name a'
            ]
            author['profile_url'] = await self._get_attribute_by_selectors(page, profile_selectors, 'href')
            
            # Author headline
            headline_selectors = [
                '.feed-shared-actor__description',
                '.update-components-actor__description'
            ]
            author['headline'] = await self._get_text_by_selectors(page, headline_selectors)
            
            post_details['author_info'] = author
            
        except Exception as e:
            self.logger.error(f"Error extracting post author: {e}")
    
    async def _extract_post_engagement(self, page: Page, post_details: Dict):
        """Extract detailed post engagement"""
        try:
            post_element = page.locator('.feed-shared-update-v2').first
            engagement_data = {}
            await self._extract_post_engagement_metrics(post_element, {'engagement': engagement_data})
            post_details['engagement_data'] = engagement_data
        except Exception as e:
            self.logger.error(f"Error extracting post engagement: {e}")
    
    async def _extract_post_comments(self, page: Page, post_details: Dict):
        """Extract comments from post"""
        try:
            comments = []
            
            # Try to expand comments if they're collapsed
            try:
                show_comments_button = page.locator('button:has-text("Show"), button:has-text("View")')
                if await show_comments_button.is_visible(timeout=3000):
                    await show_comments_button.click()
                    await self.auth.human_delay(1, 2)
            except:
                pass
            
            # Extract comment elements
            comment_elements = page.locator('.comments-comment-item, .feed-shared-comment')
            count = await comment_elements.count()
            
            for i in range(min(count, 20)):  # Limit to 20 comments
                try:
                    comment_element = comment_elements.nth(i)
                    
                    comment_data = {
                        'author': {},
                        'content': '',
                        'timestamp': '',
                        'reactions': 0
                    }
                    
                    # Comment author
                    author_selectors = [
                        '.comments-post-meta__name',
                        '.feed-shared-comment__actor-name'
                    ]
                    comment_data['author']['name'] = await self._get_text_from_element(
                        comment_element, author_selectors
                    )
                    
                    # Comment content
                    content_selectors = [
                        '.comments-comment-item__main-content',
                        '.feed-shared-comment__text'
                    ]
                    comment_data['content'] = await self._get_text_from_element(
                        comment_element, content_selectors
                    )
                    
                    # Comment timestamp
                    time_selectors = [
                        '.comments-comment-item__timestamp',
                        '.feed-shared-comment__timestamp'
                    ]
                    comment_data['timestamp'] = await self._get_text_from_element(
                        comment_element, time_selectors
                    )
                    
                    # Comment reactions
                    reaction_selectors = [
                        '.comments-comment-social-bar__reactions-count',
                        '.feed-shared-comment__reactions-count'
                    ]
                    reactions_text = await self._get_text_from_element(
                        comment_element, reaction_selectors
                    )
                    comment_data['reactions'] = self._extract_number_from_text(reactions_text)
                    
                    if comment_data['content']:
                        comments.append(comment_data)
                        
                except Exception as e:
                    self.logger.warning(f"Error extracting comment {i}: {e}")
                    continue
            
            post_details['comments'] = comments
            
        except Exception as e:
            self.logger.error(f"Error extracting post comments: {e}")
    
    # Analysis methods
    def _analyze_engagement_metrics(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze engagement metrics across posts"""
        try:
            if not posts:
                return {}
            
            total_reactions = sum(post.get('engagement', {}).get('total_reactions', 0) for post in posts)
            total_comments = sum(post.get('engagement', {}).get('comments', 0) for post in posts)
            total_shares = sum(post.get('engagement', {}).get('shares', 0) for post in posts)
            
            return {
                'total_posts_analyzed': len(posts),
                'total_reactions': total_reactions,
                'total_comments': total_comments,
                'total_shares': total_shares,
                'avg_reactions_per_post': total_reactions / len(posts),
                'avg_comments_per_post': total_comments / len(posts),
                'avg_shares_per_post': total_shares / len(posts),
                'engagement_rate': (total_reactions + total_comments + total_shares) / len(posts)
            }
        except Exception as e:
            self.logger.error(f"Error analyzing engagement metrics: {e}")
            return {}
    
    def _analyze_content_themes(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze content themes from posts"""
        try:
            themes = {
                'hashtags_frequency': {},
                'content_types': {},
                'mention_frequency': {},
                'media_usage': {'images': 0, 'videos': 0, 'documents': 0, 'carousels': 0}
            }
            
            for post in posts:
                # Analyze hashtags
                hashtags = post.get('content', {}).get('hashtags', [])
                for hashtag in hashtags:
                    themes['hashtags_frequency'][hashtag] = themes['hashtags_frequency'].get(hashtag, 0) + 1
                
                # Analyze post types
                post_type = post.get('metadata', {}).get('post_type', 'unknown')
                themes['content_types'][post_type] = themes['content_types'].get(post_type, 0) + 1
                
                # Analyze mentions
                mentions = post.get('content', {}).get('mentions', [])
                for mention in mentions:
                    name = mention.get('name', '')
                    if name:
                        themes['mention_frequency'][name] = themes['mention_frequency'].get(name, 0) + 1
                
                # Analyze media usage
                media = post.get('content', {}).get('media', {})
                for media_type in themes['media_usage'].keys():
                    if media.get(media_type) and len(media[media_type]) > 0:
                        themes['media_usage'][media_type] += 1
            
            # Get top hashtags and mentions
            themes['top_hashtags'] = sorted(
                themes['hashtags_frequency'].items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            themes['top_mentions'] = sorted(
                themes['mention_frequency'].items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            return themes
            
        except Exception as e:
            self.logger.error(f"Error analyzing content themes: {e}")
            return {}
    
    def _analyze_posting_patterns(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze posting patterns for a user"""
        try:
            patterns = {
                'posting_frequency': {},
                'time_analysis': {'hours': {}, 'days': {}},
                'content_consistency': {},
                'engagement_trends': []
            }
            
            # Analyze posting times and frequency
            posting_dates = []
            for post in posts:
                timestamp = post.get('metadata', {}).get('timestamp')
                if timestamp:
                    try:
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        posting_dates.append(dt)
                        
                        # Hour analysis
                        hour = dt.hour
                        patterns['time_analysis']['hours'][hour] = patterns['time_analysis']['hours'].get(hour, 0) + 1
                        
                        # Day analysis
                        day = dt.strftime('%A')
                        patterns['time_analysis']['days'][day] = patterns['time_analysis']['days'].get(day, 0) + 1
                        
                    except:
                        continue
            
            # Calculate posting frequency
            if len(posting_dates) >= 2:
                date_range = max(posting_dates) - min(posting_dates)
                if date_range.days > 0:
                    patterns['posting_frequency']['posts_per_day'] = len(posts) / date_range.days
                else:
                    patterns['posting_frequency']['posts_per_day'] = len(posts)
            
            # Find most active hours and days
            if patterns['time_analysis']['hours']:
                most_active_hour = max(patterns['time_analysis']['hours'], key=patterns['time_analysis']['hours'].get)
                patterns['most_active_hour'] = most_active_hour
            
            if patterns['time_analysis']['days']:
                most_active_day = max(patterns['time_analysis']['days'], key=patterns['time_analysis']['days'].get)
                patterns['most_active_day'] = most_active_day
            
            return patterns
            
        except Exception as e:
            self.logger.error(f"Error analyzing posting patterns: {e}")
            return {}
    
    def _analyze_user_engagement(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze user engagement patterns"""
        try:
            engagement_analysis = {
                'average_engagement': {},
                'best_performing_posts': [],
                'engagement_trend': 'stable'
            }
            
            # Calculate averages
            if posts:
                total_reactions = sum(post.get('engagement', {}).get('total_reactions', 0) for post in posts)
                total_comments = sum(post.get('engagement', {}).get('comments', 0) for post in posts)
                total_shares = sum(post.get('engagement', {}).get('shares', 0) for post in posts)
                
                engagement_analysis['average_engagement'] = {
                    'reactions': total_reactions / len(posts),
                    'comments': total_comments / len(posts),
                    'shares': total_shares / len(posts)
                }
                
                # Find best performing posts
                posts_with_engagement = []
                for post in posts:
                    engagement = post.get('engagement', {})
                    total_engagement = (
                        engagement.get('total_reactions', 0) +
                        engagement.get('comments', 0) +
                        engagement.get('shares', 0)
                    )
                    posts_with_engagement.append((post, total_engagement))
                
                # Sort by engagement and get top 3
                posts_with_engagement.sort(key=lambda x: x[1], reverse=True)
                engagement_analysis['best_performing_posts'] = [
                    {
                        'content_preview': post[0].get('content', {}).get('text', '')[:100] + '...',
                        'engagement_score': post[1],
                        'post_type': post[0].get('metadata', {}).get('post_type', 'unknown')
                    }
                    for post in posts_with_engagement[:3]
                ]
            
            return engagement_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing user engagement: {e}")
            return {}
    
    def _analyze_content_strategy(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze company content strategy"""
        try:
            strategy_analysis = {
                'content_mix': {},
                'posting_consistency': {},
                'audience_engagement_strategy': {},
                'brand_messaging_themes': []
            }
            
            # Content type distribution
            content_types = {}
            for post in posts:
                post_type = post.get('metadata', {}).get('post_type', 'unknown')
                content_types[post_type] = content_types.get(post_type, 0) + 1
            
            strategy_analysis['content_mix'] = content_types
            
            # Hashtag strategy
            all_hashtags = []
            for post in posts:
                hashtags = post.get('content', {}).get('hashtags', [])
                all_hashtags.extend(hashtags)
            
            hashtag_frequency = {}
            for hashtag in all_hashtags:
                hashtag_frequency[hashtag] = hashtag_frequency.get(hashtag, 0) + 1
            
            strategy_analysis['brand_messaging_themes'] = sorted(
                hashtag_frequency.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
            
            return strategy_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing content strategy: {e}")
            return {}
    
    def _analyze_company_engagement_trends(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze company engagement trends"""
        try:
            trends = {
                'engagement_by_content_type': {},
                'trending_topics': {},
                'audience_response_patterns': {}
            }
            
            # Engagement by content type
            for post in posts:
                post_type = post.get('metadata', {}).get('post_type', 'unknown')
                engagement = post.get('engagement', {})
                total_engagement = (
                    engagement.get('total_reactions', 0) +
                    engagement.get('comments', 0) +
                    engagement.get('shares', 0)
                )
                
                if post_type not in trends['engagement_by_content_type']:
                    trends['engagement_by_content_type'][post_type] = {'total': 0, 'count': 0}
                
                trends['engagement_by_content_type'][post_type]['total'] += total_engagement
                trends['engagement_by_content_type'][post_type]['count'] += 1
            
            # Calculate averages
            for post_type, data in trends['engagement_by_content_type'].items():
                if data['count'] > 0:
                    data['average'] = data['total'] / data['count']
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing company engagement trends: {e}")
            return {}
    
    def _analyze_hashtag_metrics(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze hashtag performance metrics"""
        try:
            metrics = {
                'total_posts': len(posts),
                'avg_engagement_per_post': 0,
                'top_contributors': {},
                'content_themes': {},
                'engagement_distribution': {}
            }
            
            total_engagement = 0
            for post in posts:
                engagement = post.get('engagement', {})
                post_engagement = (
                    engagement.get('total_reactions', 0) +
                    engagement.get('comments', 0) +
                    engagement.get('shares', 0)
                )
                total_engagement += post_engagement
                
                # Track contributors
                author = post.get('author', {}).get('name', '')
                if author:
                    metrics['top_contributors'][author] = metrics['top_contributors'].get(author, 0) + 1
            
            if len(posts) > 0:
                metrics['avg_engagement_per_post'] = total_engagement / len(posts)
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error analyzing hashtag metrics: {e}")
            return {}
    
    def _analyze_hashtag_contributors(self, posts: List[Dict]) -> Dict[str, Any]:
        """Analyze top contributors to hashtag"""
        try:
            contributors = {}
            
            for post in posts:
                author_name = post.get('author', {}).get('name', '')
                author_url = post.get('author', {}).get('profile_url', '')
                
                if author_name:
                    if author_name not in contributors:
                        contributors[author_name] = {
                            'post_count': 0,
                            'total_engagement': 0,
                            'profile_url': author_url
                        }
                    
                    contributors[author_name]['post_count'] += 1
                    
                    engagement = post.get('engagement', {})
                    post_engagement = (
                        engagement.get('total_reactions', 0) +
                        engagement.get('comments', 0) +
                        engagement.get('shares', 0)
                    )
                    contributors[author_name]['total_engagement'] += post_engagement
            
            # Sort by post count
            top_contributors = sorted(
                contributors.items(),
                key=lambda x: x[1]['post_count'],
                reverse=True
            )[:10]
            
            return {
                'top_contributors': top_contributors,
                'total_unique_contributors': len(contributors)
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing hashtag contributors: {e}")
            return {}
    
    # Helper methods
    async def _get_text_from_element(self, element, selectors: List[str]) -> str:
        for selector in selectors:
            try:
                child = element.locator(selector)
                if await child.is_visible(timeout=1000):
                    text = await child.inner_text()
                    if text and text.strip():
                        return text.strip()
            except:
                continue
        return ""
    
    async def _get_attribute_from_element(self, element, selectors: List[str], attribute: str) -> str:
        for selector in selectors:
            try:
                child = element.locator(selector)
                if await child.is_visible(timeout=1000):
                    attr = await child.get_attribute(attribute)
                    if attr:
                        return attr
            except:
                continue
        return ""
    
    async def _get_text_by_selectors(self, page: Page, selectors: List[str]) -> str:
        for selector in selectors:
            try:
                element = page.locator(selector)
                if await element.is_visible(timeout=2000):
                    text = await element.inner_text()
                    if text and text.strip():
                        return text.strip()
            except:
                continue
        return ""
    
    async def _get_attribute_by_selectors(self, page: Page, selectors: List[str], attribute: str) -> str:
        for selector in selectors:
            try:
                element = page.locator(selector)
                if await element.is_visible(timeout=2000):
                    attr = await element.get_attribute(attribute)
                    if attr:
                        return attr
            except:
                continue
        return ""
    
    def _extract_number_from_text(self, text: str) -> int:
        if not text:
            return 0
        
        text = text.lower().replace(',', '').strip()
        numbers = re.findall(r'[\d.]+', text)
        if not numbers:
            return 0
        
        num = float(numbers[0])
        
        if 'k' in text:
            num *= 1000
        elif 'm' in text:
            num *= 1000000
        
        return int(num)