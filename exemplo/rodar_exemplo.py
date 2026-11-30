"""Gera 8 meses de DRE fictícia de uma clínica e roda as análises.

Uso:
    pip install pandas numpy
    python exemplo/rodar_exemplo.py
"""
import numpy as np
import pandas as pd

from motor_analise import Analise, classificar_no_arvore, moeda, pct

# Plano de contas fictício: (grupo, conta, valor médio mensal)
PLANO = [
    ("Receitas", "Consultas particulares", 180_000),
    ("Receitas", "Convênios", 140_000),
    ("Receitas", "Exames", 60_000),
    ("Custos", "Profissionais", -120_000),
    ("Custos", "Laboratório", -45_000),
    ("Custos", "Materiais médicos", -30_000),
    ("Despesas", "Folha administrativa", -38_000),
    ("Despesas", "Aluguel", -18_000),
    ("Despesas", "Tarifas bancárias", -2_500),
    ("Despesas", "Marketing", -6_000),
]
MESES = ["Nov/2025", "Dez/2025", "Jan/2026", "Fev/2026", "Mar/2026", "Abr/2026", "Mai/2026", "Jun/2026"]


def gerar_dados(seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    linhas = []
    for mes in MESES:
        for grupo, conta, media in PLANO:
            valor = media * rng.normal(1, 0.06)
            # Eventos plantados no último mês para as análises encontrarem
            if mes == "Jun/2026" and conta == "Laboratório":
                valor = media * 1.7
            if mes == "Jun/2026" and conta == "Convênios":
                valor = media * 1.25
            linhas.append({"periodo": mes, "grupo": grupo, "conta": conta, "valor": round(valor, 2)})
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    print("Classificação de linhas da DRE exportada:")
    for linha in ["RECEITAS OPERACIONAIS (A)", "↑ Convênios", "MARGEM BRUTA %", "RESULTADO OPERACIONAL (A+B+C)", "Pessoal"]:
        print(f"  {linha:<35} -> {classificar_no_arvore(linha).name}")

    df = gerar_dados()
    analise = Analise(df, "Jun/2026")

    k = analise.kpis("Jun/2026")
    print(f"\nJun/2026: receita {moeda(k['receita'])}, resultado {moeda(k['resultado'])}, margem {pct(k['margem'])}")

    print(analise.ponte())
    print(analise.fora_do_padrao())
