import requests
from bs4 import BeautifulSoup

def netcraft_site_report(domain):
    url = f"https://sitereport.netcraft.com/?url={domain}"
    html = requests.get(url).text
    print(html)
    soup = BeautifulSoup(html, "html.parser")

    data = {}

    # Example: extract table rows
    for row in soup.select("table tr"):
        cols = row.find_all("td")
        if len(cols) == 2:
            key = cols[0].get_text(strip=True)
            value = cols[1].get_text(strip=True)
            data[key] = value

    return data

report = netcraft_site_report("https://www.metavasi-kp.gr")
print(report)
