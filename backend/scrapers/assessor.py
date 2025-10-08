"""
Tax Assessor Scraping Module
Handles scraping property tax data from county assessor websites
"""

import asyncio
import re
from typing import Dict, List, Optional
from decimal import Decimal
import structlog
from playwright.async_api import async_playwright, Page, Browser
from fake_useragent import UserAgent

logger = structlog.get_logger()


class AssessorScraper:
    """Scrapes property tax information from county assessor websites"""

    def __init__(self):
        self.ua = UserAgent()
        self.browser: Optional[Browser] = None
        self.logger = logger.bind(scraper='assessor')

    async def __aenter__(self):
        """Context manager entry"""
        await self.start_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.close_browser()

    async def start_browser(self):
        """Start the browser instance"""
        if not self.browser:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            self.logger.info("Browser started")

    async def close_browser(self):
        """Close the browser instance"""
        if self.browser:
            await self.browser.close()
            self.browser = None
            self.logger.info("Browser closed")

    async def scrape_parcel(self, parcel_id: str, county: str, state: str) -> Dict:
        """
        Scrape tax data for a specific parcel

        Args:
            parcel_id: The parcel identification number
            county: County name
            state: State abbreviation

        Returns:
            Dictionary with parcel tax information
        """
        self.logger.info("Scraping parcel", parcel_id=parcel_id, county=county, state=state)

        if not self.browser:
            await self.start_browser()

        # Route to specific county scraper if available
        scraper_method = self._get_county_scraper(county, state)
        if scraper_method:
            return await scraper_method(parcel_id)

        # Generic scraping approach
        return await self._generic_assessor_scrape(parcel_id, county, state)

    def _get_county_scraper(self, county: str, state: str) -> Optional[callable]:
        """Get county-specific scraper method if available"""
        county_key = f"{county.lower()}_{state.lower()}"
        scrapers = {
            'sevier_ar': self._scrape_sevier_ar,
            'dallas_tx': self._scrape_dallas_tx,
            'los_angeles_ca': self._scrape_los_angeles_ca,
            'cook_il': self._scrape_cook_il,
            'maricopa_az': self._scrape_maricopa_az
        }
        return scrapers.get(county_key)

    async def _generic_assessor_scrape(self, parcel_id: str, county: str, state: str) -> Dict:
        """
        Generic assessor scraping approach for counties without specific scrapers

        Args:
            parcel_id: Parcel ID to search
            county: County name
            state: State abbreviation

        Returns:
            Dictionary with tax data
        """
        result = {
            'parcel_id': parcel_id,
            'county': county,
            'state': state,
            'market_value': 0,
            'assessed_value': 0,
            'taxes': 0,
            'tax_year': None,
            'owner': None,
            'address': None,
            'acreage': 0,
            'error': None
        }

        try:
            # Find the assessor website
            search_url = f"https://www.google.com/search?q={county}+county+{state}+assessor+parcel+search"

            context = await self.browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            # Search for assessor site
            await page.goto(search_url, wait_until='networkidle')
            await asyncio.sleep(2)  # Polite delay

            # Look for official assessor links
            assessor_links = await page.locator('a').filter(
                has_text=re.compile(r'assessor|property|tax|parcel', re.IGNORECASE)
            ).all()

            official_link = None
            for link in assessor_links[:5]:  # Check first 5 links
                href = await link.get_attribute('href')
                if href and '.gov' in href or 'county' in href.lower():
                    official_link = href
                    break

            if not official_link:
                self.logger.warning("Could not find official assessor site",
                                  county=county, state=state)
                result['error'] = 'Assessor site not found'
                await context.close()
                return result

            # Navigate to assessor site
            await page.goto(official_link, wait_until='networkidle')
            await asyncio.sleep(2)

            # Try to find parcel search
            search_input = await self._find_search_input(page)
            if search_input:
                await search_input.fill(parcel_id)
                await search_input.press('Enter')
                await page.wait_for_load_state('networkidle')
                await asyncio.sleep(3)

                # Extract tax data
                result.update(await self._extract_tax_data(page))

            await context.close()

        except Exception as e:
            self.logger.error("Generic scraping failed", error=str(e), parcel_id=parcel_id)
            result['error'] = str(e)

        return result

    async def _find_search_input(self, page: Page):
        """Find the parcel search input field"""
        selectors = [
            'input[placeholder*="parcel" i]',
            'input[placeholder*="property" i]',
            'input[placeholder*="address" i]',
            'input[name*="parcel" i]',
            'input[name*="search" i]',
            'input[type="search"]',
            '#parcel',
            '#search'
        ]

        for selector in selectors:
            try:
                element = page.locator(selector).first
                if await element.is_visible():
                    return element
            except:
                continue

        return None

    async def _extract_tax_data(self, page: Page) -> Dict:
        """Extract tax data from the page"""
        data = {}

        # Common patterns for tax data
        patterns = {
            'market_value': [
                r'market\s*value[:\s]*\$?([\d,]+)',
                r'fair\s*market[:\s]*\$?([\d,]+)',
                r'appraised\s*value[:\s]*\$?([\d,]+)'
            ],
            'assessed_value': [
                r'assessed\s*value[:\s]*\$?([\d,]+)',
                r'taxable\s*value[:\s]*\$?([\d,]+)'
            ],
            'taxes': [
                r'total\s*tax[:\s]*\$?([\d,]+\.?\d*)',
                r'tax\s*due[:\s]*\$?([\d,]+\.?\d*)',
                r'annual\s*tax[:\s]*\$?([\d,]+\.?\d*)'
            ],
            'owner': [
                r'owner[:\s]*([A-Za-z\s,&]+)',
                r'name[:\s]*([A-Za-z\s,&]+)'
            ],
            'acreage': [
                r'acres[:\s]*([\d.]+)',
                r'acreage[:\s]*([\d.]+)',
                r'lot\s*size[:\s]*([\d.]+)\s*acres'
            ]
        }

        page_text = await page.content()

        for field, field_patterns in patterns.items():
            for pattern in field_patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    value = match.group(1)
                    if field in ['market_value', 'assessed_value', 'taxes']:
                        # Convert to number
                        value = float(value.replace(',', '').replace('$', ''))
                        data[field] = value
                    elif field == 'acreage':
                        data[field] = float(value)
                    else:
                        data[field] = value.strip()
                    break

        # Try to find tax year
        year_match = re.search(r'(20\d{2})\s*tax', page_text, re.IGNORECASE)
        if year_match:
            data['tax_year'] = int(year_match.group(1))

        return data

    async def _scrape_sevier_ar(self, parcel_id: str) -> Dict:
        """
        Specific scraper for Sevier County, Arkansas

        This is an example of a county-specific scraper with known selectors
        """
        result = {
            'parcel_id': parcel_id,
            'county': 'Sevier',
            'state': 'AR',
            'market_value': 0,
            'assessed_value': 0,
            'taxes': 0,
            'tax_year': None,
            'owner': None,
            'address': None,
            'acreage': 0,
            'error': None
        }

        try:
            context = await self.browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            # Navigate to Sevier County Assessor (example URL)
            url = 'https://www.arcountydata.com/county.asp?county=Sevier'
            await page.goto(url, wait_until='networkidle')
            await asyncio.sleep(2)

            # Search for parcel
            search_input = await page.locator('#txtParcel').first
            if search_input:
                await search_input.fill(parcel_id)
                await page.locator('#btnSearch').click()
                await page.wait_for_load_state('networkidle')
                await asyncio.sleep(3)

                # Extract specific fields (these selectors would be specific to the site)
                try:
                    result['market_value'] = await self._extract_number(
                        page, '.market-value, td:has-text("Market Value") + td')
                    result['assessed_value'] = await self._extract_number(
                        page, '.assessed-value, td:has-text("Assessed Value") + td')
                    result['taxes'] = await self._extract_number(
                        page, '.total-tax, td:has-text("Total Tax") + td')
                    result['owner'] = await self._extract_text(
                        page, '.owner-name, td:has-text("Owner") + td')
                    result['acreage'] = await self._extract_number(
                        page, '.acres, td:has-text("Acres") + td')
                except Exception as e:
                    self.logger.warning("Failed to extract some fields", error=str(e))

            await context.close()

        except Exception as e:
            self.logger.error("Sevier AR scraping failed", error=str(e), parcel_id=parcel_id)
            result['error'] = str(e)

        return result

    async def _scrape_dallas_tx(self, parcel_id: str) -> Dict:
        """Specific scraper for Dallas County, Texas"""
        # Implementation for Dallas County
        return await self._generic_assessor_scrape(parcel_id, 'Dallas', 'TX')

    async def _scrape_los_angeles_ca(self, parcel_id: str) -> Dict:
        """Specific scraper for Los Angeles County, California"""
        # Implementation for LA County
        return await self._generic_assessor_scrape(parcel_id, 'Los Angeles', 'CA')

    async def _scrape_cook_il(self, parcel_id: str) -> Dict:
        """Specific scraper for Cook County, Illinois"""
        # Implementation for Cook County
        return await self._generic_assessor_scrape(parcel_id, 'Cook', 'IL')

    async def _scrape_maricopa_az(self, parcel_id: str) -> Dict:
        """Specific scraper for Maricopa County, Arizona"""
        # Implementation for Maricopa County
        return await self._generic_assessor_scrape(parcel_id, 'Maricopa', 'AZ')

    async def _extract_number(self, page: Page, selector: str) -> float:
        """Extract a number from a page element"""
        try:
            element = page.locator(selector).first
            text = await element.text_content()
            # Remove non-numeric characters except decimal point
            cleaned = re.sub(r'[^\d.]', '', text)
            return float(cleaned) if cleaned else 0
        except:
            return 0

    async def _extract_text(self, page: Page, selector: str) -> str:
        """Extract text from a page element"""
        try:
            element = page.locator(selector).first
            text = await element.text_content()
            return text.strip() if text else ''
        except:
            return ''

    async def scrape_multiple_parcels(self, parcel_data: List[Dict]) -> List[Dict]:
        """
        Scrape multiple parcels in parallel

        Args:
            parcel_data: List of dicts with parcel_id, county, state

        Returns:
            List of scraped parcel data
        """
        tasks = []
        for parcel in parcel_data:
            task = self.scrape_parcel(
                parcel['parcel_id'],
                parcel['county'],
                parcel['state']
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle any exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error("Parcel scraping failed",
                                parcel=parcel_data[i], error=str(result))
                processed_results.append({
                    **parcel_data[i],
                    'error': str(result)
                })
            else:
                processed_results.append(result)

        return processed_results