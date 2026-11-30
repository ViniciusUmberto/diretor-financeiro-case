# Diretor Financeiro

**Sistema web de análise financeira gerencial, em produção para uma consultoria de controladoria.**

Lê as DREs exportadas do sistema financeiro (Nibo), organiza os números por empresa, centro de custo e grupo econômico, e entrega ao controller uma visão executiva, um assistente que explica os resultados e a apresentação da reunião de diretoria pronta em PowerPoint.

> Este repositório é uma vitrine. O código completo é do cliente e roda no servidor dele, por isso não está publicado. Aqui estão a arquitetura, as telas (com dados fictícios) e uma versão simplificada e executável do motor de análises.

---

## O problema

Um controller levava **até 3 dias por cliente** para preparar a apresentação mensal de resultados. Os dados já existiam no sistema financeiro; o trabalho estava em exportar, tratar em planilhas, calcular indicadores e montar os slides à mão, cliente por cliente.

## A solução

```
DRE exportada do Nibo  →  importação e validação  →  banco de dados  →  análises  →  telas e PowerPoint
```

- **Importação:** recebe as planilhas do Nibo, encontra o cabeçalho certo, classifica cada linha da DRE (grupo, subgrupo, conta, totalizador ou indicador) e grava a estrutura no banco.
- **Visão executiva:** receita, custos, lucro bruto, despesas, resultado, margem e variação de caixa, com evolução mensal, gráfico de formação do resultado e mapa de "para onde foi o dinheiro".
- **Consolidação:** junta várias empresas e centros de custo de um mesmo grupo econômico numa visão única.
- **Assistente:** responde perguntas como "por que o resultado mudou?", "o que está fora do padrão?" e "onde está concentrado o gasto?", e simula cenários ("e se cortar 10% da maior despesa?"). Todos os números saem de cálculos determinísticos, sem IA inventando valores.
- **Alertas automáticos:** resultado negativo, caixa negativo em sequência, queda de receita, margem abaixo da média e contas fora do padrão.
- **Apresentação executiva:** gera o PowerPoint da reunião de diretoria a partir de um template, em um clique.
- **Operação:** login com sessões, bloqueio após tentativas erradas, redefinição de senha pelo administrador, histórico auditável de ações e painel de administração.

## Telas

Dados fictícios.

**Visão executiva**
![Visão executiva](docs/visao-executiva.png)

**Detalhamento do resultado**
![Detalhamento](docs/detalhamento.png)

**Assistente com alertas do mês**
![Assistente](docs/assistente.png)

**Resposta do assistente: por que o resultado mudou**
![Ponte de resultado](docs/ponte-resultado.png)

**Geração da apresentação executiva**
![Apresentação](docs/apresentacao.png)

Vídeo do sistema funcionando no [meu portfólio](https://vinicius-umberto-portfolio-seven.vercel.app/).

## Arquitetura

```mermaid
flowchart LR
    U[Controller] -->|HTTPS| C[Caddy]
    C --> W[Next.js · React · ECharts]
    W -->|/api| A[FastAPI]
    A --> S[Serviços de análise<br/>Pandas · NumPy]
    A --> P[Gerador de PowerPoint<br/>python-pptx]
    A --> D[(PostgreSQL)]
    N[DRE exportada do Nibo<br/>Excel] -->|upload| A
    G[GitHub Actions] -->|deploy| V[VPS · Docker Compose]
```

| Camada | Tecnologias |
|---|---|
| Front-end | Next.js, React, TypeScript, Tailwind CSS, ECharts |
| API | Python, FastAPI, SQLAlchemy |
| Dados | PostgreSQL, migrações com Alembic, Pandas e NumPy |
| Relatórios | python-pptx, com template da apresentação |
| Infraestrutura | Docker Compose, Caddy (HTTPS), GitHub Actions com deploy automático em VPS |

## Como funciona o motor de análises

A pasta [`exemplo/`](exemplo) tem uma versão simplificada e independente do motor real, com dados fictícios. Ela mostra três peças:

1. **Classificação das linhas da DRE.** O Nibo exporta uma lista plana; a hierarquia está escondida na forma do texto (setas, letras entre parênteses, sinais de igual). A função `classificar_no_arvore` reconstrói essa árvore.
2. **Ponte de resultado.** Compara dois meses conta a conta e mostra o que mais ajudou e o que mais pesou contra o resultado.
3. **Contas fora do padrão.** Compara cada conta com a média dos 6 meses anteriores. Só sinaliza o que é relevante em valor (1% da receita média ou R$ 1.000) e em percentual, para não gerar alarme com centavos.

```bash
pip install pandas numpy
python exemplo/rodar_exemplo.py
```

Saída (trecho):

```
## Por que o resultado melhorou: Mai/2026 → Jun/2026
O resultado operacional melhorou R$ 2.488: de R$ 126.924 em Mai/2026 para R$ 129.412 em Jun/2026.
Pesou contra: Laboratório (-R$ 33.064); Profissionais (-R$ 7.847); Exames (-R$ 2.126).
Ajudou: Convênios (+R$ 38.892); Consultas particulares (+R$ 4.793); Folha administrativa (+R$ 2.795).

## Contas fora do padrão em Jun/2026
Comparei cada conta de Jun/2026 com a média dos 6 meses anteriores: 1 fora do padrão, 1 piorando o resultado.
```

---

Desenvolvido por **Vinicius Umberto** · [Portfólio](https://vinicius-umberto-portfolio-seven.vercel.app/) · [LinkedIn](https://www.linkedin.com/in/vinicius-umberto/)
