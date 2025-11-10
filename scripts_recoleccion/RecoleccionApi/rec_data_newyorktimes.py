import requests
import json
from datetime import datetime
import time
import os

class NYTDataCollector:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.nytimes.com/svc/search/v2/articlesearch.json"
        
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..', '..','datasets')
        base_dir = os.path.normpath(base_dir)
        
        self.data_dir = os.path.join(base_dir, 'data_modular', 'nyt_data')
        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        if not os.path.exists(self.consolidados_dir):
            os.makedirs(self.consolidados_dir)
    
    def obtener_todos_articulos(self, termino_busqueda, max_paginas=5):
        print(f"Buscando: '{termino_busqueda}'")
        
        todos_articulos = []
        pagina = 0
        
        while pagina < max_paginas:
            try:
                params = {
                    'q': termino_busqueda,
                    'begin_date': '20200101',
                    'api-key': self.api_key,
                    'sort': "newest",
                    'page': pagina
                }
                
                response = requests.get(self.base_url, params=params)
                
                # Detectar error 429 - Too Many Requests
                if response.status_code == 429:
                    print(f"Rate limit alcanzado en página {pagina}. Esperando...")
                    wait_time = 30 * (2 ** min(pagina, 3)) 
                    print(f"Esperando {wait_time} segundos antes de reintentar...")
                    time.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                data = response.json()
                
                documentos = data['response']['docs']
                
                if not documentos:
                    print(f"No más resultados en página {pagina}")
                    break
                
                print(f"Página {pagina}: {len(documentos)} artículos")
                todos_articulos.extend(documentos)
                
                pagina += 1
                
                # Delay normal entre páginas exitosas
                time.sleep(6)
                
            except requests.exceptions.HTTPError as e:
                if response.status_code == 429:
                    print(f"Rate limit detectado en HTTPError para página {pagina}")
                    wait_time = 30 * (2 ** min(pagina, 3))
                    print(f"Esperando {wait_time} segundos antes de continuar...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"Error HTTP en página {pagina}: {e}")
                    break
            except requests.exceptions.RequestException as e:
                print(f"Error de conexión en página {pagina}: {e}")
                time.sleep(10)
                continue
            except KeyError as e:
                print(f"Error en estructura de datos página {pagina}: {e}")
                break
        
        print(f"Total obtenido: {len(todos_articulos)} artículos")
        return todos_articulos
    
    def obtener_contenido_textual(self, articulo):
        # Jerarquía: lead_paragraph -> abstract -> snippet
        contenido = articulo.get('lead_paragraph', '')
        
        if not contenido:
            contenido = articulo.get('abstract', '')
            if contenido:
                print(f"  - Usando abstract para artículo {articulo.get('_id', '')[:10]}...")
        
        if not contenido:
            contenido = articulo.get('snippet', '')
            if contenido:
                print(f"  - Usando snippet para artículo {articulo.get('_id', '')[:10]}...")
        
        return contenido
    
    def procesar_articulo(self, articulo):
        try:
            # Obtener el mejor contenido textual disponible
            contenido_texto = self.obtener_contenido_textual(articulo)
            
            articulo_procesado = {
                "id": articulo.get('_id', ''),
                "titulo": articulo.get('headline', {}).get('main', ''),
                "fecha_publicacion": articulo.get('pub_date', ''),
                "url": articulo.get('web_url', ''),
                "contenido_texto": contenido_texto,
                "resumen": articulo.get('snippet', ''),
                "abstract": articulo.get('abstract', ''),
                "lead_paragraph": articulo.get('lead_paragraph', ''),
                "seccion": articulo.get('section_name', ''),
                "fuente": "New York Times",
                "tipo_material": articulo.get('type_of_material', ''),
                "palabras_clave": [kw['value'] for kw in articulo.get('keywords', [])],
                "por": articulo.get('byline', {}).get('original', ''),
                "fuente_contenido": self.identificar_fuente_contenido(articulo)
            }
            
            longitud_total = (
                len(contenido_texto) + 
                len(articulo_procesado["resumen"]) + 
                len(articulo_procesado["abstract"])
            )
            articulo_procesado["longitud_contenido"] = longitud_total
            
            return articulo_procesado
            
        except Exception as e:
            print(f"Error procesando artículo {articulo.get('_id', 'unknown')}: {e}")
            return None
    
    def identificar_fuente_contenido(self, articulo):
        if articulo.get('lead_paragraph'):
            return "lead_paragraph"
        elif articulo.get('abstract'):
            return "abstract"
        elif articulo.get('snippet'):
            return "snippet"
        else:
            return "ninguna"
    
    def guardar_json(self, datos_articulos, termino_busqueda):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        
        nombre_seguro = termino_busqueda.replace(' ', '_').replace('/', '_')[:50]
        
        # Determinar la ruta basado en el término de búsqueda
        if termino_busqueda.startswith("CONSOLIDADO"):
            nombre_archivo = f"nyt_{nombre_seguro}_{timestamp}.json"
            ruta_completa = os.path.join(self.consolidados_dir, nombre_archivo)
        else:
            nombre_archivo = f"nyt_{nombre_seguro}_{timestamp}.json"
            ruta_completa = os.path.join(self.data_dir, nombre_archivo)
        
        try:
            with open(ruta_completa, 'w', encoding='utf-8') as f:
                json.dump(datos_articulos, f, ensure_ascii=False, indent=2)
            
            print(f"Datos guardados en: {ruta_completa}")
            return ruta_completa
            
        except Exception as e:
            print(f"Error guardando archivo: {e}")
            return None
    
    def ejecutar_recopilacion_completa(self):
        
        terminos_busqueda = [
            # Políticas y regulaciones
            "social media regulation children",
            "government policy digital wellbeing adolescents -theoretical -conceptual -psychological",
            "legislation screen time regulation schools -framework -addiction theory",
            "national initiatives improve youth attention span -conceptual model",
            "public policy improve focus adolescents -psychological theory",
            "education ministry program digital balance -conceptual",
            "government programs reducing teen social media use -theoretical",
            "digital wellbeing laws implementation youth -theory",
            
            # Intervenciones basadas en evidencia
            "evidence-based interventions attention improvement adolescents -conceptual",
            "Pomodoro technique effectiveness study students -theoretical",
            "school-based mindfulness attention outcomes -framework",
            "validated cognitive training programs focus improvement -theory",
            "CBT smartphone overuse implementation adolescents -psychological",
            "focus training classroom evaluation -conceptual",
            "digital detox program results attention span -theory",

            # Herramientas tecnológicas
            "digital wellbeing apps evaluation results -theoretical",
            "screen time tracking tool study outcomes -conceptual",
            "attention monitoring technology real world implementation -theory",
            "parental control app focus improvement evaluation -psychological",
            "data-driven interventions improve attention span youth -theoretical",
            
            # Educación y comunidad
            "school curriculum attention improvement evaluation -theoretical",
            "community-based focus training program outcomes -conceptual",
            "mindfulness in schools evaluation focus improvement -theory",
            "attention restoration practices in education policy -psychological model",
            "digital citizenship education attention outcomes -conceptual framework",

            # Iniciativas internacionales
            "OECD policy digital wellbeing education -theoretical",
            "WHO youth attention health initiative -conceptual framework",
            "UNESCO digital citizenship evaluation -psychological model"
        ]
        
        resultados_totales = {
            "metadata": {
                "proyecto": "Analisis de Estrategias y Politicas para Mejorar la Atencion Adolescente - Tesis Ingenieria",
                "fecha_ejecucion": datetime.now().isoformat(),
                "fuente": "New York Times API",
                "total_terminos_busqueda": len(terminos_busqueda)
            },
            "estadisticas_por_termino": {},
            "estadisticas_fuentes_contenido": {},
            "articulos_consolidados": []
        }
        
        articulos_unicos = {}
        fuentes_contenido = {"lead_paragraph": 0, "abstract": 0, "snippet": 0, "ninguna": 0}
        
        for termino in terminos_busqueda:
            print(f"\n{'='*60}")
            print(f"PROCESANDO: {termino}")
            print(f"{'='*60}")
            
            termino_query = f"({termino}) AND (implementation OR evaluation OR program OR policy OR outcomes OR results)"
            
            articulos_crudos = self.obtener_todos_articulos(termino_query, max_paginas=5)
            
            articulos_procesados = []
            for articulo in articulos_crudos:
                articulo_procesado = self.procesar_articulo(articulo)
                if articulo_procesado and articulo_procesado["longitud_contenido"] > 0:
                    
                    fuente = articulo_procesado["fuente_contenido"]
                    fuentes_contenido[fuente] = fuentes_contenido.get(fuente, 0) + 1
                    
                    if articulo_procesado["id"] not in articulos_unicos:
                        articulos_unicos[articulo_procesado["id"]] = articulo_procesado
                        articulos_procesados.append(articulo_procesado)
            
            resultados_totales["estadisticas_por_termino"][termino] = {
                "articulos_crudos": len(articulos_crudos),
                "articulos_procesados": len(articulos_procesados),
                "articulos_unicos_agregados": len(articulos_procesados)
            }
            
            if articulos_procesados:
                datos_termino = {
                    "metadata": {
                        "termino_busqueda": termino,
                        "fecha_descarga": datetime.now().isoformat(),
                        "total_articulos": len(articulos_procesados)
                    },
                    "articulos": articulos_procesados
                }
                self.guardar_json(datos_termino, termino)
            
            # ⏱️ Mantiene el mismo retraso entre búsquedas
            time.sleep(15)
        
        resultados_totales["estadisticas_fuentes_contenido"] = fuentes_contenido
        resultados_totales["articulos_consolidados"] = list(articulos_unicos.values())
        resultados_totales["metadata"]["total_articulos_unicos"] = len(articulos_unicos)
        
        ruta_consolidada = self.guardar_json(resultados_totales, "CONSOLIDADO_FINAL")
        self.mostrar_resumen_final(resultados_totales)
        
        return ruta_consolidada

    
    def mostrar_resumen_final(self, resultados_totales):
        print(f"\n{'='*60}")
        print("RECOPILACION COMPLETADA - RESUMEN FINAL")
        print(f"{'='*60}")
        
        total_unicos = resultados_totales["metadata"]["total_articulos_unicos"]
        total_terminos = resultados_totales["metadata"]["total_terminos_busqueda"]
        fuentes = resultados_totales["estadisticas_fuentes_contenido"]
        
        print(f"Articulos unicos recopilados: {total_unicos}")
        print(f"Terminos de busqueda procesados: {total_terminos}")
        print(f"Fecha de ejecucion: {resultados_totales['metadata']['fecha_ejecucion']}")
        
        print(f"\nFuentes de contenido utilizadas:")
        for fuente, cantidad in fuentes.items():
            print(f"   • {fuente}: {cantidad} articulos")
        
        print(f"\nEstadisticas por termino:")
        for termino, stats in resultados_totales["estadisticas_por_termino"].items():
            print(f"   • {termino[:40]}...: {stats['articulos_unicos_agregados']} articulos")
        
        print(f"\nDatos guardados en: {self.data_dir}/")
        print(f"Archivos individuales en: {self.consolidados_dir}/")
        print(f"Archivo consolidado: nyt_CONSOLIDADO_FINAL_*.json")

if __name__ == "__main__":
    API_KEY = ""
    
    if not API_KEY or API_KEY == "tu_api_key_nyt_aqui":
        print("ERROR: Debes configurar tu API key del New York Times")
        print("Obten una en: https://developer.nytimes.com/")
    else:
        colector = NYTDataCollector(API_KEY)
        colector.ejecutar_recopilacion_completa()