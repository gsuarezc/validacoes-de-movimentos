#%%
import pandas as pd
from collections import defaultdict
from pathlib import Path

INPUT = Path("dados", "ordenado.csv")        # Debe estar ordenado por cartao + datahora
VIAJES = Path("dados", "viajes.csv")
RESUMEN = Path("dados", "resumen_cartao.csv")
CHUNKSIZE = 10_000
MAX_GAP_SEC = 3600           # 1 hora

# Estado por cartao: para construir la secuencia actual
# { cartao: {"start_paragem": str, "start_time": datetime,
#            "last_paragem": str, "last_time": datetime,
#            "count": int, "changed": bool } }
estado = {}

# Acumuladores para resumen
conteo = defaultdict(int)
dur_total = defaultdict(float)
salidas = defaultdict(lambda: defaultdict(int))
llegadas = defaultdict(lambda: defaultdict(int))

# Asegura que el archivo de salida exista y escribimos cabecera
with open(VIAJES, "w", encoding="utf-8", newline="") as fv:
    fv.write("cartao,paragem_salida,paragem_llegada,hora_salida,hora_llegada,duracion_seg,registros_en_secuencia\n")

    # Leemos por chunks
    for chunk in pd.read_csv(INPUT, chunksize=CHUNKSIZE, parse_dates=["datahora"]):
        # Iteramos fila a fila (manteniendo bajo uso de memoria)
        for _, row in chunk.iterrows():
            c = row["cartao"]
            p = row["paragem"]
            t = row["datahora"]

            if c not in estado:
                # iniciar nueva secuencia para este cartao
                estado[c] = {
                    "start_paragem": p,
                    "start_time": t,
                    "last_paragem": p,
                    "last_time": t,
                    "count": 1,
                    "changed": False  # si hubo cambio de paragem dentro de la secuencia
                }
                continue

            st = estado[c]
            gap = (t - st["last_time"]).total_seconds()

            if gap < MAX_GAP_SEC:
                # continúa la secuencia
                st["count"] += 1
                # si la parada actual difiere de la última, marcamos cambio
                if p != st["last_paragem"]:
                    st["changed"] = True
                # actualizamos último registro de la secuencia
                st["last_paragem"] = p
                st["last_time"] = t
            else:
                # la secuencia anterior se rompe: evaluar si genera un viaje
                if st["count"] >= 2 and st["start_paragem"] != st["last_paragem"] and st["changed"]:
                    dur = (st["last_time"] - st["start_time"]).total_seconds()
                    fv.write(
                        f"{c},{st['start_paragem']},{st['last_paragem']},{st['start_time'].isoformat()},{st['last_time'].isoformat()},{int(dur)},{st['count']}\n"
                    )
                    # acumular para resumen
                    conteo[c] += 1
                    dur_total[c] += dur
                    salidas[c][st["start_paragem"]] += 1
                    llegadas[c][st["last_paragem"]] += 1

                # iniciar nueva secuencia con el registro actual
                estado[c] = {
                    "start_paragem": p,
                    "start_time": t,
                    "last_paragem": p,
                    "last_time": t,
                    "count": 1,
                    "changed": False
                }

    # Al terminar todos los chunks, hay que evaluar secuencias abiertas
    for c, st in estado.items():
        if st["count"] >= 2 and st["start_paragem"] != st["last_paragem"] and st["changed"]:
            dur = (st["last_time"] - st["start_time"]).total_seconds()
            fv.write(
                f"{c},{st['start_paragem']},{st['last_paragem']},{st['start_time'].isoformat()},{st['last_time'].isoformat()},{int(dur)},{st['count']}\n"
            )
            conteo[c] += 1
            dur_total[c] += dur
            salidas[c][st["start_paragem"]] += 1
            llegadas[c][st["last_paragem"]] += 1

# Escribir resumen por cartao
with open(RESUMEN, "w", encoding="utf-8", newline="") as fr:
    fr.write("cartao,viajes,duracion_total_seg,duracion_media_seg,paragem_salida_frecuente,paragem_llegada_frecuente\n")
    for c in sorted(conteo.keys()):
        viajes = conteo[c]
        total = int(dur_total[c])
        media = int(total / viajes) if viajes > 0 else 0
        ps = max(salidas[c], key=salidas[c].get) if salidas[c] else ""
        pl = max(llegadas[c], key=llegadas[c].get) if llegadas[c] else ""
        fr.write(f"{c},{viajes},{total},{media},{ps},{pl}\n")

#%%
exit(0)

#%%
df = pd.read_csv(
    VIAJES, 
    parse_dates=["hora_salida", "hora_llegada"], 
    dtype={"cartao": 'category', "paragem_salida": 'category', "paragem_llegada": 'category', "duracion_seg": float})
df.info()