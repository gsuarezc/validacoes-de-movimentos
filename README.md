# Sistema de Análise de Movimentos de Cartões de Transporte Público

Este projeto gera dados simulados de movimentos de cartões de transporte público e analisa padrões de viagem entre paragens (estações/paradas).

## Visão Geral do Fluxo

O projeto consiste em 5 arquivos Python que processam dados de cartões de transporte em sequência:

```
01-genera-csv.py → 02-crea-chunks-ordenados.py → 03-verificar-entradas-saidas.py → 04-verificar-viagem-cartao.py → 05-verificar-viagens-multiple-paragens.py
```

## Descrição dos Arquivos

### 01-genera-csv.py
Gera um CSV fictício de movimentos de cartões de transporte público.

**O que faz:**
- Cria 150 cartões fictícios com 200.000 registros totais
- Gera timestamps distribuídos em 90 dias anteriores
- Cada cartão visita aleatoriamente entre 4 paragens (paragem1-4)
- Inclui períodos de atividade (minutos) e períodos de inatividade (horas) entre registros

**Entrada:** Nenhuma
**Saída:** `dados/cartoes_200k.csv`

---

### 02-crea-chunks-ordenados.py
Divide o CSV gerado em múltiplos arquivos para processamento eficiente e os ordena.

**O que faz:**
- Lê o arquivo `cartoes_200k.csv` e o divide em chunks de 10.000 linhas
- Ordena cada chunk por: `cartao`, `datahora`, `orig_pos`
- Junta todos os chunks em um único arquivo ordenado usando `heapq.merge`

**Entrada:** `dados/cartoes_200k.csv`
**Saída:** `dados/ordenado.csv` (arquivo ordenado por cartão + datahora)

---

### 03-verificar-entradas-saidas.py
Analisa o CSV ordenado e gera um CSV de viagens com origem, destino, tempo de saída, tempo de entrada e tempo de duração.

**O que faz:**
- Lê o arquivo `ordenado.csv` em chunks de 10.000 linhas
- Para cada cartão, rastreia a última paragem visitada
- Detecta transições válidas (gap temporal < 1 hora)
- Gera registros de viagem: `cartao`, `paragem_salida`, `paragem_llegada`, `hora_salida`, `hora_llegada`

**Entrada:** `dados/ordenado.csv`
**Saída:** `dados/viajes.csv`

**Lógica:**
```python
if diff < 3600:  # Gap menor que 1 hora
    # Gera registro de viagem
```

---

### 04-verificar-viagem-cartao.py
Analisa viagens por cartão individual e verifica padrões de movimento.

**O que faz:**
- Lê o arquivo `ordenado.csv` gerado pelo arquivo 02
- Analisa cada cartão individualmente
- Verifica se o cartão visitou múltiplas paragens em sequências válidas
- Gera informações sobre viagens completas (origem ≠ destino)

**Entrada:** `dados/ordenado.csv`
**Saída:** Dados filtrados por cartão individual

---

### 05-verificar-viagens-multiple-paragens.py
Analisa e gera CSV de viagens com múltiplas paragens, com tempo de saída, tempo de entrada e duração.

**O que faz:**
- Lê o arquivo `ordenado.csv` ordenado por cartão + datahora
- Mantém estado por cartão: `{cartao: {"paragem": str, "datahora": datetime}}`
- Para cada transição válida (gap < 1 hora):
  - Registra saída de `paragem_salida`
  - Registra chegada em `paragem_llegada`
  - Calcula `duracion_seg` (tempo em segundos)
  - Conta número de registros na sequência
- Gera resumo estatístico por cartão:
  - Total de viagens
  - Duração média
  - Paragem de saída mais frequente
  - Paragem de chegada mais frequente

**Entrada:** `dados/ordenado.csv`
**Saída:** 
- `dados/viajes.csv` (viagens de cada cartão)
- `dados/resumen_cartao.csv` (resumo estatístico)

**Lógica principal:**
```python
gap = (t - st["last_time"]).total_seconds()
if gap < MAX_GAP_SEC:
    # Continua a sequência
    st["count"] += 1
    if p != st["last_paragem"]:
        st["changed"] = True  # Houve mudança de paragem
else:
    # Gera viagem: paragem_salida != paragem_llegada
    # E "changed" = True (visitou múltiplas paragens)
```

---

## Estrutura de Dados

### Colunas do CSV de viagens (`viajes.csv`)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| cartao | string | ID do cartão (UUID) |
| paragem_salida | string | ID da paragem de saída (paragem1-4) |
| paragem_llegada | string | ID da paragem de chegada |
| hora_salida | datetime | Hora da saída (ISO 8601) |
| hora_llegada | datetime | Hora da chegada (ISO 8601) |
| duracion_seg | int | Duração da viagem em segundos |
| registros_en_secuencia | int | Número de registros na sequência (opcional) |

---

## Requisitos

- Python 3.x
- pandas
- csv

---

## Uso

```bash
# 1. Gerar dados brutos
python 01-genera-csv.py

# 2. Ordenar e dividir em chunks
python 02-crea-chunks-ordenados.py

# 3. Extrair viagens
python 03-verificar-entradas-saidas.py

# 4. Extrair viagens e Analisar por cartão
python 04-verificar-viagem-cartao.py

# 5. Extrair viagens, Analisar múltiplas paragens e gerar resumo
python 05-verificar-viagens-multiple-paragens.py
```

---

## Arquivos Gerados

| Arquivo | Descrição |
|---------|-----|
| `dados/cartoes_200k.csv` | Dados brutos de cartões |
| `dados/ordenado.csv` | Dados ordenados por cartão + datahora |
| `dados/viajes.csv` | CSV de viagens com origem, destino e tempos |
| `dados/resumen_cartao.csv` | Resumo estatístico por cartão |
| `tmp_chunks/chunk_*.csv` | Chunks temporários de ordenação |
