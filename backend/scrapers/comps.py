"""
Competitor Rate Scraping Module
Handles scraping storage facility rates from competitor websites
"""

import asyncio
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import structlog
from playwright.async_api import async_playwright, Page, Browser
from fake_useragent import UserAgent
import httpx
from geopy.geocoders import Nominatim
from geopy.distance import geodesic

logger = structlog.get_logger()


class CompetitorScraper:
    """Scrapes competitor storage facility rates"""

    def __init__(self):
        self.ua = UserAgent()
        self.browser: Optional[Browser] = None
        self.geolocator = Nominatim(user_agent="storage-facility-underwriter")
        self.logger = logger.bind(scraper='competitors')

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
            self.logger.info("Browser started for competitor scraping")

    async def close_browser(self):
        """Close the browser instance"""
        if self.browser:
            await self.browser.close()
            self.browser = None
            self.logger.info("Browser closed")

    async def scrape_competitors(self, address: str, radius_miles: float = 15,
                                max_comps: int = 10) -> List[Dict]:
        """
        Find and scrape competitor storage facilities within radius

        Args:
            address: Target facility address
            radius_miles: Search radius in miles
            max_comps: Maximum number of competitors to scrape

        Returns:
            List of competitor data with rates
        """
        self.logger.info("Starting competitor search",
                        address=address, radius=radius_miles, max_comps=max_comps)

        if not self.browser:
            await self.start_browser()

        # Get coordinates for the target address
        target_coords = self._geocode_address(address)
        if not target_coords:
            self.logger.error("Could not geocode target address", address=address)
            return []

        # Find nearby storage facilities
        competitors = await self._find_competitors(target_coords, radius_miles)

        # Filter and rank competitors
        competitors = self._filter_competitors(competitors, target_coords, radius_miles)

        # Scrape rates for top competitors
        scraped_comps = []
        for comp in competitors[:max_comps]:
            try:
                comp_data = await self._scrape_facility_rates(comp)
                if comp_data and comp_data.get('units'):
                    scraped_comps.append(comp_data)
            except Exception as e:
                self.logger.warning("Failed to scrape competitor",
                                  name=comp.get('name'), error=str(e))

        self.logger.info("Competitor scraping complete",
                        found=len(competitors), scraped=len(scraped_comps))

        return scraped_comps

    def _geocode_address(self, address: str) -> Optional[Tuple[float, float]]:
        """Convert address to coordinates"""
        try:
            location = self.geolocator.geocode(address)
            if location:
                return (location.latitude, location.longitude)
        except Exception as e:
            self.logger.error("Geocoding failed", address=address, error=str(e))
        return None

    async def _find_competitors(self, coords: Tuple[float, float],
                               radius_miles: float) -> List[Dict]:
        """Find storage facilities near coordinates"""
        competitors = []

        # Use multiple search methods
        google_results = await self._google_places_search(coords, radius_miles)
        competitors.extend(google_results)

        # Additional search via web scraping
        web_results = await self._web_search_competitors(coords, radius_miles)
        competitors.extend(web_results)

        # Deduplicate by name and address
        seen = set()
        unique_comps = []
        for comp in competitors:
            key = f"{comp.get('name', '')}_{comp.get('address', '')}"
            if key not in seen:
                seen.add(key)
                unique_comps.append(comp)

        return unique_comps

    async def _google_places_search(self, coords: Tuple[float, float],
                                   radius_miles: float) -> List[Dict]:
        """Search for storage facilities using Google Places-like approach"""
        results = []

        try:
            context = await self.browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            # Search Google Maps
            search_query = f"self storage near {coords[0]},{coords[1]}"
            search_url = f"https://www.google.com/maps/search/{search_query}"

            await page.goto(search_url, wait_until='networkidle')
            await asyncio.sleep(3)  # Wait for results to load

            # Extract facility information
            facilities = await page.locator('[role="article"]').all()

            for facility in facilities[:20]:  # Limit initial results
                try:
                    name = await facility.locator('h3').text_content()
                    # Get more details if possible
                    details = {
                        'name': name.strip() if name else None,
                        'source': 'google_maps',
                        'coords': None,
                        'address': None,
                        'website': None,
                        'phone': None
                    }

                    # Try to extract address
                    address_elem = await facility.locator('[data-tooltip*="address"]').first
                    if address_elem:
                        details['address'] = await address_elem.text_content()

                    # Try to extract website
                    website_elem = await facility.locator('a[data-value*="Website"]').first
                    if website_elem:
                        details['website'] = await website_elem.get_attribute('href')

                    if details['name']:
                        results.append(details)

                except Exception as e:
                    self.logger.debug("Failed to extract facility", error=str(e))

            await context.close()

        except Exception as e:
            self.logger.error("Google Maps search failed", error=str(e))

        return results

    async def _web_search_competitors(self, coords: Tuple[float, float],
                                     radius_miles: float) -> List[Dict]:
        """Search for competitors via general web search"""
        results = []

        try:
            context = await self.browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            # Search for storage facilities
            city = await self._reverse_geocode_city(coords)
            search_query = f"self storage facilities {city} site:.com"
            search_url = f"https://www.google.com/search?q={search_query}"

            await page.goto(search_url, wait_until='networkidle')
            await asyncio.sleep(2)

            # Look for storage facility websites
            links = await page.locator('h3').all()

            for link in links[:15]:
                try:
                    text = await link.text_content()
                    if any(keyword in text.lower() for keyword in
                          ['storage', 'self storage', 'mini storage']):

                        parent = await link.locator('..').first
                        url_elem = await parent.locator('a').first
                        url = await url_elem.get_attribute('href') if url_elem else None

                        results.append({
                            'name': text.strip(),
                            'website': url,
                            'source': 'web_search',
                            'coords': None,
                            'address': None
                        })

                except Exception as e:
                    self.logger.debug("Failed to extract search result", error=str(e))

            await context.close()

        except Exception as e:
            self.logger.error("Web search failed", error=str(e))

        return results

    async def _reverse_geocode_city(self, coords: Tuple[float, float]) -> str:
        """Get city name from coordinates"""
        try:
            location = self.geolocator.reverse(coords)
            if location and location.raw.get('address'):
                address = location.raw['address']
                city = address.get('city', address.get('town', address.get('village', '')))
                state = address.get('state', '')
                return f"{city} {state}".strip()
        except:
            pass
        return ""

    def _filter_competitors(self, competitors: List[Dict],
                          target_coords: Tuple[float, float],
                          radius_miles: float) -> List[Dict]:
        """Filter and rank competitors by distance and data quality"""

        for comp in competitors:
            # Calculate distance if coords available
            if comp.get('coords'):
                distance = geodesic(target_coords, comp['coords']).miles
                comp['distance'] = distance
            else:
                comp['distance'] = float('inf')  # Unknown distance

            # Score based on data quality
            score = 0
            if comp.get('website'):
                score += 10
            if comp.get('address'):
                score += 5
            if comp['distance'] < radius_miles:
                score += max(0, 20 - comp['distance'])

            comp['quality_score'] = score

        # Filter out competitors beyond radius (if coords known)
        filtered = [c for c in competitors if
                   c['distance'] == float('inf') or c['distance'] <= radius_miles]

        # Sort by quality score
        filtered.sort(key=lambda x: x['quality_score'], reverse=True)

        return filtered

    async def _scrape_facility_rates(self, facility: Dict) -> Dict:
        """
        Scrape rates from a specific storage facility

        Args:
            facility: Dict with facility information including website

        Returns:
            Dict with facility data and unit rates
        """
        result = {
            **facility,
            'units': [],
            'scraped_at': datetime.now().isoformat(),
            'data_quality': 'low'
        }

        if not facility.get('website'):
            # Try to find website if not available
            facility['website'] = await self._find_facility_website(facility['name'])

        if not facility.get('website'):
            self.logger.warning("No website found for facility", name=facility['name'])
            return result

        try:
            # Check if it's a known chain
            chain_scraper = self._get_chain_scraper(facility['website'])
            if chain_scraper:
                units = await chain_scraper(facility['website'])
            else:
                units = await self._generic_rate_scraper(facility['website'])

            if units:
                result['units'] = units
                result['data_quality'] = 'high' if len(units) > 5 else 'medium'

        except Exception as e:
            self.logger.error("Rate scraping failed",
                            facility=facility['name'], error=str(e))

        return result

    async def _find_facility_website(self, facility_name: str) -> Optional[str]:
        """Try to find the website for a facility by name"""
        try:
            context = await self.browser.new_context(
                user_agent=self.ua.random
            )
            page = await context.new_page()

            search_url = f"https://www.google.com/search?q={facility_name} official website"
            await page.goto(search_url, wait_until='networkidle')
            await asyncio.sleep(1)

            # Get first result
            first_result = await page.locator('h3').first
            if first_result:
                parent = await first_result.locator('..').first
                url_elem = await parent.locator('a').first
                url = await url_elem.get_attribute('href') if url_elem else None

                await context.close()
                return url

            await context.close()

        except Exception as e:
            self.logger.debug("Website search failed", name=facility_name, error=str(e))

        return None

    def _get_chain_scraper(self, website: str) -> Optional[callable]:
        """Get chain-specific scraper based on website"""
        domain = website.lower()

        chains = {
            'publicstorage.com': self._scrape_public_storage,
            'extraspace.com': self._scrape_extra_space,
            'lifestorage.com': self._scrape_life_storage,
            'cubesmart.com': self._scrape_cubesmart,
            'uhaul.com': self._scrape_uhaul
        }

        for chain, scraper in chains.items():
            if chain in domain:
                return scraper

        return None

    async def _generic_rate_scraper(self, website: str) -> List[Dict]:
        """Generic rate scraper for unknown websites"""
        units = []

        try:
            context = await self.browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()

            await page.goto(website, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(2)

            # Look for unit cards/listings
            unit_selectors = [
                '[class*="unit-card"]',
                '[class*="storage-unit"]',
                '[class*="unit-listing"]',
                '[class*="rate-card"]',
                '.unit',
                '.storage-unit'
            ]

            for selector in unit_selectors:
                unit_elements = await page.locator(selector).all()
                if unit_elements:
                    for elem in unit_elements[:50]:  # Limit units per facility
                        unit_data = await self._extract_unit_data(elem)
                        if unit_data:
                            units.append(unit_data)
                    break

            # If no units found with cards, try table format
            if not units:
                units = await self._extract_table_units(page)

            await context.close()

        except Exception as e:
            self.logger.warning("Generic scraping failed", website=website, error=str(e))

        return units

    async def _extract_unit_data(self, element) -> Optional[Dict]:
        """Extract unit data from an element"""
        try:
            text = await element.text_content()
            if not text:
                return None

            # Parse size (e.g., "10x10", "5 x 10", "10'x10'")
            size_match = re.search(r'(\d+)\s*[\'x×]\s*(\d+)', text, re.IGNORECASE)
            if not size_match:
                return None

            width = int(size_match.group(1))
            length = int(size_match.group(2))
            sqft = width * length

            # Parse price
            price_match = re.search(r'\$\s*(\d+(?:\.\d{2})?)', text)
            if not price_match:
                return None

            rate = float(price_match.group(1))

            # Determine climate control
            climate_controlled = any(term in text.lower() for term in
                                   ['climate', 'heated', 'cooled', 'ac', 'a/c'])

            return {
                'width': width,
                'length': length,
                'type': 'cc' if climate_controlled else 'nc',
                'sqft': sqft,
                'rate': rate,
                'per_sf': round(rate / sqft, 2) if sqft > 0 else 0,
                'label': f"{width}x{length} {'cc' if climate_controlled else 'nc'}"
            }

        except Exception as e:
            self.logger.debug("Unit extraction failed", error=str(e))
            return None

    async def _extract_table_units(self, page: Page) -> List[Dict]:
        """Extract units from table format"""
        units = []

        try:
            # Look for tables with unit information
            tables = await page.locator('table').all()

            for table in tables:
                rows = await table.locator('tr').all()
                for row in rows[1:]:  # Skip header
                    cells = await row.locator('td').all()
                    if len(cells) >= 3:
                        unit_data = await self._parse_table_row(cells)
                        if unit_data:
                            units.append(unit_data)

        except Exception as e:
            self.logger.debug("Table extraction failed", error=str(e))

        return units

    async def _parse_table_row(self, cells) -> Optional[Dict]:
        """Parse a table row for unit data"""
        try:
            # Common table formats: Size | Type | Price
            size_text = await cells[0].text_content()
            price_text = await cells[-1].text_content()  # Price usually last

            # Parse size
            size_match = re.search(r'(\d+)\s*[\'x×]\s*(\d+)', size_text, re.IGNORECASE)
            if not size_match:
                return None

            width = int(size_match.group(1))
            length = int(size_match.group(2))
            sqft = width * length

            # Parse price
            price_match = re.search(r'\$\s*(\d+(?:\.\d{2})?)', price_text)
            if not price_match:
                return None

            rate = float(price_match.group(1))

            # Check for climate control in any cell
            all_text = ' '.join([await cell.text_content() for cell in cells])
            climate_controlled = any(term in all_text.lower() for term in
                                   ['climate', 'heated', 'cooled', 'ac', 'a/c'])

            return {
                'width': width,
                'length': length,
                'type': 'cc' if climate_controlled else 'nc',
                'sqft': sqft,
                'rate': rate,
                'per_sf': round(rate / sqft, 2) if sqft > 0 else 0,
                'label': f"{width}x{length} {'cc' if climate_controlled else 'nc'}"
            }

        except:
            return None

    async def _scrape_public_storage(self, website: str) -> List[Dict]:
        """Scraper specific to Public Storage websites"""
        # Implement Public Storage specific scraping
        return await self._generic_rate_scraper(website)

    async def _scrape_extra_space(self, website: str) -> List[Dict]:
        """Scraper specific to Extra Space Storage websites"""
        # Implement Extra Space specific scraping
        return await self._generic_rate_scraper(website)

    async def _scrape_life_storage(self, website: str) -> List[Dict]:
        """Scraper specific to Life Storage websites"""
        # Implement Life Storage specific scraping
        return await self._generic_rate_scraper(website)

    async def _scrape_cubesmart(self, website: str) -> List[Dict]:
        """Scraper specific to CubeSmart websites"""
        # Implement CubeSmart specific scraping
        return await self._generic_rate_scraper(website)

    async def _scrape_uhaul(self, website: str) -> List[Dict]:
        """Scraper specific to U-Haul websites"""
        # Implement U-Haul specific scraping
        return await self._generic_rate_scraper(website)