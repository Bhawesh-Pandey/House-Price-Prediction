import requests
import pandas as pd
import time
import random
import logging
from datetime import datetime
import json
import os
import csv
from io import StringIO

# Set up logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RedfinScraper:
    def __init__(self):
        self.base_url = "https://www.redfin.com"
        self.search_url = "https://www.redfin.com/stingray/api/gis-csv"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/csv,application/csv,text/plain,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
            'Referer': 'https://www.redfin.com/',
        }
        self.data = []
        self.session = requests.Session()

    def get_search_params(self, location, page=1, num_homes=200):
        return {
            'al': '1',
            'market': 'national',
            'num_homes': str(num_homes),
            'ord': 'redfin-recommended-asc',
            'page_number': str(page),
            'sf': '1,2,3,5,6,7',
            'sp': 'true',
            'status': '1',
            'uipt': '1,2,3,4,5,6,7,8',
            'v': '8',
            'region_id': self._get_region_id(location),
            'region_type': '2',
            'sold_within_days': '30',
            'region_id_type': '2'
        }

    def _get_region_id(self, location):
        region_map = {
            'new-york-ny': '17225',
            'los-angeles-ca': '12447',
            'chicago-il': '17426',
            'houston-tx': '35344',
            'phoenix-az': '42694',
            'philadelphia-pa': '17426',
            'san-antonio-tx': '35344',
            'san-diego-ca': '12447',
            'dallas-tx': '35344',
            'san-jose-ca': '12447',
            'austin-tx': '35344',
            'jacksonville-fl': '35344',
            'fort-worth-tx': '35344',
            'columbus-oh': '35344',
            'charlotte-nc': '35344',
            'san-francisco-ca': '12447',
            'indianapolis-in': '35344',
            'seattle-wa': '35344',
            'denver-co': '35344',
            'washington-dc': '35344',
            'boston-ma': '12447',
            'nashville-tn': '35344',
            'detroit-mi': '35344',
            'portland-or': '35344',
            'memphis-tn': '35344',
            'oklahoma-city-ok': '35344',
            'las-vegas-nv': '35344',
            'louisville-ky': '35344',
            'baltimore-md': '35344',
            'milwaukee-wi': '35344',
            'albuquerque-nm': '35344',
            'tucson-az': '35344',
            'fresno-ca': '12447',
            'sacramento-ca': '12447',
            'long-beach-ca': '12447',
            'kansas-city-mo': '35344',
            'mesa-az': '42694',
            'atlanta-ga': '35344',
            'colorado-springs-co': '35344',
            'raleigh-nc': '35344',
            'omaha-ne': '35344',
            'miami-fl': '35344',
            'tampa-fl': '35344',
            'minneapolis-mn': '35344',
            'tulsa-ok': '35344',
            'cleveland-oh': '35344',
            'wichita-ks': '35344',
            'arlington-tx': '35344',
            'new-orleans-la': '35344',
            'bakersfield-ca': '12447'
        }
        return region_map.get(location.lower(), '17225')

    def search_properties(self, location, pages=10, num_homes=200):
        logger.info(f"Starting search for location: {location}")
        
        empty_pages_in_a_row = 0
        for page in range(1, pages + 1):
            try:
                logger.info(f"Scraping page {page} for {location}...")
                
                params = self.get_search_params(location, page, num_homes)
                logger.debug(f"Search params: {json.dumps(params, indent=2)}")
                
                response = self.session.get(
                    self.search_url,
                    headers=self.headers,
                    params=params,
                    timeout=10
                )
                
                logger.debug(f"Response status code: {response.status_code}")
                logger.debug(f"Response headers: {dict(response.headers)}")
                
                if response.status_code == 200:
                    csv_buffer = StringIO(response.text)
                    reader = csv.DictReader(csv_buffer)
                    added_this_page = 0
                    for row in reader:
                        try:
                            property_data = {
                                'price': row.get('PRICE', 'N/A'),
                                'bedrooms': row.get('BEDS', 'N/A'),
                                'bathrooms': row.get('BATHS', 'N/A'),
                                'square_feet': row.get('SQUARE FEET', 'N/A'),
                                'location': row.get('ADDRESS', 'N/A'),
                                'url': f"{self.base_url}{row.get('URL', '')}" if row.get('URL') else 'N/A',
                                'year_built': row.get('YEAR BUILT', 'N/A'),
                                'lot_size': row.get('LOT SIZE', 'N/A'),
                                'property_type': row.get('PROPERTY TYPE', 'N/A'),
                                'city': location.split('-')[0].replace('-', ' ').title(),
                                'state': location.split('-')[1].upper(),
                                'price_per_sqft': row.get('PRICE/SQFT', 'N/A'),
                                'days_on_market': row.get('DAYS ON MARKET', 'N/A'),
                                'hoa_fee': row.get('HOA FEE', 'N/A'),
                                'scraped_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            }
                            self.data.append(property_data)
                            added_this_page += 1
                        except Exception as e:
                            logger.error(f"Error processing property row: {str(e)}")
                            continue
                    if added_this_page > 0:
                        empty_pages_in_a_row = 0
                        logger.info(f"Added {added_this_page} properties for page {page} in {location}")
                    else:
                        empty_pages_in_a_row += 1
                        logger.warning(f"No properties found on page {page} for {location} (empty count: {empty_pages_in_a_row}).")
                        if empty_pages_in_a_row >= 3:
                            logger.warning("Reached 3 empty pages in a row. Stopping further pages.")
                            break
                else:
                    logger.error(f"Failed to fetch data. Status code: {response.status_code}")
                    logger.debug(f"Response content: {response.text[:1000]}")
                
                delay = random.uniform(3, 5)
                logger.debug(f"Waiting {delay:.2f} seconds before next page")
                time.sleep(delay)
                
            except Exception as e:
                logger.error(f"Error on page {page}: {str(e)}")
                continue

    def save_to_csv(self, filename=None):
        if not self.data:
            logger.error("No data was collected!")
            return
        
        # Create csv folder if it doesn't exist
        csv_folder = 'csv'
        if not os.path.exists(csv_folder):
            os.makedirs(csv_folder)
            logger.info(f"Created folder: {csv_folder}")
        
        # Generate new filename with timestamp if not provided
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'real_estate_data_{timestamp}.csv'
        
        # Save file in csv folder
        filepath = os.path.join(csv_folder, filename)
        df = pd.DataFrame(self.data)
        df.to_csv(filepath, index=False)
        logger.info(f"Data saved to {filepath}")
        logger.info(f"Total properties scraped: {len(self.data)}")
        return filepath

def main():
    scraper = RedfinScraper()
    
    locations = [
        'new-york-ny',
        'los-angeles-ca',
        'chicago-il',
        'houston-tx',
        'phoenix-az',
        'philadelphia-pa',
        'san-antonio-tx',
        'san-diego-ca',
        'dallas-tx',
        'san-jose-ca',
        'boston-ma',
        'nashville-tn',
        'detroit-mi',
        'portland-or',
        'memphis-tn',
        'oklahoma-city-ok',
        'las-vegas-nv',
        'louisville-ky',
        'baltimore-md',
        'milwaukee-wi',
        'albuquerque-nm',
        'tucson-az',
        'fresno-ca',
        'sacramento-ca',
        'long-beach-ca',
        'kansas-city-mo',
        'mesa-az',
        'atlanta-ga',
        'colorado-springs-co',
        'raleigh-nc'
    ]
    
    for location in locations:
        logger.info(f"\nScraping properties in {location}...")
        scraper.search_properties(location, pages=50, num_homes=500)
        delay = random.uniform(5, 10)
        logger.debug(f"Waiting {delay:.2f} seconds before next location")
        time.sleep(delay)
    
    # Save to new CSV file with timestamp
    saved_file = scraper.save_to_csv()
    print(f"\nScraping completed! Data saved to: {saved_file}")

if __name__ == "__main__":
    main() 