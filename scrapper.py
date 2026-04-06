import asyncio
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import concurrent.futures


class AsyncWebScraper:
    """Async web scraper that extracts text, images, and other content."""

    def __init__(
        self,
        chunk_size: int = 700,
        headless: bool = True,
        timeout: int = 10,
        extract_images: bool = True,
    ):
        """
        Initialize the scraper.

        Args:
            chunk_size: Maximum characters per chunk
            headless: Run browser in headless mode
            timeout: Page load timeout in seconds
            extract_images: Whether to extract image URLs
        """
        self.chunk_size = chunk_size
        self.headless = headless
        self.timeout = timeout
        self.extract_images = extract_images
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=3)

    def _create_driver(self) -> webdriver.Chrome:
        """Create a Chrome WebDriver instance with optimized settings."""
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        return webdriver.Chrome(options=options)

    def _extract_images(
        self, driver: webdriver.Chrome, base_url: str
    ) -> List[Dict[str, str]]:
        """Extract image URLs and their attributes from the page."""
        images = []

        try:
            img_elements = driver.find_elements(By.TAG_NAME, "img")

            for img in img_elements:
                try:
                    src = img.get_attribute("src")
                    alt = img.get_attribute("alt") or ""
                    title = img.get_attribute("title") or ""

                    if src:
                        # Convert relative URLs to absolute URLs
                        if src.startswith(("http://", "https://")):
                            absolute_url = src
                        else:
                            absolute_url = urljoin(base_url, src)

                        # Filter out common non-content images
                        if not self._is_content_image(
                            absolute_url, alt, title
                        ):
                            continue

                        images.append(
                            {
                                "url": absolute_url,
                                "alt": alt.strip(),
                                "title": title.strip(),
                                "width": img.get_attribute("width") or "",
                                "height": img.get_attribute("height") or "",
                            }
                        )

                except Exception as e:
                    continue  # Skip problematic images

        except Exception as e:
            print(f"Error extracting images: {str(e)}")

        return images

    def _is_content_image(self, url: str, alt: str, title: str) -> bool:
        """Filter out non-content images like ads, tracking pixels, icons."""
        url_lower = url.lower()
        alt_lower = alt.lower()

        # Skip tracking pixels and small images
        if any(
            term in url_lower
            for term in ["pixel", "tracker", "analytics", "beacon"]
        ):
            return False

        # Skip common ad networks
        if any(
            domain in url_lower
            for domain in [
                "doubleclick",
                "googlesyndication",
                "facebook.com/tr",
            ]
        ):
            return False

        # Skip very small images (likely icons or spacers)
        if any(term in url_lower for term in ["1x1", "spacer", "blank"]):
            return False

        # Skip common icon formats in URLs
        if url_lower.endswith((".ico", ".svg")) and any(
            term in url_lower for term in ["icon", "logo", "favicon"]
        ):
            return False

        return True

    def _extract_title(self, driver: webdriver.Chrome) -> str:
        """Extract title from title tag or h1 tag."""
        title = ""
        
        try:
            # Try title tag first
            title_element = driver.find_element(By.TAG_NAME, "title")
            if title_element:
                title = title_element.get_attribute("innerHTML").strip()
        except:
            pass
            
        # If no title or empty, try h1 tag
        if not title:
            try:
                h1_elements = driver.find_elements(By.TAG_NAME, "h1")
                if h1_elements:
                    title = h1_elements[0].text.strip()
            except:
                pass
                
        return title

    def _extract_meta_description(self, driver: webdriver.Chrome) -> str:
        """Extract meta description or intro paragraph."""
        description = ""
        
        try:
            # Try meta description first
            meta_desc = driver.find_element(By.CSS_SELECTOR, "meta[name='description']")
            if meta_desc:
                description = meta_desc.get_attribute("content").strip()
        except:
            pass
            
        # If no meta description, try to find intro paragraph
        if not description:
            try:
                # Look for common intro selectors
                intro_selectors = [
                    ".intro", ".description", ".summary", ".excerpt",
                    "article p:first-of-type", ".content p:first-of-type",
                    "main p:first-of-type", "#content p:first-of-type"
                ]
                
                for selector in intro_selectors:
                    try:
                        intro_element = driver.find_element(By.CSS_SELECTOR, selector)
                        if intro_element and intro_element.text.strip():
                            description = intro_element.text.strip()
                            # Limit description length
                            if len(description) > 300:
                                description = description[:297] + "..."
                            break
                    except:
                        continue
            except:
                pass
                
        return description

    def _extract_main_content(self, driver: webdriver.Chrome) -> str:
        """Extract all text content from the body tag."""
        content = ""
        
        try:
            # Get all text from the body tag
            content = driver.find_element(By.TAG_NAME, "body").text.strip()
        except:
            # Fallback if body extraction fails
            try:
                content = driver.page_source
            except:
                content = ""
                
        # Clean up the content - normalize whitespace
        content = " ".join(content.split())
        return content

    def _extract_extra_data(self, driver: webdriver.Chrome) -> Dict[str, Any]:
        """Extract additional metadata like author, publish date, tags, tables."""
        extra_data = {}
        
        # Extract author
        try:
            author_selectors = [
                "meta[name='author']", ".author", ".byline", "[rel='author']",
                ".post-author", ".article-author", "meta[property='article:author']"
            ]
            
            for selector in author_selectors:
                try:
                    if selector.startswith("meta"):
                        element = driver.find_element(By.CSS_SELECTOR, selector)
                        extra_data["author"] = element.get_attribute("content").strip()
                    else:
                        element = driver.find_element(By.CSS_SELECTOR, selector)
                        extra_data["author"] = element.text.strip()
                    
                    if extra_data.get("author"):
                        break
                except:
                    continue
        except:
            pass
            
        # Extract publish date
        try:
            date_selectors = [
                "meta[property='article:published_time']",
                "meta[name='publish_date']",
                "meta[name='date']",
                "time[datetime]",
                ".publish-date",
                ".post-date",
                ".date"
            ]
            
            for selector in date_selectors:
                try:
                    element = driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if selector.startswith("meta"):
                        date_text = element.get_attribute("content")
                    elif selector == "time[datetime]":
                        date_text = element.get_attribute("datetime")
                    else:
                        date_text = element.text.strip()
                    
                    if date_text:
                        extra_data["publish_date"] = date_text.strip()
                        break
                except:
                    continue
        except:
            pass
            
        # Extract tags/keywords
        try:
            # Meta keywords
            try:
                keywords_meta = driver.find_element(By.CSS_SELECTOR, "meta[name='keywords']")
                if keywords_meta:
                    keywords = keywords_meta.get_attribute("content").strip()
                    extra_data["tags"] = [tag.strip() for tag in keywords.split(",") if tag.strip()]
            except:
                pass
                
            # Article tags
            if "tags" not in extra_data:
                try:
                    tag_selectors = [".tags a", ".tag", ".categories a", ".label"]
                    tags = []
                    
                    for selector in tag_selectors:
                        try:
                            tag_elements = driver.find_elements(By.CSS_SELECTOR, selector)
                            for tag_elem in tag_elements:
                                tag_text = tag_elem.text.strip()
                                if tag_text and tag_text not in tags:
                                    tags.append(tag_text)
                        except:
                            continue
                            
                    if tags:
                        extra_data["tags"] = tags[:10]  # Limit to 10 tags
                except:
                    pass
        except:
            pass
            
        # Extract tables
        try:
            tables = driver.find_elements(By.TAG_NAME, "table")
            if tables:
                table_data = []
                for i, table in enumerate(tables[:5]):  # Limit to 5 tables
                    try:
                        # Get table headers
                        headers = []
                        header_cells = table.find_elements(By.CSS_SELECTOR, "th")
                        for cell in header_cells:
                            headers.append(cell.text.strip())
                            
                        # Get table rows
                        rows = []
                        row_elements = table.find_elements(By.CSS_SELECTOR, "tr")
                        for row in row_elements:
                            cells = row.find_elements(By.CSS_SELECTOR, "td")
                            if cells:
                                row_data = [cell.text.strip() for cell in cells]
                                rows.append(row_data)
                        
                        if headers or rows:
                            table_data.append({
                                "headers": headers,
                                "rows": rows[:10]  # Limit rows per table
                            })
                    except:
                        continue
                        
                if table_data:
                    extra_data["tables"] = table_data
        except:
            pass
            
        # Extract language
        try:
            html_element = driver.find_element(By.TAG_NAME, "html")
            lang = html_element.get_attribute("lang")
            if lang:
                extra_data["language"] = lang.strip()
        except:
            pass
            
        return extra_data

    def _scrape_url_sync(self, url: str) -> Dict[str, Any]:
        """Synchronous method to scrape a single URL and extract all required fields."""
        driver = self._create_driver()
        try:
            driver.set_page_load_timeout(self.timeout)
            driver.get(url)

            WebDriverWait(driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            # Extract all required fields
            title = self._extract_title(driver)
            description = self._extract_meta_description(driver)
            full_text = self._extract_main_content(driver)
            extra_data = self._extract_extra_data(driver)
            
            # Convert images to simple URL list for easier processing
            images = []
            if self.extract_images:
                image_data = self._extract_images(driver, url)
                images = [img["url"] for img in image_data]

            result = {
                "title": title,
                "images": images,
                "description": description,
                "full_text": full_text,
                "extra_data": extra_data
            }

            print(
                f"Scraped '{title[:50]}...' with {len(full_text)} characters and {len(images)} images from {url}"
            )
            return result

        except Exception as e:
            print(f"Error scraping {url}: {str(e)}")
            return {
                "title": "",
                "images": [],
                "description": "",
                "full_text": "",
                "extra_data": {}
            }
        finally:
            driver.quit()

    def _chunk_text(self, text: str) -> List[str]:
        """Split text into chunks of specified size, preserving word boundaries."""
        if not text:
            return []

        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0

        for word in words:
            word_length = len(word) + 1

            if current_length + word_length <= self.chunk_size:
                current_chunk.append(word)
                current_length += word_length
            else:
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_length = len(word)

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    async def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Scrape a single URL and return structured data for content generation.

        Args:
            url: The URL to scrape

        Returns:
            Dictionary containing scraped content in the format expected by the FastAPI service
        """
        loop = asyncio.get_event_loop()

        scraped_data = await loop.run_in_executor(
            self.executor, self._scrape_url_sync, url
        )

        # Return data in the format expected by the FastAPI service
        return scraped_data

    def close(self):
        """Close the thread pool executor."""
        self.executor.shutdown(wait=True)

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        self.close()


# Global scraper instance
_scraper = None


def scrape_url(url: str) -> Dict[str, Any]:
    """
    Simple synchronous function to scrape a URL.
    This is the function signature expected by the FastAPI service.
    
    Args:
        url: The URL to scrape
        
    Returns:
        Dictionary containing scraped data with keys:
        - title: Page title
        - images: List of image URLs  
        - description: Meta description or intro text
        - full_text: Main content text
        - extra_data: Additional metadata (author, date, tags, tables, etc.)
    """
    global _scraper
    
    if _scraper is None:
        _scraper = AsyncWebScraper(
            chunk_size=3000,  # Large chunks for content generation
            headless=True,
            timeout=15,
            extract_images=True
        )
    
    try:
        # Just use the synchronous scraping method directly - no loops needed!
        return _scraper._scrape_url_sync(url)
        
    except Exception as e:
        print(f"Error in scrape_url wrapper: {str(e)}")
        return {
            "title": "",
            "images": [],
            "description": "",
            "full_text": "",
            "extra_data": {"error": str(e)}
        }
