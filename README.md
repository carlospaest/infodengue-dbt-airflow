# infodengue-dbt-airflow

Dados semanais de dengue das 20 maiores cidades do estado de São Paulo, da API pública do InfoDengue até um Oracle em
camadas (bronze → silver → gold). A transformação é em dbt, a orquestração em Airflow + Cosmos e a publicação por GitHub Actions.

É a versão pública de um desenho que venho testando numa POC no trabalho para trocar uma ferramenta de ETL legada
por dbt + Airflow. Mesmos padrões, dados abertos.

![Arquitetura](docs/img/arquitetura.png)

## Os dados

- **InfoDengue** ([info.dengue.mat.br](https://info.dengue.mat.br/services/api)), Fiocruz/FGV: casos por semana, nowcast, Rt e
  nível de alerta por município. Não pede chave.
- **IBGE localidades** ([servicodados.ibge.gov.br](https://servicodados.ibge.gov.br/api/docs/localidades)): nomes e regiões dos municípios.

O InfoDengue reestima as semanas mais recentes a cada publicação, por causa do atraso de notificação. Esse detalhe decide
quase tudo: o bronze guarda todas as versões, o silver fica com a mais recente e os modelos incrementais usam `merge`, não `append`.

![Casos por semana](docs/img/weekly_cases_pt.png)

## Camadas

| Schema | O que tem | Quem constrói |
|---|---|---|
| `BRONZE` | JSON como a API devolveu, com `INGESTED_AT` e `BATCH_ID`. Só recebe inserção. | `ingestion/load_bronze.py` |
| `SILVER` | `stg_infodengue__alerts` (incremental, merge por cidade + doença + semana) e `stg_ibge__municipalities` | dbt |
| `GOLD` | `dim_municipality`, `fct_dengue_weekly` (incremental) e `agg_dengue_sp_weekly` | dbt |

Bronze, silver e gold são schemas sem login. O dbt conecta como `DBT_RUNNER`, que recebe permissão por schema do
Oracle 23ai (`GRANT ... ON SCHEMA SILVER`) em vez de privilégio `ANY` no banco inteiro.

## Rodar local

Precisa de Docker e Python 3.12.

```bash
cp .env.example .env                 # troque as senhas
docker compose up -d --wait oracle   # Oracle 23ai Free em localhost:1522

python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
set -a && . ./.env && set +a                      # carrega as variáveis do .env

python -m ingestion.setup_oracle                  # schemas, usuários e tabelas do bronze
python -m ingestion.load_bronze ibge
python -m ingestion.load_bronze infodengue --from 202401 --to 202652

cd dbt && export DBT_PROFILES_DIR=.
dbt build
dbt docs generate && dbt docs serve
```

Airflow, com a DAG `infodengue_weekly` rodando toda segunda às 07:00:

```bash
docker compose up -d --build         # http://localhost:8086
```

## A DAG (Airflow + Cosmos)

![DAG no Airflow](docs/img/print_airflow.jpg)

- O Cosmos transforma cada modelo dbt numa tarefa do Airflow e roda os testes logo depois (`TestBehavior.AFTER_EACH`),
  além de um teste de freshness por fonte. Se um teste falha, para só o que depende daquele modelo.
- A DAG é montada pelo `manifest.json` gerado no build da imagem (`LoadMode.DBT_MANIFEST`). O scheduler não roda `dbt ls`
  a cada leitura do arquivo.
- O dbt tem um virtualenv próprio dentro da imagem, então as dependências não brigam com as do Airflow.
- A extração recarrega as últimas 8 semanas epidemiológicas, que são as que o InfoDengue revisa.
- `max_active_runs=1`, `catchup=False`, retry com backoff na API e um `Asset` avisando que o gold ficou pronto.

## CI/CD

![CI/CD](docs/img/cicd.png)

**CI**, em todo pull request:

1. `sqlfluff lint` nos modelos.
2. Um Oracle temporário (container `gvenzl/oracle-free` criado pelo próprio job e apagado no fim). O bronze vem de
   `tests/fixtures`, então o CI não depende da API pública.
3. **Slim CI**: o job gera o manifest da `main` e roda `dbt build --select +state:modified+ --state <manifest da main>`.
   Constrói só o que mudou no PR, os pais (porque o banco começa vazio) e os filhos. Num ambiente persistente, os pais
   viram `--defer`.
4. Um segundo lote repete quatro semanas com números revisados e o build roda de novo. Se o merge duplicar alguma linha,
   o teste de unicidade derruba o PR.
5. `dbt source freshness` e upload de `manifest.json` e `run_results.json`.
6. Build da imagem do Airflow e import da DAG lá dentro (teste de integridade).

![CI no GitHub Actions](docs/img/print_github_actions.jpg)

**CD**, no merge para a `main`:

1. Build da imagem do Airflow (DAG + ingestão + dbt + manifest) com push para o GHCR, com a tag do commit.
2. dbt docs publicado no GitHub Pages.

## Testes

- `unique`, `not_null`, `accepted_values`, `relationships` e um `unique_combination` sem pacote para o grão.
- Unit test no `fct_dengue_weekly` (nome do nível de alerta e flag de Rt > 1). O Oracle não aceita os nomes de CTE que o
  dbt-core gera para unit test, por isso existe o `macros/oracle_unit_test.sql`.
- Freshness: aviso com 8 dias sem dado e erro com 15.

## Estrutura

```
ingestion/          setup_oracle.py, load_bronze.py, cities.csv
dbt/                projeto dbt (models/silver, models/gold, macros, tests)
airflow/            Dockerfile e dags/infodengue_weekly.py
analysis/           gráfico a partir do gold
tests/              fixtures do CI e teste de integridade da DAG
.github/workflows   ci.yml e cd.yml
```

Dados: InfoDengue (Fiocruz/FGV) e IBGE, ambos públicos. O InfoDengue conta notificações (casos suspeitos), não casos
confirmados. Não é fonte oficial para decisão de saúde.
