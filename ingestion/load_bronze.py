"""Extrai das APIs públicas e insere o JSON bruto no schema BRONZE.

    python -m ingestion.load_bronze infodengue --weeks 8           # últimas 8 semanas (o que o Airflow roda)
    python -m ingestion.load_bronze infodengue --from 202501 --to 202653
    python -m ingestion.load_bronze ibge
    python -m ingestion.load_bronze fixtures tests/fixtures/batch_1  # carga offline, usada no CI

Só insere. A deduplicação fica no silver.
"""
import argparse
import csv
import datetime as dt
import json
import time
import urllib.request
import uuid
from pathlib import Path

import oracledb

from ingestion.settings import ingest_connection

HERE = Path(__file__).parent
INFODENGUE = "https://info.dengue.mat.br/api/alertcity"
IBGE_SP = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/SP/municipios"


def cities():
    with open(HERE / "cities.csv", encoding="utf-8") as f:
        return [int(r["geocode"]) for r in csv.DictReader(f)]


def get_json(url, tries=4):
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "infodengue-dbt-airflow"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if attempt == tries:
                raise
            print(f"  tentativa {attempt} ({e})")
            time.sleep(2 ** attempt)


def epi_week_now():
    y, w, _ = dt.date.today().isocalendar()
    return y * 100 + w


def shift_weeks(yw, n):
    y, w = divmod(yw, 100)
    d = dt.date.fromisocalendar(y, min(w, 52), 1) - dt.timedelta(weeks=n)
    y2, w2, _ = d.isocalendar()
    return y2 * 100 + w2


def fetch_infodengue(geocode, start, end, disease="dengue"):
    q = (f"?geocode={geocode}&disease={disease}&format=json"
         f"&ew_start={start % 100}&ew_end={end % 100}&ey_start={start // 100}&ey_end={end // 100}")
    return get_json(INFODENGUE + q)


def insert(table, cols, rows):
    if not rows:
        return 0
    with ingest_connection() as conn:
        cur = conn.cursor()
        cur.setinputsizes(*[oracledb.DB_TYPE_CLOB if c == "PAYLOAD" else None for c in cols])
        binds = ", ".join(f":{i + 1}" for i in range(len(cols)))
        cur.executemany(f"INSERT INTO BRONZE.{table} ({', '.join(cols)}) VALUES ({binds})", rows)
        conn.commit()
    return len(rows)


def load_infodengue(records_by_city, batch_id, disease="dengue"):
    rows = [(geocode, disease, rec["SE"], json.dumps(rec, ensure_ascii=False), batch_id)
            for geocode, records in records_by_city.items() for rec in records]
    n = insert("INFODENGUE_ALERTCITY_RAW", ["GEOCODE", "DISEASE", "EPI_WEEK", "PAYLOAD", "BATCH_ID"], rows)
    print(f"bronze.infodengue_alertcity_raw: +{n} linhas (lote {batch_id})")
    return n


def load_ibge(municipalities, batch_id):
    rows = [(m["id"], json.dumps(m, ensure_ascii=False), batch_id) for m in municipalities]
    n = insert("IBGE_MUNICIPALITY_RAW", ["MUNICIPALITY_ID", "PAYLOAD", "BATCH_ID"], rows)
    print(f"bronze.ibge_municipality_raw: +{n} linhas (lote {batch_id})")
    return n


def run_infodengue(start, end, batch_id=None):
    batch_id = batch_id or f"infodengue-{uuid.uuid4().hex[:12]}"
    data = {g: fetch_infodengue(g, start, end) for g in cities()}
    return load_infodengue(data, batch_id)


def run_ibge(batch_id=None):
    return load_ibge(get_json(IBGE_SP), batch_id or f"ibge-{uuid.uuid4().hex[:12]}")


def run_fixtures(folder):
    folder = Path(folder)
    batch = f"fixture-{folder.name}"
    data = {int(p.stem): json.loads(p.read_text(encoding="utf-8")) for p in folder.glob("[0-9]*.json")}
    load_infodengue(data, batch)
    ibge = folder / "ibge_sp.json"
    if ibge.exists():
        load_ibge(json.loads(ibge.read_text(encoding="utf-8")), batch)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("infodengue")
    i.add_argument("--weeks", type=int, help="recarrega as últimas N semanas (janela do nowcast)")
    i.add_argument("--from", dest="start", type=int)
    i.add_argument("--to", dest="end", type=int)
    sub.add_parser("ibge")
    f = sub.add_parser("fixtures")
    f.add_argument("folder")
    a = p.parse_args()
    if a.cmd == "infodengue":
        end = a.end or epi_week_now()
        start = a.start or shift_weeks(end, a.weeks or 8)
        run_infodengue(start, end)
    elif a.cmd == "ibge":
        run_ibge()
    else:
        run_fixtures(a.folder)


if __name__ == "__main__":
    main()
