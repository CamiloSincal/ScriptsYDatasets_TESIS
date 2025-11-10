import requests
import json
from datetime import datetime
import time
import os

class SemanticScholarDataCollector:
    def __init__(self):
        self.base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
        
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..','datasets')
        base_dir = os.path.normpath(base_dir)
        
        self.data_dir = os.path.join(base_dir, 'data_modular', 'semanticscholar')
        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        if not os.path.exists(self.consolidados_dir):
            os.makedirs(self.consolidados_dir)
    
    def obtener_todos_papers(self, termino_busqueda, max_resultados=50):
        
        print(f"Buscando en Semantic Scholar: '{termino_busqueda}'")
        
        todos_papers = []
        offset = 0
        limit = min(100, max_resultados)
        
        while offset < max_resultados:
            try:
                params = {
                    'query': termino_busqueda,
                    'offset': offset,
                    'limit': limit,
                    'fields': 'title,abstract,authors,url,citationCount,publicationDate,venue,referenceCount,openAccessPdf,externalIds,fieldsOfStudy,journal'
                }
                
                response = requests.get(self.base_url, params=params)
                
                if response.status_code == 429:
                    print(f"Rate limit alcanzado. Esperando...")
                    wait_time = 60
                    print(f"Esperando {wait_time} segundos antes de reintentar...")
                    time.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                data = response.json()
                
                papers = data.get('data', [])
                
                if not papers:
                    print(f"No más resultados después de {offset} papers")
                    break
                
                print(f"Offset {offset}: {len(papers)} papers")
                todos_papers.extend(papers)
                
                offset += len(papers)
                
                if len(papers) < limit:
                    break
                
                time.sleep(1)
                
            except requests.exceptions.HTTPError as e:
                if response.status_code == 429:
                    print(f"Rate limit detectado en HTTPError")
                    wait_time = 60
                    print(f"Esperando {wait_time} segundos antes de continuar...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"Error HTTP en Semantic Scholar: {e}")
                    break
            except requests.exceptions.RequestException as e:
                print(f"Error de conexión con Semantic Scholar: {e}")
                time.sleep(10)
                continue
            except KeyError as e:
                print(f"Error en estructura de datos: {e}")
                break
            except Exception as e:
                print(f"Error inesperado: {e}")
                break
        
        print(f"Total obtenido: {len(todos_papers)} papers")
        return todos_papers[:max_resultados]
    
    def asegurar_cadena(self, valor):
        
        if valor is None:
            return ""
        return str(valor)
    
    def obtener_contenido_textual(self, paper):
        
        contenido = ""
        
        # Usar abstract si está disponible y no es None
        abstract = paper.get('abstract')
        if abstract is not None and abstract != "":
            contenido = self.asegurar_cadena(abstract)
        else:
            # Usar título como fallback
            titulo = paper.get('title')
            if titulo is not None and titulo != "":
                contenido = self.asegurar_cadena(titulo)
                print(f"  - Usando título como contenido para paper")
        
        return contenido
    
    def procesar_paper(self, paper):
        
        try:
            # Obtener el mejor contenido textual disponible
            contenido_texto = self.obtener_contenido_textual(paper)
            
            # Procesar autores - asegurar que sea lista
            autores = []
            if 'authors' in paper and paper['authors'] is not None:
                autores = [self.asegurar_cadena(autor.get('name', '')) for autor in paper['authors']]
            
            # Procesar campos de estudio - asegurar que sea lista
            campos_estudio = paper.get('fieldsOfStudy', [])
            if campos_estudio is None:
                campos_estudio = []
            elif isinstance(campos_estudio, list):
                campos_estudio = [self.asegurar_cadena(campo) for campo in campos_estudio if campo is not None]
            else:
                campos_estudio = [self.asegurar_cadena(campos_estudio)]
            
            # Extraer información del paper con valores por defecto seguros
            paper_procesado = {
                "id": self.asegurar_cadena(paper.get('paperId', '')),
                "titulo": self.asegurar_cadena(paper.get('title', '')),
                "fecha_publicacion": self.asegurar_cadena(paper.get('publicationDate', '')),
                "url": self.asegurar_cadena(paper.get('url', '')),
                "contenido_texto": contenido_texto,
                "resumen": self.asegurar_cadena(paper.get('abstract', '')),
                "autores": autores,
                "temas": campos_estudio,
                "fuente": "Semantic Scholar",
                "numero_citas": paper.get('citationCount', 0) or 0,
                "numero_referencias": paper.get('referenceCount', 0) or 0,
                "venue": self.asegurar_cadena(paper.get('venue', '')),
                "journal": self.asegurar_cadena(paper.get('journal', {}).get('name', '')) if isinstance(paper.get('journal'), dict) else self.asegurar_cadena(paper.get('journal', '')),
                "doi": self.asegurar_cadena(paper.get('externalIds', {}).get('DOI', '')),
                "pdf_url": self.asegurar_cadena(paper.get('openAccessPdf', {}).get('url', '')) if isinstance(paper.get('openAccessPdf'), dict) else '',
                "fuente_contenido": self.identificar_fuente_contenido(paper)
            }
            
            # Calcular longitud del contenido - asegurando que todos sean strings
            longitud_total = (
                len(contenido_texto) + 
                len(paper_procesado["resumen"]) +
                len(paper_procesado["titulo"])
            )
            paper_procesado["longitud_contenido"] = longitud_total
            
            return paper_procesado
            
        except Exception as e:
            print(f"Error procesando paper {paper.get('paperId', 'unknown')}: {e}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            return None
    
    def identificar_fuente_contenido(self, paper):
        
        abstract = paper.get('abstract')
        titulo = paper.get('title')
        
        if abstract is not None and abstract != "":
            return "abstract"
        elif titulo is not None and titulo != "":
            return "title"
        else:
            return "ninguna"
    
    def guardar_json(self, datos_papers, termino_busqueda):
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        
        nombre_seguro = termino_busqueda.replace(' ', '_').replace('/', '_')[:50]
        
        if termino_busqueda.startswith("CONSOLIDADO"):
            nombre_archivo = f"semantic_scholar_{nombre_seguro}_{timestamp}.json"
            ruta_completa = os.path.join(self.consolidados_dir, nombre_archivo)
        else:
            nombre_archivo = f"semantic_scholar_{nombre_seguro}_{timestamp}.json"
            ruta_completa = os.path.join(self.data_dir, nombre_archivo)
        
        try:
            with open(ruta_completa, 'w', encoding='utf-8') as f:
                json.dump(datos_papers, f, ensure_ascii=False, indent=2)
            
            print(f"Datos guardados en: {ruta_completa}")
            return ruta_completa
            
        except Exception as e:
            print(f"Error guardando archivo: {e}")
            return None
    
    def ejecutar_recopilacion_completa(self):
        
        
        terminos_busqueda = [
            # 📜 Estrategias regulatorias y políticas públicas
            "social media regulation children",
            "government policies to reduce social media addiction among youth",
            "legislative actions to limit smartphone use in teenagers",
            "digital wellbeing national programs adolescents",
            "regulations on screen time for minors",
            "age restriction laws for social media platforms",
            "public policy initiatives to improve attention span adolescents",
            "school or government programs to promote digital balance",
            "government campaigns on digital addiction prevention",
            "screen time management laws or guidelines youth",
            "education ministry initiatives attention improvement",

            # 🧠 Intervenciones basadas en evidencia científica o programas aplicados
            "evidence-based interventions to enhance attention in adolescents",
            "attention training programs school evaluation results",
            "scientific evaluation of Pomodoro method focus improvement",
            "cognitive behavioral interventions for digital overuse reduction",
            "mindfulness-based cognitive training attention adolescents",
            "executive function training programs for teenagers",
            "randomized controlled trials attention span interventions",
            "meta-analysis focus improvement techniques students",
            "school-based programs improving concentration outcomes",

            # 💻 Herramientas, tecnologías y métodos aplicados
            "digital wellbeing tools effectiveness adolescents",
            "attention management mobile apps effectiveness studies",
            "screen time monitoring app scientific evaluation",
            "attention tracking technologies in educational contexts",
            "digital detox programs outcome evaluation",
            "gamified attention improvement tools empirical validation",

            # 🏫 Programas educativos y comunitarios
            "media literacy curriculum and attention improvement",
            "digital citizenship programs evaluation results students",
            "mindfulness in education programs focus improvement",
            "nature-based attention restoration programs adolescents",
            "community-based interventions reducing smartphone dependence",
            "teacher-led digital mindfulness initiatives outcomes"
        ]

        
        resultados_totales = {
            "metadata": {
                "proyecto": "Análisis de Políticas de Redes Sociales - Tesis Ingeniería",
                "fecha_ejecucion": datetime.now().isoformat(),
                "fuente": "Semantic Scholar API",
                "total_terminos_busqueda": len(terminos_busqueda)
            },
            "estadisticas_por_termino": {},
            "estadisticas_fuentes_contenido": {},
            "papers_consolidados": []
        }
        
        papers_unicos = {}
        fuentes_contenido = {"abstract": 0, "title": 0, "ninguna": 0}
        
        for termino in terminos_busqueda:
            print(f"\n{'='*60}")
            print(f"PROCESANDO EN SEMANTIC SCHOLAR: {termino}")
            print(f"{'='*60}")
            
            papers_crudos = self.obtener_todos_papers(termino, max_resultados=50)
            
            papers_procesados = []
            for paper in papers_crudos:
                paper_procesado = self.procesar_paper(paper)
                if paper_procesado and paper_procesado["longitud_contenido"] > 0:
                    fuente = paper_procesado["fuente_contenido"]
                    fuentes_contenido[fuente] = fuentes_contenido.get(fuente, 0) + 1
                    
                    paper_id = paper_procesado["id"]
                    if paper_id not in papers_unicos:
                        papers_unicos[paper_id] = paper_procesado
                        papers_procesados.append(paper_procesado)
            
            resultados_totales["estadisticas_por_termino"][termino] = {
                "papers_crudos": len(papers_crudos),
                "papers_procesados": len(papers_procesados),
                "papers_unicos_agregados": len(papers_procesados)
            }
            
            if papers_procesados:
                datos_termino = {
                    "metadata": {
                        "termino_busqueda": termino,
                        "fecha_descarga": datetime.now().isoformat(),
                        "total_papers": len(papers_procesados)
                    },
                    "papers": papers_procesados
                }
                
                self.guardar_json(datos_termino, termino)
            
            time.sleep(5)
        
        resultados_totales["estadisticas_fuentes_contenido"] = fuentes_contenido
        resultados_totales["papers_consolidados"] = list(papers_unicos.values())
        resultados_totales["metadata"]["total_papers_unicos"] = len(papers_unicos)
        
        ruta_consolidada = self.guardar_json(resultados_totales, "CONSOLIDADO_FINAL")
        
        self.mostrar_resumen_final(resultados_totales)
        
        return ruta_consolidada
    
    def mostrar_resumen_final(self, resultados_totales):
        
        print(f"\n{'='*60}")
        print("RECOPILACION SEMANTIC SCHOLAR COMPLETADA - RESUMEN FINAL")
        print(f"{'='*60}")
        
        total_unicos = resultados_totales["metadata"]["total_papers_unicos"]
        total_terminos = resultados_totales["metadata"]["total_terminos_busqueda"]
        fuentes = resultados_totales["estadisticas_fuentes_contenido"]
        
        print(f"Papers únicos recopilados: {total_unicos}")
        print(f"Términos de búsqueda procesados: {total_terminos}")
        print(f"Fecha de ejecución: {resultados_totales['metadata']['fecha_ejecucion']}")
        
        print(f"\nFuentes de contenido utilizadas:")
        for fuente, cantidad in fuentes.items():
            print(f"   • {fuente}: {cantidad} papers")
        
        print(f"\nEstadísticas por término:")
        for termino, stats in resultados_totales["estadisticas_por_termino"].items():
            print(f"   • {termino[:40]}...: {stats['papers_unicos_agregados']} papers")
        
        print(f"\nDatos guardados en: {self.data_dir}/")
        print(f"Archivos individuales en: {self.consolidados_dir}/")
        print(f"Archivo consolidado: semantic_scholar_CONSOLIDADO_FINAL_*.json")

if __name__ == "__main__":
    colector = SemanticScholarDataCollector()
    colector.ejecutar_recopilacion_completa()