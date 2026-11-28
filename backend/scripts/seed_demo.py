import json
from sqlalchemy import func, select

from core.db import transaction
from domain.demo import FIXTURES

def key_of(table, row):
    keys = [column.name for column in table.primary_key.columns]
    return {name: row[name] for name in keys}

def seed():
    sizes = {}
    with transaction() as conn:
        for table, rows in FIXTURES:
            for row in rows:
                conditions = [table.c[name] == value
                              for name, value in key_of(table, row).items()]
                present = conn.scalar(select(func.count()).select_from(table).where(*conditions))
                if present == 0:
                    conn.execute(table.insert().values(**row))
            sizes[table.name] = conn.scalar(select(func.count()).select_from(table))
    return sizes

if __name__ == '__main__':
    print(json.dumps(seed(), ensure_ascii=False, sort_keys=True))
