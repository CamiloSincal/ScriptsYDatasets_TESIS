import json
import os
import pandas as pd
from datetime import datetime
import glob
from collections import Counter

class ClasificadorTextos:
    def __init__(self, directorio_base):
        self.directorio_base = directorio_base
        self.directorio_limpios = os.path.join(directorio_base, 'datasets_limpios')
        self.directorio_resultados = os.path.join(directorio_base, 'resultados_clasificacion')
        
        os.makedirs(self.directorio_resultados, exist_ok=True)
        
    def cargar_dataset_limpio(self):
        patron = os.path.join(self.directorio_limpios, "dataset*.json")
        archivos = glob.glob(patron)
        
        if not archivos:
            raise FileNotFoundError(f"No se encontraron datasets limpios en {self.directorio_limpios}")
        
        archivo_mas_reciente = max(archivos, key=os.path.getctime)
        print(f"Cargando dataset limpio: {os.path.basename(archivo_mas_reciente)}")
        
        with open(archivo_mas_reciente, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def analizar_caracteristicas_texto(self, texto):
        if not texto or not isinstance(texto, str):
            return 0, 0, 0
        
        palabras = texto.split()
        oraciones = texto.split('.')
        
        longitud_texto = len(texto)
        numero_palabras = len(palabras)
        numero_oraciones = len([o for o in oraciones if o.strip()])
        
        return longitud_texto, numero_palabras, numero_oraciones
    
    def clasificar_articulo(self, articulo):
        texto_completo = f"{articulo.get('titulo_limpio', '')} {articulo.get('texto_limpio', '')} {articulo.get('resumen_limpio', '')}".lower()
        
        terminos_restrictivos = ['limit', 'restrict', 'control', 'time limit', 'usage limit', 'block', 'filter', 'regulation']
        terminos_prohibitivos = ['ban', 'prohibit', 'forbid', 'not allow', 'illegal', 'banned', 'prohibition', 'forbidden']
        terminos_educativos = ['educat', 'teach', 'train', 'awareness', 'literacy', 'program', 'course', 'workshop', 'learning']
        
        coincidencias_restrictivas = sum(1 for termino in terminos_restrictivos if termino in texto_completo)
        coincidencias_prohibitivas = sum(1 for termino in terminos_prohibitivos if termino in texto_completo)
        coincidencias_educativas = sum(1 for termino in terminos_educativos if termino in texto_completo)
        
        puntuaciones_categorias = {
            'restrictiva': coincidencias_restrictivas,
            'prohibitiva': coincidencias_prohibitivas,
            'educativa': coincidencias_educativas
        }
        
        categoria_principal = max(puntuaciones_categorias, key=puntuaciones_categorias.get)
        puntuacion_maxima = puntuaciones_categorias[categoria_principal]
        
        if puntuacion_maxima == 0:
            return 'sin_clasificar'
        
        return categoria_principal
    
    def crear_dataset_clasificado(self, articulos_limpios):
        datos_clasificados = []
        
        for i, articulo in enumerate(articulos_limpios):
            contenido_principal = articulo.get('texto_limpio', '') or articulo.get('contenido_texto', '')
            titulo_articulo = articulo.get('titulo_limpio', '') or articulo.get('titulo', '')
            
            if not contenido_principal or len(contenido_principal.strip()) < 50:
                continue
            
            categoria_asignada = self.clasificar_articulo(articulo)
            
            longitud, total_palabras, total_oraciones = self.analizar_caracteristicas_texto(contenido_principal)
            
            registro = {
                'id': articulo.get('id', f'articulo_{i}'),
                'titulo': titulo_articulo,
                'contenido': contenido_principal,
                'categoria': categoria_asignada,
                'longitud_texto': longitud,
                'total_palabras': total_palabras,
                'total_oraciones': total_oraciones,
                'fuente': articulo.get('fuente', 'desconocida'),
                'url': articulo.get('url', ''),
                'seccion': articulo.get('seccion', ''),
                'tipo_material': articulo.get('tipo_material', ''),
                'fecha_publicacion': articulo.get('fecha_publicacion', '')
            }
            
            datos_clasificados.append(registro)
        
        return pd.DataFrame(datos_clasificados)
    
    def mantener_categoria_prohibitiva(self, dataframe):
        conteo_categorias = Counter(dataframe['categoria'])
        
        categorias_finales = []
        for categoria, cantidad in conteo_categorias.items():
            if categoria == 'prohibitiva':
                categorias_finales.append(categoria)
                print(f"Categoría 'prohibitiva' conservada ({cantidad} elementos)")
            elif cantidad >= 2 and categoria != 'sin_clasificar':
                categorias_finales.append(categoria)
        
        print(f"Distribución inicial: {dict(conteo_categorias)}")
        print(f"Categorías finales: {categorias_finales}")
        
        dataframe_filtrado = dataframe[dataframe['categoria'].isin(categorias_finales)]
        return dataframe_filtrado
    
    def generar_estadisticas_clasificacion(self, dataframe):
        estadisticas = {
            'total_articulos': len(dataframe),
            'articulos_clasificados': len(dataframe[dataframe['categoria'] != 'sin_clasificar']),
            'distribucion_categorias': dataframe['categoria'].value_counts().to_dict(),
            'longitud_promedio': dataframe['longitud_texto'].mean(),
            'palabras_promedio': dataframe['total_palabras'].mean()
        }
        
        return estadisticas
    
    def crear_archivo_validacion(self, dataframe):
        marca_tiempo = datetime.now().strftime('%Y%m%d_%H%M')
        
        archivo_validacion = os.path.join(self.directorio_resultados, f"validacion_clasificacion_{marca_tiempo}.csv")
        
        columnas_exportar = ['id', 'titulo', 'url', 'categoria', 'contenido']
        dataframe[columnas_exportar].to_csv(archivo_validacion, index=False, encoding='utf-8')
        
        print(f"Archivo de validación creado: {archivo_validacion}")
        print(f"Total de artículos para validación: {len(dataframe)}")
        print(f"Distribución: {dataframe['categoria'].value_counts().to_dict()}")
        
        return archivo_validacion
    
    def guardar_resultados_clasificacion(self, dataframe, estadisticas):
        marca_tiempo = datetime.now().strftime('%Y%m%d_%H%M')
        
        resultados_completos = {
            "informacion_metadata": {
                "proyecto": "Clasificación de Políticas por Análisis de Texto",
                "fecha_clasificacion": datetime.now().isoformat(),
                "estadisticas": estadisticas,
                "metodo_clasificacion": "Sistema basado en reglas léxicas",
                "nota_importante": "Categoría 'prohibitiva' siempre incluida para análisis"
            },
            "articulos_clasificados": dataframe.to_dict('records')
        }
        
        archivo_json = os.path.join(self.directorio_resultados, f"resultados_clasificacion_{marca_tiempo}.json")
        with open(archivo_json, 'w', encoding='utf-8') as f:
            json.dump(resultados_completos, f, ensure_ascii=False, indent=2)
        
        archivo_csv = os.path.join(self.directorio_resultados, f"dataset_clasificado_{marca_tiempo}.csv")
        dataframe.to_csv(archivo_csv, index=False, encoding='utf-8')
        
        return archivo_json, archivo_csv
    
    def ejecutar_clasificacion_completa(self):
        print("Iniciando proceso de clasificación de textos...")
        
        dataset_limpio = self.cargar_dataset_limpio()
        articulos_procesados = dataset_limpio['articulos_limpios']
        
        print(f"Procesando {len(articulos_procesados)} artículos...")
        
        dataframe_clasificado = self.crear_dataset_clasificado(articulos_procesados)
        print(f"Dataset clasificado creado: {len(dataframe_clasificado)} artículos")
        
        dataframe_filtrado = self.mantener_categoria_prohibitiva(dataframe_clasificado)
        
        estadisticas = self.generar_estadisticas_clasificacion(dataframe_filtrado)
        
        archivo_validacion = self.crear_archivo_validacion(dataframe_filtrado)
        
        archivos_guardados = self.guardar_resultados_clasificacion(dataframe_filtrado, estadisticas)
        
        print(f"\nProceso de clasificación completado:")
        print(f"   - Artículos procesados: {estadisticas['total_articulos']}")
        print(f"   - Artículos clasificados: {estadisticas['articulos_clasificados']}")
        print(f"   - Distribución final: {estadisticas['distribucion_categorias']}")
        print(f"   - Archivo de validación: {archivo_validacion}")
        print(f"   - Resultados guardados en: {self.directorio_resultados}")
        
        return {
            'dataframe': dataframe_filtrado,
            'estadisticas': estadisticas,
            'archivos': archivos_guardados,
            'archivo_validacion': archivo_validacion
        }

if __name__ == "__main__":
    directorio_base = os.path.dirname(os.path.abspath(__file__))
    
    clasificador = ClasificadorTextos(directorio_base)
    resultados = clasificador.ejecutar_clasificacion_completa()
    
    print("\nMuestra del dataset clasificado:")
    muestra = resultados['dataframe'].head(3)[['titulo', 'categoria', 'url']]
    for _, fila in muestra.iterrows():
        print(f"   - {fila['titulo'][:50]}... → {fila['categoria']}")
        print(f"     URL: {fila['url'][:80]}...")