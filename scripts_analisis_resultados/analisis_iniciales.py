import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

directorio_absoluto = Path(__file__).parent.absolute()

#Definición de rutas de cada archivo
ruta_d2_inicio = directorio_absoluto / "resultados_d2" / "Inicio" / "resultados_iniciales.xlsx"

ruta_stroop_inicio = directorio_absoluto / "resultados_stroop" / "Inicio" / "resultados_iniciales.xlsx"

ruta_wisc_inicio = directorio_absoluto / "resultados_wiscrmiller" / "Inicio" / "resultados_iniciales.xlsx"


#Carga de dataframes
df_d2 = pd.read_excel(ruta_d2_inicio, engine="openpyxl")
df_stroop = pd.read_excel(ruta_stroop_inicio,engine="openpyxl")
df_wiscr = pd.read_excel(ruta_wisc_inicio,engine="openpyxl")


# -------------------------------------------------- GENERACIÓN DE GRÁFICOS PARA ANÁLISIS -----------------------------------------
# PRIMERA FIGURA - Test d2 Inicial
fig1 = plt.figure(1, figsize=(10, 6))
barras1 = plt.bar(df_d2['Identificador'], df_d2['Percentil'], 
                 color='skyblue', edgecolor='navy', alpha=0.7)

plt.title('Test d2 - Comparación de Percentiles', fontsize=14, fontweight='bold')
plt.xlabel('Identificador', fontsize=12)
plt.ylabel('Percentil', fontsize=12)
plt.ylim(0, 100)

for barra in barras1:
    height = barra.get_height()
    plt.text(barra.get_x() + barra.get_width()/2., height + 1,
             f'{int(height)}', ha='center', va='bottom', fontweight='bold')

plt.axhline(y=50, color='red', linestyle='--', alpha=0.7, label='Percentil 50')
plt.grid(axis='y', alpha=0.3)
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()

# SEGUNDA FIGURA - Test Stroop Inicial
fig2 = plt.figure(2, figsize=(10, 6))
barras2 = plt.bar(df_stroop['ID'], df_stroop['Puntuación T de Interferencia'], 
                 color='skyblue', edgecolor='navy', alpha=0.7)

plt.title('Test de stroop - Comparación de puntuaciones T', fontsize=14, fontweight='bold')
plt.xlabel('Identificador', fontsize=12)
plt.ylabel('Puntuación T', fontsize=12)
plt.ylim(0, 100)

for barra in barras2:
    height = barra.get_height()
    plt.text(barra.get_x() + barra.get_width()/2., height + 1,
             f'{int(height)}', ha='center', va='bottom', fontweight='bold')

plt.axhline(y=50, color='red', linestyle='--', alpha=0.7, label='Percentil 50')
plt.grid(axis='y', alpha=0.3)
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()

# TERCERA FIGURA - Test de WISCR Inicial
fig3 = plt.figure(3,figsize=(10,6))
barras3 = plt.bar(df_wiscr['Identificador'],df_wiscr['Longitud maxima de serie memorizada'],
                 color='skyblue',edgecolor='navy',alpha=0.7)

plt.xlabel('Identificador', fontsize=12)
plt.ylabel('Longitud de la serie', fontsize=12)
plt.ylim(0, 10)

for barra in barras3:
    height = barra.get_height()
    plt.text(barra.get_x() + barra.get_width()/2., height + 1,
             f'{int(height)}', ha='center', va='bottom', fontweight='bold')

plt.axhspan(5, 9, color='green', alpha=0.2, label='Rango de memorización promedio (5-9)')
plt.grid(axis='y', alpha=0.3)
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()

plt.show()