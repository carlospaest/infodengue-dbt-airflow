"""Gráfico a partir do GOLD.AGG_DENGUE_SP_WEEKLY: casos por semana epidemiológica, uma linha por ano.

    python analysis/chart_weekly.py      # gera docs/img/weekly_cases_pt.png e _en.png
Precisa de matplotlib, oracledb e das variáveis do .env.
"""
import os

import matplotlib.pyplot as plt
import oracledb

TEXT = {
    "en": ("Dengue cases per week, 20 largest cities of São Paulo state",
           "Epidemiological week", "Notified cases (recent weeks: nowcast)", "April 2026",
           "Source: InfoDengue (Fiocruz/FGV) · Oracle GOLD.AGG_DENGUE_SP_WEEKLY"),
    "pt": ("Casos de dengue por semana, 20 maiores cidades de SP",
           "Semana epidemiológica", "Casos notificados (semanas recentes: nowcast)", "Abril de 2026",
           "Fonte: InfoDengue (Fiocruz/FGV) · Oracle GOLD.AGG_DENGUE_SP_WEEKLY"),
}

conn = oracledb.connect(user="DBT_RUNNER", password=os.environ["DBT_ORACLE_PASSWORD"], dsn=os.environ["ORACLE_DSN"])
rows = conn.cursor().execute(
    "SELECT epi_year, epi_week_number, cases_estimated FROM GOLD.AGG_DENGUE_SP_WEEKLY "
    "WHERE disease = 'dengue' ORDER BY 1, 2").fetchall()
series = {}
for y, w, c in rows:
    series.setdefault(y, ([], []))
    series[y][0].append(w)
    series[y][1].append(c)

colors = {2024: "#9aa5b1", 2025: "#e0a458", 2026: "#c0392b"}
for lang, (title, xl, yl, band, src) in TEXT.items():
    fig, ax = plt.subplots(figsize=(11, 5.6), dpi=150)
    ax.axvspan(14, 18, color="#c0392b", alpha=0.08, lw=0)
    for y, (w, c) in sorted(series.items()):
        ax.plot(w, c, color=colors.get(y, "#333"), lw=2.6 if y == 2026 else 1.8, label=str(y))
    ax.text(16, max(max(c) for _, c in series.values()) * 1.02, band, ha="center", va="bottom", color="#c0392b", fontsize=10)
    ax.set_title(title, loc="left", fontsize=14, pad=22)
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    ax.set_xlim(1, 53)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f}k")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.text(0.01, 0.01, src, fontsize=8, color="#666")
    fig.tight_layout()
    fig.savefig(f"docs/img/weekly_cases_{lang}.png")
    print(f"docs/img/weekly_cases_{lang}.png")
