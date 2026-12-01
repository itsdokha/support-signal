"""Check the public API after docker-compose up. Uses only Python's standard library."""

import json
import os
import time
from urllib.request import Request, urlopen

base = os.environ.get('API_URL', 'http://localhost:18000')


def request(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    headers = {'Content-Type': 'application/json'} if data else {}
    with urlopen(Request(base + path, data=data, headers=headers), timeout=10) as response:
        return json.load(response)


assert request('/health')['status'] == 'ok'
created = request('/tickets', {'text': 'Срочно, приложение не работает у всех клиентов'})
for _ in range(30):
    ticket = request('/tickets/' + created['id'])
    if ticket['status'] != 'queued':
        break
    time.sleep(1)
assert ticket['status'] == 'done', ticket
assert ticket['category'] in {'access', 'billing', 'delivery', 'product'}
assert ticket['priority'] in {'high', 'normal'}
assert request('/metrics/summary')['processed'] >= 1
print('Smoke test passed:', ticket['id'], ticket['category'], ticket['priority'])
