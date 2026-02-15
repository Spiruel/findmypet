import requests
from bs4 import BeautifulSoup
import sqlalchemy as db
from sqlalchemy.orm import declarative_base, sessionmaker
import hashlib
import time
import os
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Database setup
Base = declarative_base()

class Location(Base):
    __tablename__ = 'locations'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), unique=True)
    region = db.Column(db.String(255))

class AnimalCase(Base):
    __tablename__ = 'animal_cases'
    id = db.Column(db.String(64), primary_key=True)
    image_url = db.Column(db.String(512))
    found_date = db.Column(db.DateTime)
    description = db.Column(db.Text)
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'))

# Database connection
#engine = db.create_engine(os.getenv('DATABASE_URL'))
#Session = sessionmaker(bind=engine)
#Base.metadata.create_all(engine)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def create_hash(item):
    """Create unique hash for each entry"""
    return hashlib.sha256(
        f"{item['image_url']}-{item['found_date']}-{item['location']}".encode()
    ).hexdigest()

def scrape_page(url):
    """Scrape a single page"""
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        logging.error(f"Request failed: {e}")
        return None

def parse_html(html):
    """Parse HTML content and extract data"""
    soup = BeautifulSoup(html, 'html.parser')
    cases = []
    
    for case in soup.select('.case-item'):  # Update selector based on actual HTML
        try:
            item = {
                'image_url': case.select_one('img')['src'],
                'found_date': case.select_one('.date')['datetime'],  # Update selector
                'location': case.select_one('.location').text.strip(),  # Update selector
                'description': case.select_one('.description').text.strip()  # Update selector
            }
            item['id'] = create_hash(item)
            cases.append(item)
        except (AttributeError, KeyError) as e:
            logging.warning(f"Error parsing case: {e}")
            continue
    
    return cases

def save_to_database(items):
    """Save items to database with duplication check"""
    with Session() as session:
        for item in items:
            try:
                # Check if exists
                if session.query(AnimalCase).get(item['id']):
                    continue
                
                # Handle location
                location = session.query(Location).filter_by(name=item['location']).first()
                if not location:
                    location = Location(name=item['location'])
                    session.add(location)
                    session.commit()
                
                # Create animal case
                animal_case = AnimalCase(
                    id=item['id'],
                    image_url=item['image_url'],
                    found_date=item['found_date'],
                    description=item['description'],
                    location_id=location.id
                )
                session.add(animal_case)
                session.commit()
            except Exception as e:
                session.rollback()
                logging.error(f"Database error: {e}")

def scrape_all_pages(base_url):
    """Scrape all pages with pagination"""
    page = 1
    while True:
        url = f"{base_url}&page={page}"
        logging.info(f"Scraping page {page}")
        
        html = scrape_page(url)
        if not html:
            break
            
        items = parse_html(html)
        if not items:
            break
            
        print(items)
        #save_to_database(items)
        
        # Add delay to be polite
        time.sleep(1)
        page += 1

if __name__ == "__main__":
    URL = "https://www.animalsearchuk.co.uk/case/searchfound?view=gallery&orderby=FoundDate"
    scrape_all_pages(URL)
