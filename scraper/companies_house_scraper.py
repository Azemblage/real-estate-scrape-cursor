import asyncio
import aiohttp
from bs4 import BeautifulSoup
import re
from datetime import datetime
import json
from typing import List, Dict, Optional
import logging

from models.property import Property
from database.database import DatabaseManager

class CompaniesHouseScraper:
    def __init__(self):
        self.base_url = "https://find-and-update.company-information.service.gov.uk"
        self.search_url = f"{self.base_url}/advanced-search/get-results"
        self.session = None
        self.db_manager = DatabaseManager()
        
        # Configure logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def scrape_companies_house(self, max_pages: int = 100):
        """Main scraping method for Companies House liquidation data"""
        try:
            self.logger.info("Starting Companies House scraping...")
            
            # Search parameters for real estate companies in liquidation
            search_params = {
                'companyNameIncludes': '',
                'companyNameExcludes': '',
                'registeredOfficeAddress': 'London',
                'incorporationFromDay': '',
                'incorporationFromMonth': '',
                'incorporationFromYear': '',
                'incorporationToDay': '',
                'incorporationToMonth': '',
                'incorporationToYear': '',
                'status': ['active', 'liquidation', 'administration', 'insolvency-proceedings', 'voluntary-arrangement'],
                'sicCodes': '68100',  # Real estate activities
                'dissolvedFromDay': '',
                'dissolvedFromMonth': '',
                'dissolvedFromYear': '',
                'dissolvedToDay': '',
                'dissolvedToMonth': '',
                'dissolvedToYear': ''
            }
            
            companies = []
            page = 1
            
            while page <= max_pages:
                self.logger.info(f"Scraping page {page}...")
                
                # Add pagination parameters
                search_params['page'] = page
                
                try:
                    page_companies = await self._scrape_search_page(search_params)
                    if not page_companies:
                        self.logger.info(f"No more companies found on page {page}")
                        break
                        
                    companies.extend(page_companies)
                    self.logger.info(f"Found {len(page_companies)} companies on page {page}")
                    
                    # Process companies in batches
                    await self._process_companies_batch(page_companies)
                    
                    page += 1
                    
                    # Rate limiting
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    self.logger.error(f"Error scraping page {page}: {str(e)}")
                    break
            
            self.logger.info(f"Scraping completed. Total companies found: {len(companies)}")
            return companies
            
        except Exception as e:
            self.logger.error(f"Error in main scraping method: {str(e)}")
            raise
    
    async def _scrape_search_page(self, search_params: Dict) -> List[Dict]:
        """Scrape a single search results page"""
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        try:
            async with self.session.get(self.search_url, params=search_params) as response:
                if response.status != 200:
                    self.logger.error(f"HTTP {response.status} for search page")
                    return []
                
                html = await response.text()
                return await self._parse_search_results(html)
                
        except Exception as e:
            self.logger.error(f"Error scraping search page: {str(e)}")
            return []
    
    async def _parse_search_results(self, html: str) -> List[Dict]:
        """Parse search results HTML to extract company information"""
        soup = BeautifulSoup(html, 'html.parser')
        companies = []
        
        # Find company result containers
        company_elements = soup.find_all('div', class_='company-result')
        
        for element in company_elements:
            try:
                company_data = await self._extract_company_data(element)
                if company_data:
                    companies.append(company_data)
            except Exception as e:
                self.logger.error(f"Error parsing company element: {str(e)}")
                continue
        
        return companies
    
    async def _extract_company_data(self, element) -> Optional[Dict]:
        """Extract company data from a single result element"""
        try:
            # Extract company name
            name_element = element.find('h3', class_='company-name')
            company_name = name_element.get_text(strip=True) if name_element else "Unknown"
            
            # Extract company number
            number_element = element.find('span', class_='company-number')
            company_number = number_element.get_text(strip=True) if number_element else ""
            
            # Extract status
            status_element = element.find('span', class_='status')
            status = status_element.get_text(strip=True) if status_element else "Unknown"
            
            # Extract address
            address_element = element.find('div', class_='address')
            address = address_element.get_text(strip=True) if address_element else ""
            
            # Extract SIC codes
            sic_element = element.find('div', class_='sic-codes')
            sic_codes = sic_element.get_text(strip=True) if sic_element else ""
            
            # Extract incorporation date
            incorporation_element = element.find('div', class_='incorporation-date')
            incorporation_date = incorporation_element.get_text(strip=True) if incorporation_element else ""
            
            return {
                'name': company_name,
                'number': company_number,
                'status': status,
                'address': address,
                'sic_codes': sic_codes,
                'incorporation_date': incorporation_date,
                'scraped_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting company data: {str(e)}")
            return None
    
    async def _process_companies_batch(self, companies: List[Dict]):
        """Process a batch of companies and extract property information"""
        for company in companies:
            try:
                # Get detailed company information
                detailed_info = await self._get_company_details(company['number'])
                if detailed_info:
                    company.update(detailed_info)
                
                # Extract property information from company details
                properties = await self._extract_properties_from_company(company)
                
                # Save to database
                for prop in properties:
                    await self.db_manager.save_property(prop)
                    
            except Exception as e:
                self.logger.error(f"Error processing company {company.get('name', 'Unknown')}: {str(e)}")
                continue
    
    async def _get_company_details(self, company_number: str) -> Optional[Dict]:
        """Get detailed information for a specific company"""
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        try:
            company_url = f"{self.base_url}/company/{company_number}"
            
            async with self.session.get(company_url) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                return await self._parse_company_details(html)
                
        except Exception as e:
            self.logger.error(f"Error getting company details for {company_number}: {str(e)}")
            return None
    
    async def _parse_company_details(self, html: str) -> Optional[Dict]:
        """Parse detailed company information"""
        soup = BeautifulSoup(html, 'html.parser')
        
        try:
            details = {}
            
            # Extract financial information
            financial_section = soup.find('section', {'id': 'financial-information'})
            if financial_section:
                # Extract assets, liabilities, etc.
                assets_element = financial_section.find('span', string=re.compile('Total assets', re.I))
                if assets_element:
                    assets_text = assets_element.find_next('span').get_text(strip=True)
                    details['total_assets'] = self._extract_numeric_value(assets_text)
            
            # Extract property information
            property_section = soup.find('section', {'id': 'property-information'})
            if property_section:
                # Extract property details
                property_elements = property_section.find_all('div', class_='property-item')
                properties = []
                
                for prop_elem in property_elements:
                    prop_data = self._extract_property_from_element(prop_elem)
                    if prop_data:
                        properties.append(prop_data)
                
                details['properties'] = properties
            
            return details
            
        except Exception as e:
            self.logger.error(f"Error parsing company details: {str(e)}")
            return None
    
    def _extract_numeric_value(self, text: str) -> Optional[float]:
        """Extract numeric value from text"""
        try:
            # Remove currency symbols and commas
            cleaned = re.sub(r'[£$,]', '', text)
            # Extract first number
            match = re.search(r'[\d,]+\.?\d*', cleaned)
            if match:
                return float(match.group().replace(',', ''))
        except:
            pass
        return None
    
    def _extract_property_from_element(self, element) -> Optional[Dict]:
        """Extract property information from HTML element"""
        try:
            property_data = {}
            
            # Extract property type
            type_element = element.find('span', class_='property-type')
            if type_element:
                property_data['type'] = type_element.get_text(strip=True)
            
            # Extract address
            address_element = element.find('div', class_='property-address')
            if address_element:
                property_data['address'] = address_element.get_text(strip=True)
            
            # Extract rooms
            rooms_element = element.find('span', class_='rooms')
            if rooms_element:
                rooms_text = rooms_element.get_text(strip=True)
                property_data['rooms'] = self._extract_numeric_value(rooms_text)
            
            # Extract value
            value_element = element.find('span', class_='property-value')
            if value_element:
                value_text = value_element.get_text(strip=True)
                property_data['value'] = self._extract_numeric_value(value_text)
            
            return property_data if property_data else None
            
        except Exception as e:
            self.logger.error(f"Error extracting property from element: {str(e)}")
            return None
    
    async def _extract_properties_from_company(self, company: Dict) -> List[Property]:
        """Extract Property objects from company data"""
        properties = []
        
        try:
            # Create a base property from company information
            base_property = Property(
                company_name=company.get('name', 'Unknown'),
                company_number=company.get('number', ''),
                location=company.get('address', ''),
                rooms=1,  # Default, will be updated if found
                price=0,  # Default, will be updated if found
                status=company.get('status', 'Unknown'),
                deal_type='liquidation',
                scraped_at=datetime.now()
            )
            
            # If we have detailed property information, update the base property
            if 'properties' in company:
                for prop_data in company['properties']:
                    prop = Property(
                        company_name=company.get('name', 'Unknown'),
                        company_number=company.get('number', ''),
                        location=prop_data.get('address', company.get('address', '')),
                        rooms=prop_data.get('rooms', 1),
                        price=prop_data.get('value', 0),
                        status=company.get('status', 'Unknown'),
                        deal_type='liquidation',
                        scraped_at=datetime.now()
                    )
                    properties.append(prop)
            else:
                # Use base property if no detailed property info
                properties.append(base_property)
            
        except Exception as e:
            self.logger.error(f"Error extracting properties from company: {str(e)}")
        
        return properties 