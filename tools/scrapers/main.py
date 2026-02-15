import os
from facebook_scraper import get_posts
import pandas as pd
from datetime import datetime
import time
import requests
import re
from urllib.parse import urlparse
import os

# Configuration
GROUPS_TO_SCRAPE = [
    "487407571600966",  # Replace with actual group IDs or names
    "331123100688073",
    "lostandfoundpetsuk"
]
PAGES_PER_GROUP = 5  # Number of pages to scrape per group
OUTPUT_DIR = "scraped_pets"
IMAGE_DIR = os.path.join(OUTPUT_DIR, "images")
CSV_FILE = os.path.join(OUTPUT_DIR, "pet_data.csv")

# Create directories if they don't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(IMAGE_DIR, exist_ok=True)

# Function to extract location from post text
def extract_location(text):
    # Look for common location patterns 
    location_patterns = [
        r"(?:lost|found|missing) (?:in|at|near) ([A-Za-z\s,]+)",
        r"location[:\s]+([A-Za-z\s,]+)",
        r"area[:\s]+([A-Za-z\s,]+)"
    ]
    
    for pattern in location_patterns:
        match = re.search(pattern, text.lower())
        if match:
            return match.group(1).strip()
    return None

# Function to determine pet status (lost, found, etc.)
def determine_status(text):
    text_lower = text.lower()
    if "lost" in text_lower or "missing" in text_lower:
        return "lost"
    elif "found" in text_lower:
        return "found"
    else:
        return "unknown"

# Function to download and save an image
def download_image(url, post_id, index=0):
    if not url:
        return None
    
    try:
        # Parse the URL to get the file extension
        parsed_url = urlparse(url)
        path = parsed_url.path
        ext = os.path.splitext(path)[1]
        if not ext:
            ext = ".jpg"  # Default to jpg if no extension found
        
        # Create a filename
        filename = f"{post_id}_{index}{ext}"
        filepath = os.path.join(IMAGE_DIR, filename)
        
        # Download the image
        response = requests.get(url, stream=True)
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)
            return filepath
        else:
            print(f"Failed to download image: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error downloading image {url}: {e}")
        return None

# Initialize data collection
pet_data = []

# Optional: Set up cookies for authenticated scraping if needed
# with open('facebook.cookies', 'rb') as f:
#     cookies = pickle.load(f)

# Iterate through each group
for group in GROUPS_TO_SCRAPE:
    print(f"Scraping group: {group}")
    
    try:
        # Get posts from the group
        # If using cookies: posts = get_posts(group=group, pages=PAGES_PER_GROUP, cookies=cookies)
        posts = get_posts(group=group, pages=PAGES_PER_GROUP)
        
        for post in posts:
            # Skip if no text
            if not post.get('text'):
                continue
            
            # Basic post data
            post_data = {
                'post_id': post.get('post_id'),
                'post_url': post.get('post_url'),
                'text': post.get('text'),
                'time': post.get('time'),
                'location': extract_location(post.get('text', '')),
                'status': determine_status(post.get('text', '')),
                'images': []
            }
            
            # Check if this post is about a pet
            text_lower = post.get('text', '').lower()
            pet_keywords = ['cat', 'dog', 'pet', 'kitten', 'puppy', 'missing', 'lost', 'found']
            is_pet_post = any(keyword in text_lower for keyword in pet_keywords)
            
            if not is_pet_post:
                continue
            
            # Download images
            images = post.get('images', [])
            for i, img_url in enumerate(images):
                img_path = download_image(img_url, post_data['post_id'], i)
                if img_path:
                    post_data['images'].append(img_path)
            
            # Add additional information
            post_data['reactions'] = post.get('reactions')
            post_data['comments'] = post.get('comments')
            post_data['shares'] = post.get('shares')
            post_data['contact_info'] = re.search(r'(?:call|contact|phone|text)[:\s]*([\d\s\(\)\-\+]+)', 
                                                  text_lower)
            if post_data['contact_info']:
                post_data['contact_info'] = post_data['contact_info'].group(1).strip()
            
            # Append to our dataset
            pet_data.append(post_data)
            
            # Be nice to Facebook servers and avoid getting blocked
            time.sleep(2)
            
    except Exception as e:
        print(f"Error scraping group {group}: {e}")
        continue

# Convert to DataFrame and save
if pet_data:
    # Create a flattened version for CSV export
    flat_data = []
    for post in pet_data:
        flat_post = post.copy()
        flat_post['image_count'] = len(post['images'])
        flat_post['image_paths'] = ','.join(post['images']) if post['images'] else ''
        del flat_post['images']  # Remove the list
        flat_data.append(flat_post)
    
    df = pd.DataFrame(flat_data)
    df.to_csv(CSV_FILE, index=False)
    print(f"Saved {len(pet_data)} pet posts to {CSV_FILE}")
else:
    print("No pet data found.")

# Print summary
print("\nScraping Summary:")
print(f"Groups scraped: {len(GROUPS_TO_SCRAPE)}")
print(f"Total pet posts found: {len(pet_data)}")
print(f"Posts with images: {sum(1 for post in pet_data if post['images'])}")
print(f"Lost pets: {sum(1 for post in pet_data if post['status'] == 'lost')}")
print(f"Found pets: {sum(1 for post in pet_data if post['status'] == 'found')}")
