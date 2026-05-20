#%%
import pandas as pd
from datetime import datetime
from pathlib import Path

INPUT = Path("dados", "ordenado.csv")                 # Debe estar ordenado por cartao + datahora
OUTPUT = Path("dados", "viajes.csv")
CHUNKSIZE = 10_000

# Estado por cartao:
# { cartao: {"paragem": str, "datahora": datetime} }
estado = {}

# Abrimos archivo de salida
with open(OUTPUT, "w", encoding="utf-8", newline="") as fout:
    fout.write("cartao,paragem_salida,paragem_llegada,hora_salida,hora_llegada\n")

    for chunk in pd.read_csv(INPUT, chunksize=CHUNKSIZE, parse_dates=["datahora"]):

        for idx, row in chunk.iterrows():
            c = row["cartao"]
            p = row["paragem"]
            t = row["datahora"]

            if c in estado:
                p_ant = estado[c]["paragem"]
                t_ant = estado[c]["datahora"]

                # ¿Cambio de parada?
                if p_ant != p:
                    diff = (t - t_ant).total_seconds()

                    # ¿Transición válida (< 1 hora)?
                    if diff < 3600:
                        fout.write(
                            f"{c},{p_ant},{p},{t_ant.isoformat()},{t.isoformat()}\n"
                        )

            # Actualizar estado
            estado[c] = {"paragem": p, "datahora": t}
print(f"Archivo '{OUTPUT}' creado con los viajes extraídos.")