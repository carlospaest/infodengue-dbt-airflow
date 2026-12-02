import os

import oracledb


def env(name, default=None):
    value = os.environ.get(name, default)
    if value is None:
        raise SystemExit(f"Missing environment variable {name} (see .env.example)")
    return value


def dsn():
    return env("ORACLE_DSN", "localhost:1522/FREEPDB1")


def sys_connection():
    return oracledb.connect(user="sys", password=env("ORACLE_SYS_PASSWORD"), dsn=dsn(),
                            mode=oracledb.AUTH_MODE_SYSDBA)


def ingest_connection():
    return oracledb.connect(user="INGEST", password=env("INGEST_PASSWORD"), dsn=dsn())
