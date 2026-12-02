"""Schemas BRONZE/SILVER/GOLD (sem login) e usuários INGEST e DBT_RUNNER.

    python -m ingestion.setup_oracle

Usa permissão por schema do 23ai (GRANT ... ON SCHEMA) em vez de privilégio ANY no banco inteiro.
"""
import oracledb

from ingestion.settings import env, sys_connection

SCHEMAS = ["BRONZE", "SILVER", "GOLD"]

BRONZE_TABLES = {
    "INFODENGUE_ALERTCITY_RAW": """
        CREATE TABLE BRONZE.INFODENGUE_ALERTCITY_RAW (
            GEOCODE      NUMBER(7)     NOT NULL,
            DISEASE      VARCHAR2(20)  NOT NULL,
            EPI_WEEK     NUMBER(6)     NOT NULL,
            PAYLOAD      CLOB          NOT NULL CHECK (PAYLOAD IS JSON),
            INGESTED_AT  TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
            BATCH_ID     VARCHAR2(40)  NOT NULL)""",
    "IBGE_MUNICIPALITY_RAW": """
        CREATE TABLE BRONZE.IBGE_MUNICIPALITY_RAW (
            MUNICIPALITY_ID NUMBER(7)  NOT NULL,
            PAYLOAD      CLOB          NOT NULL CHECK (PAYLOAD IS JSON),
            INGESTED_AT  TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
            BATCH_ID     VARCHAR2(40)  NOT NULL)""",
}
COMMENTS = [
    "COMMENT ON TABLE BRONZE.INFODENGUE_ALERTCITY_RAW IS 'Registros brutos do /alertcity do InfoDengue, um JSON por cidade/doença/semana por carga. Só insere.'",
    "COMMENT ON TABLE BRONZE.IBGE_MUNICIPALITY_RAW IS 'Registros brutos do IBGE localidades/municipios. Só insere.'",
]


def run(cur, sql):
    try:
        cur.execute(sql)
    except oracledb.DatabaseError as e:
        msg = str(e).splitlines()[0]
        if not any(code in msg for code in ("ORA-01920", "ORA-00955", "ORA-01918")):  # já existe
            raise
        print("  pulando:", msg)


def main():
    with sys_connection() as conn:
        cur = conn.cursor()
        for s in SCHEMAS:
            run(cur, f"CREATE USER {s} NO AUTHENTICATION DEFAULT TABLESPACE USERS QUOTA UNLIMITED ON USERS")
        for user, pwd_var in (("INGEST", "INGEST_PASSWORD"), ("DBT_RUNNER", "DBT_ORACLE_PASSWORD")):
            run(cur, f'CREATE USER {user} IDENTIFIED BY "{env(pwd_var)}"')
            cur.execute(f'ALTER USER {user} IDENTIFIED BY "{env(pwd_var)}"')
            cur.execute(f"GRANT CREATE SESSION TO {user}")

        for name, ddl in BRONZE_TABLES.items():
            run(cur, ddl)
        for c in COMMENTS:
            cur.execute(c)

        cur.execute("GRANT SELECT ANY TABLE, INSERT ANY TABLE ON SCHEMA BRONZE TO INGEST")
        cur.execute("GRANT SELECT ANY TABLE ON SCHEMA BRONZE TO DBT_RUNNER")
        # o unit test cria objetos temporários no schema do próprio usuário
        cur.execute("GRANT CREATE TABLE, CREATE VIEW TO DBT_RUNNER")
        cur.execute("ALTER USER DBT_RUNNER QUOTA 100M ON USERS")
        for s in ("SILVER", "GOLD"):
            cur.execute(
                "GRANT CREATE ANY TABLE, CREATE ANY VIEW, ALTER ANY TABLE, DROP ANY TABLE, DROP ANY VIEW, "
                "SELECT ANY TABLE, INSERT ANY TABLE, UPDATE ANY TABLE, DELETE ANY TABLE, COMMENT ANY TABLE "
                f"ON SCHEMA {s} TO DBT_RUNNER")
    print("Oracle pronto: BRONZE / SILVER / GOLD, usuários INGEST e DBT_RUNNER.")


if __name__ == "__main__":
    main()
