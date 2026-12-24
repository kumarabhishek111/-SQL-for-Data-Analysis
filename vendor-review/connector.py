"""Import paginated purchase records from a local, synthetic SaaS feed."""
import json
import sqlite3
from urllib.request import urlopen

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders(
 id INTEGER PRIMARY KEY, vendor TEXT NOT NULL, amount INTEGER CHECK(amount>0),
 invoiced INTEGER CHECK(invoiced>0), revision INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(
 id INTEGER, revision INTEGER, note TEXT NOT NULL,
 reviewed_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(id, revision));
CREATE VIEW IF NOT EXISTS queue AS
 SELECT o.*, invoiced - amount AS variance, d.note
 FROM orders o LEFT JOIN decisions d USING(id,revision)
 WHERE invoiced <> amount;
"""
UPSERT = """
INSERT INTO orders VALUES (:id,:vendor,:amount,:invoiced,:revision)
ON CONFLICT(id) DO UPDATE SET vendor=excluded.vendor, amount=excluded.amount,
 invoiced=excluded.invoiced,revision=excluded.revision
WHERE excluded.revision>orders.revision
"""


def fixture(page):
    if page not in (1, 2, 3):
        raise ValueError("Unknown page")
    names = ["Fieldstone", "Blue Oak", "Plume", "Aster", "Indigo", "Mesa"]
    rows = []
    for i in range(4*(page-1), 4*page):
        total = 5000 + 625*i
        rows.append(dict(id=101+i, vendor=names[i%6], amount=total,
                         invoiced=total+[0,450,-200,0,0,1250][i%6], revision=1))
    return dict(items=rows, next=page+1 if page < 3 else None)


def sync(db, fetch):
    """A malformed page cancels the batch. Replays preserve prior decisions."""
    db.executescript(SCHEMA)
    page, seen = 1, set()
    with db:
        while page is not None:
            if type(page) is not int or page < 1 or page in seen or len(seen)>=100:
                raise ValueError("Invalid or repeated cursor")
            seen.add(page)
            batch = fetch(page)
            for row in batch['items']:
                if not isinstance(row['vendor'], str) or not row['vendor'].strip():
                    raise ValueError("Missing vendor")
                for key in ('amount','invoiced','id','revision'):
                    if type(row[key]) is not int or row[key] <= 0:
                        raise ValueError("Expected positive integer for " + key)
                db.execute(UPSERT, row)
            page = batch['next']
    return len(seen)


def download(page):
    with urlopen(f'http://127.0.0.1:8765/feed/{page}', timeout=4) as response:
        return json.load(response)


if __name__ == '__main__':
    with sqlite3.connect('demo.sqlite') as conn:
        print('Pages consumed:', sync(conn, download))
        for row in conn.execute('SELECT vendor, count(*), sum(abs(variance)) FROM queue GROUP BY vendor'):
            print(*row)
