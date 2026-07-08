import requests
from bs4 import BeautifulSoup
import time

def fetch_case_info(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'windows-1251' # Sudrf typically uses windows-1251
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find the div containing "Движение дела"
        cont2 = soup.find('div', id='cont2')
        if not cont2:
            return None, None

        table = cont2.find('table')
        if not table:
            return None, None

        rows = table.find_all('tr')
        if len(rows) <= 2:
            return None, None

        # Get the last row (excluding headers)
        last_row = rows[-1]
        cols = last_row.find_all('td')

        if len(cols) >= 3:
            event_name = cols[0].get_text(strip=True)
            date = cols[1].get_text(strip=True)
            time_str = cols[2].get_text(strip=True)

            result_event = ""
            if len(cols) >= 5:
                result_event = cols[4].get_text(strip=True)

            status_text = f"{event_name}"
            if result_event:
                status_text += f" ({result_event})"

            date_time = f"{date} {time_str}".strip()

            return status_text, date_time

    except requests.exceptions.RequestException as e:
        print(f"Network error fetching {url}: {e}")
        return "Ошибка сети/Сайт недоступен", None
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return "Ошибка парсинга", None

    return "Нет данных о движении дела", None

if __name__ == '__main__':
    # Test with local file for safety/testing
    with open('sample.html', 'r', encoding='windows-1251') as f:
        html_content = f.read()
        soup = BeautifulSoup(html_content, 'html.parser')
        cont2 = soup.find('div', id='cont2')
        if cont2:
            table = cont2.find('table')
            if table:
                rows = table.find_all('tr')
                last_row = rows[-1]
                cols = last_row.find_all('td')
                if len(cols) >= 3:
                    event_name = cols[0].get_text(strip=True)
                    date = cols[1].get_text(strip=True)
                    time_str = cols[2].get_text(strip=True)
                    result_event = cols[4].get_text(strip=True) if len(cols) >= 5 else ""
                    print("Status:", f"{event_name} ({result_event})" if result_event else event_name)
                    print("Date:", f"{date} {time_str}".strip())
