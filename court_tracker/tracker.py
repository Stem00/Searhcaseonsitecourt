import db
import scraper
from datetime import datetime
from plyer import notification
import time
import random

def check_all_cases():
    cases = [c for c in db.get_all_cases() if not c['is_archived']]
    updates_found = []

    for case in cases:
        print(f"Checking case: {case['title']}...")
        status, date = scraper.fetch_case_info(case['url'])

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if status and date:
            if case['last_date'] != date or case['last_status'] != status:
                if case['last_date'] or case['last_status']: # Don't notify on first add
                    updates_found.append(f"{case['title']}:\nНовая дата: {date}\nСтатус: {status}")
            db.update_case_info(case['id'], status, date, now)
        elif status:
            # We have a status string like "Ошибка сети/Сайт недоступен" but maybe no date
            if case['last_status'] != status:
                if case['last_status']: # don't notify on first add if it's just an error
                    updates_found.append(f"{case['title']}: {status}")
            # Keep the old date, just update status
            db.update_case_info(case['id'], status, case['last_date'] or "", now)
        else:
            db.update_case_info(case['id'], case['last_status'] or "Ошибка проверки", case['last_date'] or "", now)

        # Polite delay
        time.sleep(random.uniform(1.5, 3.5))

    if updates_found:
        notify_updates(updates_found)

def notify_updates(updates):
    try:
        if len(updates) > 3:
            message = f"Обновлено {len(updates)} дел(а). Откройте приложение для просмотра деталей."
        else:
            message = "\n\n".join(updates)
            # Plyer notification text limit might be an issue if there are many updates
            if len(message) > 200:
                message = message[:197] + "..."

        notification.notify(
            title="Обновление по судебным делам",
            message=message,
            app_name="Судебный трекер",
            timeout=10
        )
    except Exception as e:
        print(f"Notification error: {e}")

if __name__ == '__main__':
    check_all_cases()
