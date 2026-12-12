import os 
from dotenv import load_dotenv
import requests

load_dotenv()

olostep_key = os.getenv("OLOSTEP_API_KEY")

def scrape_competitor(url):
    api_url = "https://api.olostep.com/v1/scrapes"
    
    headers = {
        "Authorization" : f"Bearer {olostep_key}",
        "Content-Type" : "application/json"
    }

    payload = {
        "url_to_scrape"  : url,
        "formats" : ["markdown"]
    }

    response = requests.post(api_url,headers=headers,json=payload)
    
    if response.status_code ==200:
        data = response.json()
        return data
    else:
        print("Error:", response.status_code,response.text)
        return None


test_url = "https://pk.khaadi.com/new-in/"
result = scrape_competitor(test_url)
# print(result)
