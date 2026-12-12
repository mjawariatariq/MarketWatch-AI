import requests

from config import get_secret

olostep_key = get_secret("OLOSTEP_API_KEY")


def scrape_competitor(url):
    api_url = "https://api.olostep.com/v1/scrapes"

    headers = {
        "Authorization": f"Bearer {olostep_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "url_to_scrape": url,
        "formats": ["markdown"],
    }

    response = requests.post(api_url, headers=headers, json=payload)

    if response.status_code == 200:
        return response.json()
    else:
        print("Error:", response.status_code, response.text)
        return None


# Sirf tab chalega jab aap seedha 'python scraper.py' run karengi
if __name__ == "__main__":
    test_url = "https://pk.khaadi.com/new-in/"
    result = scrape_competitor(test_url)
    print(result)
