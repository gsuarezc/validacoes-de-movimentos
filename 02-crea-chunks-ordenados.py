#%%
import os

import pandas as pd
from pathlib import Path

infile = os.path.join("dados", "cartoes_200k.csv")
tmp_dir = Path("tmp_chunks"); tmp_dir.mkdir(exist_ok=True)
chunksize = 10_000
start = 0

for i, chunk in enumerate(pd.read_csv(infile, chunksize=chunksize, parse_dates=["datahora"])):
    # normalizar datahora a ISO (o timestamp)
    chunk["datahora"] = chunk["datahora"].dt.strftime("%Y-%m-%dT%H:%M:%S")
    # añadir posición original
    chunk["orig_pos"] = range(start, start + len(chunk))
    start += len(chunk)
    # ordenar por las 3 claves
    chunk.sort_values(["cartao", "datahora", "orig_pos"], inplace=True)
    chunk.to_csv(tmp_dir / f"chunk_{i}.csv", index=False)

#%%
import csv
import heapq

def row_generator(path):
    f = open(path, newline='', encoding='utf-8')
    reader = csv.DictReader(f)
    for r in reader:
        # convertir orig_pos a int para comparaciones correctas
        r["orig_pos"] = int(r["orig_pos"])
        # clave de ordenación como tupla
        key = (r["cartao"], r["datahora"], r["orig_pos"])
        yield (key, r)
    f.close()

paths = sorted(tmp_dir.glob("chunk_*.csv"))
gens = [row_generator(p) for p in paths]

with open(os.path.join("dados", "ordenado.csv"), "w", newline='', encoding='utf-8') as out:
    # obtener fieldnames desde el primer chunk
    with open(paths[0], newline='', encoding='utf-8') as f0:
        fieldnames = next(csv.DictReader(f0)).keys()
    writer = csv.DictWriter(out, fieldnames=list(fieldnames))
    writer.writeheader()

    # heapq.merge sobre generadores que devuelven (key, row)
    for key, row in heapq.merge(*gens):
        writer.writerow(row)
del gens  # cerrar archivos
del row_generator  # cerrar archivos
print(f"Archivo 'ordenado.csv' creado con {start} filas.")