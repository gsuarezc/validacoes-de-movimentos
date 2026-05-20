#%%
""" 
Verificar viagens con múltiples paragens intermedias, aplicando truncado de secuencia si el span supera 1 hora y hay más de 3 registros.
Reglas: 
- Un viaje se define como una secuencia de registros para un mismo cartao donde el gap entre registros consecutivos es < 1 hora.
- Si el span total de la secuencia supera 1 hora y hay más de 3 registros, se busca un punto de corte (último registro dentro de la primera hora) para emitir un viaje y reiniciar la secuencia.
- Al finalizar la lectura, se evalúan las secuencias abiertas aplicando la misma lógica de truncado.
- Se acumulan estadísticas para un resumen por cartao.
"""

import pandas as pd
from collections import defaultdict, deque
from pathlib import Path

INPUT = Path("dados", "ordenado.csv")        # Debe estar ordenado por cartao + datahora
VIAJES = Path("dados", "viajes.csv")
RESUMEN = Path("dados", "resumen_cartao.csv")
CHUNKSIZE = 10_000
MAX_GAP_SEC = 3600           # 1 hora

# Estado por cartao: guardamos la secuencia actual como lista de tuplas (paragem, time)
# { cartao: [ (paragem, datetime), ... ] }
secuencias = {}

# Acumuladores para resumen
conteo = defaultdict(int)
dur_total = defaultdict(float)
salidas = defaultdict(lambda: defaultdict(int))
llegadas = defaultdict(lambda: defaultdict(int))

def emitir_viaje(fv, c, start_par, end_par, t_start, t_end, n_regs):
    dur = (t_end - t_start).total_seconds()
    fv.write(f"{c},{start_par},{end_par},{t_start.isoformat()},{t_end.isoformat()},{int(dur)},{n_regs}\n")
    conteo[c] += 1
    dur_total[c] += dur
    salidas[c][start_par] += 1
    llegadas[c][end_par] += 1

# Abrir archivo de viajes y escribir cabecera
with open(VIAJES, "w", encoding="utf-8", newline="") as fv:
    fv.write("cartao,paragem_salida,paragem_llegada,hora_salida,hora_llegada,duracion_seg,registros_en_secuencia\n")

    # Leer por chunks
    for chunk in pd.read_csv(INPUT, chunksize=CHUNKSIZE, parse_dates=["datahora"]):
        for _, row in chunk.iterrows():
            c = row["cartao"]
            p = row["paragem"]
            t = row["datahora"]

            seq = secuencias.get(c)
            if seq is None:
                # iniciar nueva secuencia
                secuencias[c] = [(p, t)]
                continue

            # comprobar gap respecto al último registro de la secuencia
            last_time = seq[-1][1]
            gap = (t - last_time).total_seconds()

            if gap < MAX_GAP_SEC:
                # añadir al final de la secuencia
                seq.append((p, t))

                # comprobar truncado: si span desde inicio > 1h y count > 3
                start_time = seq[0][1]
                total_span = (seq[-1][1] - start_time).total_seconds()
                if total_span > MAX_GAP_SEC and len(seq) > 3:
                    # buscar el último índice i tal que seq[i].time - start_time < 1h
                    cutoff_idx = None
                    for i in range(len(seq)-1, -1, -1):
                        if (seq[i][1] - start_time).total_seconds() < MAX_GAP_SEC:
                            cutoff_idx = i
                            break

                    # Si encontramos un cutoff válido y produce un viaje (paradas distintas)
                    if cutoff_idx is not None and cutoff_idx >= 1:
                        start_par, start_t = seq[0]
                        end_par, end_t = seq[cutoff_idx]
                        # verificar que haya cambio de parada entre inicio y llegada
                        if start_par != end_par:
                            emitir_viaje(fv, c, start_par, end_par, start_t, end_t, cutoff_idx + 1)

                        # Reiniciar la secuencia con los registros posteriores al cutoff
                        remaining = seq[cutoff_idx + 1 :]
                        if remaining:
                            secuencias[c] = remaining.copy()
                        else:
                            # no quedan registros, eliminar secuencia
                            del secuencias[c]
            else:
                # la secuencia se rompe: evaluar la secuencia anterior normalmente
                if len(seq) >= 2:
                    start_par, start_t = seq[0]
                    end_par, end_t = seq[-1]
                    # verificar que haya cambio de parada en la secuencia
                    if start_par != end_par:
                        emitir_viaje(fv, c, start_par, end_par, start_t, end_t, len(seq))
                # iniciar nueva secuencia con el registro actual
                secuencias[c] = [(p, t)]

    # Al terminar todos los chunks, evaluar secuencias abiertas
    for c, seq in secuencias.items():
        if not seq:
            continue
        start_par, start_t = seq[0]
        end_par, end_t = seq[-1]
        # aplicar la misma regla de truncado final
        total_span = (end_t - start_t).total_seconds()
        if total_span > MAX_GAP_SEC and len(seq) > 3:
            # buscar último índice i con time - start < 1h
            cutoff_idx = None
            for i in range(len(seq)-1, -1, -1):
                if (seq[i][1] - start_t).total_seconds() < MAX_GAP_SEC:
                    cutoff_idx = i
                    break
            if cutoff_idx is not None and cutoff_idx >= 1:
                end_par2, end_t2 = seq[cutoff_idx]
                if start_par != end_par2:
                    emitir_viaje(fv, c, start_par, end_par2, start_t, end_t2, cutoff_idx + 1)
        else:
            if len(seq) >= 2 and start_par != end_par:
                emitir_viaje(fv, c, start_par, end_par, start_t, end_t, len(seq))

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
