import requests
import json
from datetime import datetime
import time
import os

class GuardianDataCollector:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://content.guardianapis.com/search"

        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..','datasets')
        base_dir = os.path.normpath(base_dir)
        
        self.data_dir = os.path.join(base_dir, 'data_modular', 'guardian_data')
        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        
        # Crear directorios si no existen
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        if not os.path.exists(self.consolidados_dir):
            os.makedirs(self.consolidados_dir)
    
    def obtener_todos_articulos(self, termino_busqueda, max_paginas=10):
        print(f"Buscando: '{termino_busqueda}'")
        
        todos_articulos = []
        pagina = 1
        
        while pagina <= max_paginas:
            try:
                params = {
                    'q': termino_busqueda,
                    'from-date': '2020-01-01',
                    'show-fields': 'body,publication,headline,byline,trailText',
                    'show-tags': 'keyword,series',
                    'page-size': 50,
                    'page': pagina,
                    'api-key': self.api_key
                }
                
                response = requests.get(self.base_url, params=params)
                
                # Detectar error 429 - Too Many Requests
                if response.status_code == 429:
                    print(f"Rate limit alcanzado en pagina {pagina}. Esperando...")
                    wait_time = 30 * (2 ** min(pagina, 3)) 
                    print(f"Esperando {wait_time} segundos antes de reintentar...")
                    time.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                data = response.json()
                
                resultados_pagina = data['response']['results']
                
                if not resultados_pagina:
                    print(f"  No mas resultados en pagina {pagina}")
                    break
                
                print(f"  Pagina {pagina}: {len(resultados_pagina)} articulos")
                todos_articulos.extend(resultados_pagina)
                
                pagina += 1
        
                time.sleep(2)
                
            except requests.exceptions.HTTPError as e:
                if response.status_code == 429:
                    print(f"Rate limit detectado en HTTPError para pagina {pagina}")
                    wait_time = 30 * (2 ** min(pagina, 3))
                    print(f"Esperando {wait_time} segundos antes de continuar...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"Error HTTP en pagina {pagina}: {e}")
                    break
            except requests.exceptions.RequestException as e:
                print(f"Error de conexion en pagina {pagina}: {e}")
                time.sleep(10)
                continue
            except KeyError as e:
                print(f"Error en estructura de datos pagina {pagina}: {e}")
                break
        
        print(f"  Total obtenido: {len(todos_articulos)} articulos")
        return todos_articulos
    
    def procesar_articulo(self, article):
        try:
            articulo_procesado = {
                "id": article.get('id', ''),
                "titulo": article.get('webTitle', ''),
                "fecha_publicacion": article.get('webPublicationDate', ''),
                "url": article.get('webUrl', ''),
                "seccion": article.get('sectionName', ''),
                "contenido_texto": article['fields'].get('body', '') if 'fields' in article else '',
                "resumen": article['fields'].get('trailText', '') if 'fields' in article else '',
                "autor": article['fields'].get('byline', '') if 'fields' in article else '',
                "publicacion": article['fields'].get('publication', '') if 'fields' in article else '',
                "etiquetas": [tag['webTitle'] for tag in article.get('tags', [])],
                "series": [series['webTitle'] for series in article.get('tags', []) if series.get('type') == 'series'],
                "fuente": "The Guardian"
            }
            articulo_procesado["longitud_contenido"] = len(articulo_procesado["contenido_texto"])
            
            return articulo_procesado
            
        except Exception as e:
            print(f"    Error procesando articulo {article.get('id', 'unknown')}: {e}")
            return None
    
    def guardar_json(self, datos_articulos, termino_busqueda):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        
        nombre_seguro = termino_busqueda.replace(' ', '_').replace('/', '_')[:50]
        
        # Determinar la ruta basado en el término de búsqueda
        if termino_busqueda.startswith("CONSOLIDADO"):
            nombre_archivo = f"guardian_{nombre_seguro}_{timestamp}.json"
            ruta_completa = os.path.join(self.consolidados_dir, nombre_archivo)
        else:
            nombre_archivo = f"guardian_{nombre_seguro}_{timestamp}.json"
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
            # Políticas y regulaciones gubernamentales
            "government policy digital wellbeing adolescents -theoretical -conceptual -psychological",
            "national initiatives improve youth attention span -theoretical -framework",
            "legislation screen time school regulation -theoretical -model",
            "government programs reducing teen social media use -theoretical -conceptual",
            "education ministry attention improvement policy -psychology -framework",
            "digital wellbeing legislation adolescents implementation -conceptual",
            "public health initiatives focus improvement youth -addiction theory",

            # Programas e intervenciones basadas en evidencia
            "evidence-based interventions attention improvement adolescents -theoretical",
            "Pomodoro technique effectiveness study students -conceptual",
            "focus training programs validated outcomes adolescents -theoretical",
            "school mindfulness program attention outcomes -conceptual framework",
            "cognitive behavioral therapy smartphone overuse implementation -theory",
            "attention enhancement classroom programs evaluation -psychological model",
            "digital detox programs evaluation focus improvement -theoretical",

            # Tecnologías y herramientas prácticas
            "evaluation of digital wellbeing apps results -conceptual -theoretical",
            "screen time tracking tool effectiveness study -framework",
            "attention monitoring technology implementation -psychological",
            "data-driven interventions improve attention span youth -theoretical",
            "parental control tools focus outcomes -psychology model",

            # Educación y comunidad
            "school curriculum digital literacy attention improvement -theoretical",
            "community programs improving youth attention span -conceptual",
            "teacher-led attention training program evaluation -theory",
            "mindfulness in schools evidence-based outcomes -psychological model",
            "attention restoration practices education policy -framework",

            # Iniciativas internacionales
            "OECD policy digital wellbeing education -theoretical",
            "UNESCO digital citizenship program evaluation -psychological",
            "WHO youth attention health initiative -conceptual framework"
        ]
        
        resultados_totales = {
            "metadata": {
                "proyecto": "Analisis de Estrategias para Mejorar la Atencion Adolescente - Tesis Ingenieria",
                "fecha_ejecucion": datetime.now().isoformat(),
                "fuente": "The Guardian Open Platform API",
                "total_terminos_busqueda": len(terminos_busqueda)
            },
            "estadisticas_por_termino": {},
            "articulos_consolidados": []
        }
        
        articulos_unicos = {}

        for i, termino in enumerate(terminos_busqueda):
            print(f"\n{'-'*60}")
            print(f"PROCESANDO ({i+1}/{len(terminos_busqueda)}): {termino}")
            print(f"{'-'*60}")
            
            # ⚙️ MODIFICACIÓN: reforzamos búsqueda práctica y aplicada
            # Añadimos boosters como “implementation”, “evaluation”, “program”, “policy”, “outcomes”
            termino_query = f"({termino}) AND (implementation OR evaluation OR program OR policy OR outcomes OR results)"
            
            articulos_crudos = self.obtener_todos_articulos(termino_query, max_paginas=8)
            
            articulos_procesados = []
            for articulo in articulos_crudos:
                articulo_procesado = self.procesar_articulo(articulo)
                if articulo_procesado and articulo_procesado["longitud_contenido"] > 500:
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
            
            if i < len(terminos_busqueda) - 1:
                delay_entre_busquedas = 15
                print(f"Pausa de {delay_entre_busquedas} segundos antes de la siguiente busqueda...")
                time.sleep(delay_entre_busquedas)
        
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
        
        print(f"Articulos unicos recopilados: {total_unicos}")
        print(f"Terminos de busqueda procesados: {total_terminos}")
        print(f"Fecha de ejecucion: {resultados_totales['metadata']['fecha_ejecucion']}")
        
        print(f"\nEstadisticas por termino:")
        for termino, stats in resultados_totales["estadisticas_por_termino"].items():
            print(f"   - {termino[:45]}...: {stats['articulos_unicos_agregados']} articulos")
        
        print(f"\nDatos individuales guardados en: {self.data_dir}/")
        print(f"Archivo consolidado en: {self.consolidados_dir}/")
        print(f"Archivo consolidado: guardian_CONSOLIDADO_FINAL_*.json")

if __name__ == "__main__":
    API_KEY = ""
    
    if API_KEY == "tu_api_key_guardian_aqui":
        print("ERROR: Debes configurar tu API key de The Guardian")
        print("Obten una en: https://open-platform.theguardian.com/access/")
    else:
        collector = GuardianDataCollector(API_KEY)
        collector.ejecutar_recopilacion_completa()