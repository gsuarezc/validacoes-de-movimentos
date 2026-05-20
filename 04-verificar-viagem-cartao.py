#%%
import pandas as pd
from datetime import datetime
from collections import defaultdict
from pathlib import Path

INPUT = Path("dados", "ordenado.csv")                 # Debe estar ordenado por cartao + datahora
VIAJES = Path("dados", "viajes.csv")
RESUMEN = Path("dados", "resumen_cartao.csv")
CHUNKSIZE = 10_000

# Estado por cartao
estado = {}   # { cartao: {"paragem": str, "datahora": datetime} }

# Acumuladores para el resumen
conteo = defaultdict(int)
dur_total = defaultdict(float)
salidas = defaultdict(lambda: defaultdict(int))
llegadas = defaultdict(lambda: defaultdict(int))

# Archivo de viajes
with open(VIAJES, "w", encoding="utf-8", newline="") as fv:
    fv.write("cartao,paragem_salida,paragem_llegada,hora_salida,hora_llegada,duracion_seg\n")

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
                        # Guardar viaje
                        fv.write(
                            f"{c},{p_ant},{p},{t_ant.isoformat()},{t.isoformat()},{diff}\n"
                        )

                        # Acumular para resumen
                        conteo[c] += 1
                        dur_total[c] += diff
                        salidas[c][p_ant] += 1
                        llegadas[c][p] += 1

            # Actualizar estado
            estado[c] = {"paragem": p, "datahora": t}

# Crear resumen
with open(RESUMEN, "w", encoding="utf-8", newline="") as fr:
    fr.write("cartao,viajes,duracion_total_seg,duracion_media_seg,paragem_salida_frecuente,paragem_llegada_frecuente\n")

    for c in conteo.keys():
        viajes = conteo[c]
        total = dur_total[c]
        media = total / viajes if viajes > 0 else 0

        # Paragem más frecuente
        ps = max(salidas[c], key=salidas[c].get) if salidas[c] else ""
        pl = max(llegadas[c], key=llegadas[c].get) if llegadas[c] else ""

        fr.write(f"{c},{viajes},{total},{media},{ps},{pl}\n")
print(f"Archivo '{VIAJES}' creado con los viajes extraídos.")
print(f"Archivo '{RESUMEN}' creado con el resumen por cartao.")

#%%
exit(0)

#%%
df = pd.read_csv(
    VIAJES, 
    parse_dates=["hora_salida", "hora_llegada"], 
    dtype={"cartao": 'category', "paragem_salida": 'category', "paragem_llegada": 'category', "duracion_seg": float})
df.info()