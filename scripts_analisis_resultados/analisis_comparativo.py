import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

directorio_absoluto = Path(__file__).parent.absolute()

# CUARTA FIGURA - Cambio neto entre stroop inicial y stroop de semana 1
def generar_cambio_neto_stroop(df1,df2):
    cambio_neto = [t2 - t1 for t1, t2 in zip(df1['Puntuación T de Interferencia'], df2['Puntuación T de Interferencia'])]
    fig, ax = plt.subplots(figsize=(12, 6))
    x_pos = np.arange(len(df1['ID']))
    ancho = 0.35

    barras1 = ax.bar(x_pos - ancho/2, df1['Puntuación T de Interferencia'], ancho, 
                    label='Puntuación T Inicial', alpha=0.7, color='skyblue')
    barras2 = ax.bar(x_pos + ancho/2, df2['Puntuación T de Interferencia'], ancho, 
                    label='Puntuación T Semana 1', alpha=0.7, color='lightcoral')

    ax.plot(x_pos, cambio_neto, 'o-', color='green', linewidth=2, markersize=8, 
            label='Cambio Neto (Test inicial - Test Semana 1)', markerfacecolor='white', markeredgewidth=2)

    ax.set_xlabel('Identificador', fontsize=12, fontweight='bold')
    ax.set_ylabel('Puntuación T', fontsize=12, fontweight='bold')
    ax.set_xticks(x_pos)
    ax.set_xticklabels(df1['ID'])
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3, axis='y')

    def añadir_etiquetas(barras):
        for barra in barras:
            height = barra.get_height()
            ax.annotate(f'{height:.0f}',
                    xy=(barra.get_x() + barra.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=9)

    añadir_etiquetas(barras1)
    añadir_etiquetas(barras2)

    for i, cambio in enumerate(cambio_neto):
        ax.annotate(f'Δ={cambio:+.1f}', 
                xy=(i, cambio),
                xytext=(0, 10 if cambio >= 0 else -15),
                textcoords="offset points",
                ha='center', va='bottom' if cambio >= 0 else 'top',
                fontsize=9, fontweight='bold', color='green')

    plt.tight_layout()
    plt.show()

def generar_cambio_neto_d2(df1,df2):
    cambio_neto = [t2 - t1 for t1, t2 in zip(df1['Percentil'], df2['Percentil'])]
    fig, ax = plt.subplots(figsize=(12, 6))
    x_pos = np.arange(len(df1['Identificador']))
    ancho = 0.35

    barras1 = ax.bar(x_pos - ancho/2, df1['Percentil'], ancho, 
                    label='Percentil Inicial', alpha=0.7, color='skyblue')
    barras2 = ax.bar(x_pos + ancho/2, df2['Percentil'], ancho, 
                    label='Percentil Semana 1', alpha=0.7, color='lightcoral')

    ax.plot(x_pos, cambio_neto, 'o-', color='green', linewidth=2, markersize=8, 
            label='Cambio Neto (Test inicial - Test Semana 1)', markerfacecolor='white', markeredgewidth=2)

    ax.set_xlabel('Identificador', fontsize=12, fontweight='bold')
    ax.set_ylabel('Percentil de atención sostenida y selectiva', fontsize=12, fontweight='bold')
    ax.set_xticks(x_pos)
    ax.set_xticklabels(df1['Identificador'])
    ax.legend(loc='upper left')
    ax.grid(True, alpha=0.3, axis='y')

    def añadir_etiquetas(barras):
        for barra in barras:
            height = barra.get_height()
            ax.annotate(f'{height:.0f}',
                    xy=(barra.get_x() + barra.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=9)

    añadir_etiquetas(barras1)
    añadir_etiquetas(barras2)

    for i, cambio in enumerate(cambio_neto):
        ax.annotate(f'Δ={cambio:+.1f}', 
                xy=(i, cambio),
                xytext=(0, 10 if cambio >= 0 else -15),
                textcoords="offset points",
                ha='center', va='bottom' if cambio >= 0 else 'top',
                fontsize=9, fontweight='bold', color='green')
    plt.show()

def generar_cambio_neto_wiscr(df1,df2):
    cambio_neto = [t2 - t1 for t1, t2 in zip(df1['Longitud maxima de serie memorizada'], df2['Longitud maxima de serie memorizada'])]
    fig, ax = plt.subplots(figsize=(12, 6))
    x_pos = np.arange(len(df1['Identificador']))
    ancho = 0.35

    barras1 = ax.bar(x_pos - ancho/2, df1['Longitud maxima de serie memorizada'], ancho, 
                    label='Longitud máxima Inicial', alpha=0.7, color='skyblue')
    barras2 = ax.bar(x_pos + ancho/2, df2['Longitud maxima de serie memorizada'], ancho, 
                    label='Longitud máxima Semana 1', alpha=0.7, color='lightcoral')

    ax.plot(x_pos, cambio_neto, 'o-', color='green', linewidth=2, markersize=8, 
            label='Cambio Neto (Test inicial - Test Semana 1)', markerfacecolor='white', markeredgewidth=2)

    ax.set_xlabel('Identificador', fontsize=12, fontweight='bold')
    ax.set_ylabel('Longitud maxima de serie memorizada', fontsize=12, fontweight='bold')
    ax.set_xticks(x_pos)
    ax.set_xticklabels(df1['Identificador'])
    ax.legend(loc='upper left')
    ax.grid(True, alpha=0.3, axis='y')

    def añadir_etiquetas(barras):
        for barra in barras:
            height = barra.get_height()
            ax.annotate(f'{height:.0f}',
                    xy=(barra.get_x() + barra.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=9)

    añadir_etiquetas(barras1)
    añadir_etiquetas(barras2)

    for i, cambio in enumerate(cambio_neto):
        ax.annotate(f'Δ={cambio:+.1f}', 
                xy=(i, cambio),
                xytext=(0, 10 if cambio >= 0 else -15),
                textcoords="offset points",
                ha='center', va='bottom' if cambio >= 0 else 'top',
                fontsize=9, fontweight='bold', color='green')
    plt.show()

# Rutas de los archivos semanales
ruta_d2_inicio = directorio_absoluto / "resultados_d2" / "Inicio" / "resultados_iniciales.xlsx"
ruta_stroop_inicio = directorio_absoluto / "resultados_stroop" / "Inicio" / "resultados_iniciales.xlsx"
ruta_wisc_inicio = directorio_absoluto / "resultados_wiscrmiller" / "Inicio" / "resultados_iniciales.xlsx"

ruta_d2_semana1 = directorio_absoluto / "resultados_d2" / "Semana 1" / "resultados_semana1.xlsx"
ruta_stroop_semana1 = directorio_absoluto / "resultados_stroop" / "Semana 1" / "resultados_semana1.xlsx"
ruta_wisc_semana1 = directorio_absoluto / "resultados_wiscrmiller" / "Semana 1" / "resultados_semana1.xlsx"

ruta_d2_semana2 = directorio_absoluto / "resultados_d2" / "Semana 2" / "resultados_semana2.xlsx"
ruta_stroop_semana2 = directorio_absoluto / "resultados_stroop" / "Semana 2" / "resultados_semana2.xlsx"
ruta_wisc_semana2 = directorio_absoluto / "resultados_wiscrmiller" / "Semana 2" / "resultados_semana2.xlsx"

ruta_d2_semana3 = directorio_absoluto / "resultados_d2" / "Semana 3" / "resultados_semana3.xlsx"
ruta_stroop_semana3 = directorio_absoluto / "resultados_stroop" / "Semana 3" / "resultados_semana3.xlsx"
ruta_wisc_semana3 = directorio_absoluto / "resultados_wiscrmiller" / "Semana 3" / "resultados_semana3.xlsx"


# Definición de los dataframes
df_d2 = pd.read_excel(ruta_d2_inicio, engine="openpyxl")
df_stroop = pd.read_excel(ruta_stroop_inicio,engine="openpyxl")
df_wiscr = pd.read_excel(ruta_wisc_inicio,engine="openpyxl")

df_d2_1 = pd.read_excel(ruta_d2_semana1, engine="openpyxl")
df_stroop1 = pd.read_excel(ruta_stroop_semana1,engine="openpyxl")
df_wiscr1 = pd.read_excel(ruta_wisc_semana1,engine="openpyxl")

df_d2_2 = pd.read_excel(ruta_d2_semana2, engine="openpyxl")
df_stroop2 = pd.read_excel(ruta_stroop_semana2,engine="openpyxl")
df_wiscr2 = pd.read_excel(ruta_wisc_semana2,engine="openpyxl")

df_d2_3 = pd.read_excel(ruta_d2_semana3, engine="openpyxl")
df_stroop3 = pd.read_excel(ruta_stroop_semana3,engine="openpyxl")
df_wiscr3 = pd.read_excel(ruta_wisc_semana3,engine="openpyxl")

# Generación de gráficos a través de las funciones
generar_cambio_neto_stroop(df_stroop2,df_stroop3)
#generar_cambio_neto_d2(df_d2_2,df_d2_3)
#generar_cambio_neto_wiscr(df_wiscr2,df_wiscr3)