from pathlib import Path
import uuid
import random
from datetime import datetime, timedelta
import pandas as pd
import os

# parámetros
SEED = 42
N_CARDS = 150
TOTAL_ROWS = 200000
MAX_DAYS_BACK = 90
MIN_OCCURRENCE = 1
MAX_OCCURRENCE = 5 * 5 * MAX_DAYS_BACK  # suficientemente grande para permitir TOTAL_ROWS

random.seed(SEED)

# validaciones
if MIN_OCCURRENCE * N_CARDS > TOTAL_ROWS:
    raise ValueError("MIN_OCCURRENCE demasiado alto para TOTAL_ROWS y N_CARDS.")
if MAX_OCCURRENCE * N_CARDS < TOTAL_ROWS:
    raise ValueError("MAX_OCCURRENCE demasiado bajo para alcanzar TOTAL_ROWS con N_CARDS.")

# generar 10 UUIDs
cards = [str(uuid.uuid4()) for _ in range(N_CARDS)]

# distribuir ocurrencias
occurrences = {c: MIN_OCCURRENCE for c in cards}
remaining = TOTAL_ROWS - sum(occurrences.values())
max_add = {c: MAX_OCCURRENCE - MIN_OCCURRENCE for c in cards}

while remaining > 0:
    c = random.choice(cards)
    if max_add[c] <= 0:
        continue
    add = random.randint(1, min(max_add[c], remaining))
    occurrences[c] += add
    max_add[c] -= add
    remaining -= add

# preparar timestamps base
now = datetime.utcnow()
bases = {c: now - timedelta(days=random.uniform(0, MAX_DAYS_BACK)) for c in cards}
current_ts = {c: bases[c] for c in cards}

rows = []
paragens = ['paragem1', 'paragem2', 'paragem3', 'paragem4']

# generar filas
for c in cards:
    occ = occurrences[c]
    for i in range(occ):
        if i == 0:
            ts = current_ts[c]
        else:
            if random.random() < 0.5:
                delta = timedelta(minutes=random.uniform(0.5, 55))
            else:
                delta = timedelta(hours=random.uniform(1.5, 72))
            current_ts[c] = current_ts[c] + delta
            ts = current_ts[c]

        rows.append({
            "cartao": c,
            "datahora": ts.isoformat() + "Z",
            "paragem": random.choice(paragens)
        })

# ajustar tamaño exacto
if len(rows) > TOTAL_ROWS:
    rows = rows[:TOTAL_ROWS]
elif len(rows) < TOTAL_ROWS:
    idx = 0
    while len(rows) < TOTAL_ROWS:
        c = cards[idx % N_CARDS]
        if random.random() < 0.5:
            delta = timedelta(minutes=random.uniform(0.5, 55))
        else:
            delta = timedelta(hours=random.uniform(1.5, 72))
        current_ts[c] = current_ts[c] + delta
        rows.append({
            "cartao": c,
            "datahora": current_ts[c].isoformat() + "Z",
            "paragem": random.choice(paragens)
        })
        idx += 1

# crear DataFrame y mezclar
df = pd.DataFrame(rows)
df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)

# exportar CSV
output_file = os.path.join("dados", "cartoes_200k.csv")
df.to_csv(output_file, index=False)

print(f"Archivo '{output_file}' creado con {len(df)} filas.")
print(df.head(10))
