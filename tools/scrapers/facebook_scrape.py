from facebook_scraper import get_posts

for post in get_posts('558876619773262', cookies='www.facebook.com_cookies.json', pages=10):
    print(post['text'][:50])
