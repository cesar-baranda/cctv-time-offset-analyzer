# -*- coding: utf-8 -*-
"""
Analisis de desfase horario en videos CCTV para conteo vehicular.
- Lee el reloj incrustado en la esquina superior izquierda mediante OCR.
- Mide luminosidad de una region configurable de la escena.
- Detecta transiciones aproximadas de claridad/oscuridad.
- Compara los eventos con crepusculo civil, amanecer, atardecer y fin del
  crepusculo civil calculados para Villeta, Paraguay.
- Exporta un Excel con muestras, resumen y desfases estimados.

IMPORTANTE:
La luminosidad NO identifica por si sola un evento solar exacto. Las
transiciones son candidatas que deben revisarse visualmente antes de corregir
el conteo. No se modifica ningun video ni archivo original.
"""

from pathlib import Path
from datetime import datetime, timedelta
import re
import tkinter as tk
from tkinter import filedialog, messagebox

import cv2
import numpy as np
import pandas as pd
import pytesseract
from astral import Observer
from astral.sun import dawn, sunrise, sunset, dusk
from zoneinfo import ZoneInfo


# ---------------------- CONFIGURACION DEL USUARIO ----------------------

# El reloj mostrado por la camara parece estar 4 dias atrasado:
# 29/08 en el video corresponderia a 02/09 real => sumar 4 dias.
DESFASE_FECHA_DIAS = 4

# Ubicacion aproximada del proyecto en Villeta, Paraguay.
LATITUD = -25.50
LONGITUD = -57.45
ZONA_HORARIA = "America/Asuncion"

# Frecuencia de analisis.
INTERVALO_SEGUNDOS = 10

# Region para medir luminosidad: porcentajes de la imagen (x1, y1, x2, y2).
ROI_LUMINOSIDAD = (0.10, 0.25, 0.80, 0.90)

# Region OCR: esquina superior izquierda, expresada en porcentajes.
ROI_RELOJ = (0.00, 0.00, 0.48, 0.16)

# Ruta de Tesseract en Windows. Si esta en PATH, dejar como None.
TESSERACT_EXE = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Limite de años aceptados por el OCR.
# Ajustalo si el reloj corresponde a otro año.
ANIO_MINIMO_VALIDO = 2025
ANIO_MAXIMO_VALIDO = 2027

# ---------------------------------------------------------------------


def configurar_tesseract():
    if TESSERACT_EXE and Path(TESSERACT_EXE).exists():
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_EXE


def recortar_porcentaje(frame, roi):
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = roi
    return frame[int(y1*h):int(y2*h), int(x1*w):int(x2*w)]


def leer_reloj(frame):
    """Devuelve datetime del reloj incrustado o None si no logra leerlo."""
    img = recortar_porcentaje(frame, ROI_RELOJ)

    if img.size == 0:
        return None

    img = cv2.resize(
        img,
        None,
        fx=2.5,
        fy=2.5,
        interpolation=cv2.INTER_CUBIC
    )

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)

    versiones = [
        cv2.threshold(
            gray,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )[1],
        cv2.threshold(
            gray,
            145,
            255,
            cv2.THRESH_BINARY
        )[1],
    ]

    config = (
        "--psm 6 -c tessedit_char_whitelist="
        "0123456789-/:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    )

    for procesada in versiones:
        texto = pytesseract.image_to_string(procesada, config=config)
        texto = texto.replace("O", "0").replace("o", "0").replace("I", "1")

        fecha = re.search(
            r"(\d{2})[-/](\d{2})[-/](\d{4})",
            texto
        )
        hora = re.search(
            r"(\d{2}):(\d{2}):(\d{2})",
            texto
        )

        if fecha and hora:
            try:
                # El reloj observado usa MM-DD-YYYY.
                mes, dia, anio = map(int, fecha.groups())
                hh, mm, ss = map(int, hora.groups())

                if anio < ANIO_MINIMO_VALIDO or anio > ANIO_MAXIMO_VALIDO:
                    continue

                if not (1 <= mes <= 12):
                    continue

                if not (1 <= dia <= 31):
                    continue

                if not (0 <= hh <= 23):
                    continue

                if not (0 <= mm <= 59):
                    continue

                if not (0 <= ss <= 59):
                    continue

                return datetime(anio, mes, dia, hh, mm, ss)

            except ValueError:
                pass

    return None


def medir_luminosidad(frame):
    roi = recortar_porcentaje(frame, ROI_LUMINOSIDAD)

    if roi.size == 0:
        return np.nan

    gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    return float(np.median(gris))


def detectar_transiciones(df):
    """
    Detecta cruces aproximados entre el nivel oscuro y claro.
    Devuelve tiempos de video (segundos), no horas solares exactas.
    """
    if len(df) < 10:
        return (
            None,
            None,
            "Pocas muestras para detectar transiciones."
        )

    serie = df["luminosidad"].astype(float)
    serie_suave = serie.rolling(
        window=5,
        center=True,
        min_periods=1
    ).median()

    q10 = float(serie_suave.quantile(0.10))
    q90 = float(serie_suave.quantile(0.90))
    rango = q90 - q10

    if not np.isfinite(rango) or rango < 8:
        return (
            None,
            None,
            "Variacion de luminosidad insuficiente."
        )

    umbral = q10 + 0.50 * rango
    tiempos = df["seg_video"].to_numpy()
    valores = serie_suave.to_numpy()

    dawn_idx = None
    dusk_idx = None

    for i in range(1, len(valores)):
        if (
            dawn_idx is None
            and valores[i-1] < umbral <= valores[i]
        ):
            dawn_idx = i

        if (
            valores[i-1] >= umbral
            and valores[i] < umbral
        ):
            dusk_idx = i

    dawn_sec = (
        float(tiempos[dawn_idx])
        if dawn_idx is not None
        else None
    )

    dusk_sec = (
        float(tiempos[dusk_idx])
        if dusk_idx is not None
        else None
    )

    nota = (
        f"Umbral de luminosidad={umbral:.1f}; "
        f"q10={q10:.1f}; q90={q90:.1f}"
    )

    return dawn_sec, dusk_sec, nota


def interpolar_relojes(df):
    """Completa lecturas OCR fallidas usando el tiempo transcurrido del video."""
    d = df.copy()

    d["reloj_ocr"] = pd.to_datetime(
        d["reloj_ocr"],
        errors="coerce"
    )

    # Rechaza OCRs con años imposibles o fuera del rango esperado.
    valido = (
        d["reloj_ocr"].notna()
        & d["reloj_ocr"].dt.year.between(
            ANIO_MINIMO_VALIDO,
            ANIO_MAXIMO_VALIDO
        )
    )

    d.loc[~valido, "reloj_ocr"] = pd.NaT
    validos = d["reloj_ocr"].notna()

    if validos.sum() == 0:
        d["reloj_estimado"] = pd.NaT
        return d

    primer_idx = validos[validos].index[0]
    ancla = d.loc[primer_idx, "reloj_ocr"]
    seg_ancla = d.loc[primer_idx, "seg_video"]

    estimados = [
        ancla + pd.to_timedelta(
            float(seg - seg_ancla),
            unit="s"
        )
        for seg in d["seg_video"]
    ]

    d["reloj_estimado"] = pd.to_datetime(
        estimados,
        errors="coerce"
    )

    # Las lecturas OCR válidas reemplazan a la interpolacion.
    d.loc[validos, "reloj_estimado"] = d.loc[validos, "reloj_ocr"]

    return d


def hora_solar(fecha_real):
    tz = ZoneInfo(ZONA_HORARIA)
    observador = Observer(
        latitude=LATIDUDE if False else LATITUD,
        longitude=LONGITUD
    )

    return {
        "Inicio crepusculo civil": dawn(
            observador,
            date=fecha_real,
            tzinfo=tz
        ),
        "Amanecer": sunrise(
            observador,
            date=fecha_real,
            tzinfo=tz
        ),
        "Atardecer": sunset(
            observador,
            date=fecha_real,
            tzinfo=tz
        ),
        "Fin crepusculo civil": dusk(
            observador,
            date=fecha_real,
            tzinfo=tz
        ),
    }


def procesar_video(ruta):
    cap = cv2.VideoCapture(str(ruta))

    if not cap.isOpened():
        raise RuntimeError(f"No se pudo abrir: {ruta}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)

    duracion = (
        total_frames / fps
        if fps and fps > 0
        else 0
    )

    salto_frames = max(
        1,
        int(round((fps or 1) * INTERVALO_SEGUNDOS))
    )

    filas = []
    frame_num = 0
    siguiente = 0

    while True:
        ok, frame = cap.read()

        if not ok:
            break

        if frame_num >= siguiente:
            seg = (
                frame_num / fps
                if fps and fps > 0
                else float(frame_num)
            )

            reloj = leer_reloj(frame)
            lum = medir_luminosidad(frame)

            filas.append({
                "archivo": ruta.name,
                "seg_video": seg,
                "reloj_ocr": reloj,
                "luminosidad": lum,
            })

            siguiente += salto_frames

        frame_num += 1

    cap.release()

    df = pd.DataFrame(filas)

    if df.empty:
        raise RuntimeError(
            f"No se pudieron extraer muestras de {ruta.name}"
        )

    df = interpolar_relojes(df)

    df["fecha_real_estimada"] = (
        df["reloj_estimado"].dt.date
        + pd.to_timedelta(DESFASE_FECHA_DIAS, unit="D")
    )

    df["hora_corregida_solo_fecha"] = (
        df["reloj_estimado"]
        + pd.to_timedelta(DESFASE_FECHA_DIAS, unit="D")
    )

    dawn_sec, dusk_sec, nota = detectar_transiciones(df)

    resumen = {
        "archivo": ruta.name,
        "duracion_min": round(duracion / 60, 2),
        "muestras": len(df),
        "lecturas_OCR": int(df["reloj_ocr"].notna().sum()),
        "porcentaje_OCR": round(
            100 * df["reloj_ocr"].notna().mean(),
            1
        ),
        "fecha_reloj_primera": str(
            df["reloj_estimado"].iloc[0]
        ),
        "fecha_real_primera_estimada": str(
            df["reloj_estimado"].iloc[0]
            + timedelta(days=DESFASE_FECHA_DIAS)
        ),
        "transicion_claridad_seg_video": dawn_sec,
        "transicion_oscuridad_seg_video": dusk_sec,
        "nota_luminosidad": nota,
    }

    for nombre, seg in [
        ("Transicion claridad", dawn_sec),
        ("Transicion oscuridad", dusk_sec),
    ]:
        if seg is None:
            resumen[nombre + " reloj camara"] = None
            resumen[nombre + " fecha/hora corregida"] = None
            continue

        idx = (df["seg_video"] - seg).abs().idxmin()
        reloj = df.loc[idx, "reloj_estimado"]

        corregido_fecha = (
            reloj
            + timedelta(days=DESFASE_FECHA_DIAS)
        )

        resumen[nombre + " reloj camara"] = str(reloj)
        resumen[
            nombre + " fecha/hora con fecha ajustada"
        ] = str(corregido_fecha)

        try:
            fecha_real = corregido_fecha.date()
            eventos = hora_solar(fecha_real)

            evento_ref = (
                "Inicio crepusculo civil"
                if nombre == "Transicion claridad"
                else "Fin crepusculo civil"
            )

            esperado = eventos[evento_ref].replace(tzinfo=None)
            delta = esperado - corregido_fecha

            resumen[nombre + " referencia solar"] = evento_ref
            resumen[nombre + " hora solar esperada"] = str(esperado)
            resumen[
                nombre + " desfase provisional horas"
            ] = round(
                delta.total_seconds() / 3600,
                3
            )

        except Exception as e:
            resumen[
                nombre + " desfase provisional horas"
            ] = None
            resumen[
                nombre + " error comparacion solar"
            ] = str(e)

    # Horarios solares por cada fecha real detectada.
    fechas = sorted(set(
        x for x in df["fecha_real_estimada"].dropna()
    ))

    solares = []

    for f in fechas:
        try:
            for evento, dt in hora_solar(f).items():
                solares.append({
                    "archivo": ruta.name,
                    "fecha_real": f,
                    "evento_solar": evento,
                    "hora_solar_local": dt.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                })

        except Exception as e:
            solares.append({
                "archivo": ruta.name,
                "fecha_real": f,
                "evento_solar": "ERROR",
                "hora_solar_local": str(e),
            })

    return df, resumen, pd.DataFrame(solares)


def main():
    configurar_tesseract()

    root = tk.Tk()
    root.withdraw()

    carpeta = filedialog.askdirectory(
        title="Selecciona la carpeta con videos MP4"
    )

    if not carpeta:
        return

    carpeta = Path(carpeta)

    videos = sorted(carpeta.rglob("*.mp4"))

    if not videos:
        messagebox.showerror(
            "Sin videos",
            "No se encontraron archivos MP4."
        )
        return

    todas_muestras = []
    todos_resumenes = []
    todas_solares = []

    for i, video in enumerate(videos, 1):
        print(
            f"[{i}/{len(videos)}] "
            f"Procesando: {video.name}"
        )

        try:
            muestras, resumen, solares = procesar_video(video)

            todas_muestras.append(muestras)
            todos_resumenes.append(resumen)

            if not solares.empty:
                todas_solares.append(solares)

            print(
                f"  OCR: {resumen['porcentaje_OCR']}% | "
                f"muestras: {resumen['muestras']}"
            )

        except Exception as e:
            todos_resumenes.append({
                "archivo": video.name,
                "error": str(e),
            })

            print(f"  ERROR: {e}")

    salida = (
        carpeta
        / "analisis_desfase_horario.xlsx"
    )

    with pd.ExcelWriter(
        salida,
        engine="openpyxl"
    ) as writer:

        if todos_resumenes:
            pd.DataFrame(
                todos_resumenes
            ).to_excel(
                writer,
                sheet_name="Resumen",
                index=False
            )

        if todas_muestras:
            muestras_excel = pd.concat(
                todas_muestras,
                ignore_index=True
            )

            muestras_excel["reloj_ocr"] = (
                muestras_excel["reloj_ocr"].astype("string")
            )

            muestras_excel["reloj_estimado"] = (
                muestras_excel["reloj_estimado"].astype("string")
            )

            if "fecha_real_estimada" in muestras_excel.columns:
                muestras_excel["fecha_real_estimada"] = (
                    muestras_excel[
                        "fecha_real_estimada"
                    ].astype("string")
                )

            if "hora_corregida_solo_fecha" in muestras_excel.columns:
                muestras_excel["hora_corregida_solo_fecha"] = (
                    muestras_excel[
                        "hora_corregida_solo_fecha"
                    ].astype("string")
                )

            muestras_excel.to_excel(
                writer,
                sheet_name="Muestras OCR y luz",
                index=False
            )

        if todas_solares:
            pd.concat(
                todas_solares,
                ignore_index=True
            ).to_excel(
                writer,
                sheet_name="Referencias solares",
                index=False
            )

    messagebox.showinfo(
        "Proceso terminado",
        "Analisis terminado.\n"
        f"Archivo generado:\n{salida}\n\n"
        "Revisa las transiciones de luminosidad "
        "antes de aplicar correcciones."
    )

    print(f"\nExcel generado: {salida}")


if __name__ == "__main__":
    main()