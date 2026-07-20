#!/usr/bin/env python3
"""
probe.py — одиночный запрос к публичному API реестра деклараций о соответствии
ФГИС Росаккредитации (тот же backend, что питает https://pub.fsa.gov.ru/rds/declaration).

Делает ОДИН POST-запрос за последними зарегистрированными декларациями,
отсортированными по дате регистрации по убыванию, и печатает сырой JSON-ответ.

Запускать нужно с российского IP: pub.fsa.gov.ru отдаёт 403 на запросы из-за рубежа.

Использование:
    python3 probe.py
"""

import json
import ssl
import sys
import urllib.request
import urllib.error

# Публичный поисковый endpoint ФГИС. Возвращает страницу карточек деклараций.
URL = "https://pub.fsa.gov.ru/api/v1/rds/common/declarations/get"

# Тело запроса: первая страница, 10 записей, сортировка по дате регистрации (свежие сверху).
PAYLOAD = {
    "size": 10,          # сколько записей вернуть
    "page": 0,           # номер страницы (с нуля)
    "filter": {},        # без фильтров — просто последние декларации
    "columns": [],       # пусто => сервер вернёт стандартный набор колонок
    "sort": {
        "column": "declDate",   # дата регистрации декларации
        "order": "DESC",        # по убыванию => самые недавние
    },
}

HEADERS = {
    "Content-Type": "application/json;charset=UTF-8",
    "Accept": "application/json",
    # Referer/UA приближают запрос к тому, что шлёт сам сайт: без них API нередко отвечает 403.
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) probe.py",
    "Referer": "https://pub.fsa.gov.ru/rds/declaration",
    "Origin": "https://pub.fsa.gov.ru",
}

TIMEOUT = 30  # секунд


def main() -> int:
    data = json.dumps(PAYLOAD).encode("utf-8")
    req = urllib.request.Request(URL, data=data, headers=HEADERS, method="POST")

    # ВНИМАНИЕ: проверка TLS-сертификата отключена ТОЛЬКО для теста.
    # Такой контекст принимает любой сертификат и делает запрос уязвимым к MITM —
    # не оставляйте это в рабочем/боевом коде.
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ssl_context) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            print(f"# HTTP {resp.status} {resp.reason}", file=sys.stderr)
    except urllib.error.HTTPError as e:
        # Печатаем тело ошибки — оно тоже бывает информативным (в т.ч. 403 при доступе из-за рубежа).
        body = e.read().decode("utf-8", errors="replace")
        print(f"# HTTP {e.code} {e.reason}", file=sys.stderr)
        print(body)
        return 1
    except urllib.error.URLError as e:
        print(f"# request failed: {e.reason}", file=sys.stderr)
        return 2

    # Пытаемся распечатать красиво; если это не JSON — печатаем как есть.
    try:
        parsed = json.loads(body)
        print(json.dumps(parsed, ensure_ascii=False, indent=2))
    except json.JSONDecodeError:
        print(body)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
