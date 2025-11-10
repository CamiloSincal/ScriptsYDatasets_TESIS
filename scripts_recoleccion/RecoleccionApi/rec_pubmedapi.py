import requests
import json
from datetime import datetime
import time
import os
import xml.etree.ElementTree as ET

class PubMedDataCollector:
    def __init__(self, email=None):
        self.base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
        self.email = email
        
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..', '..', 'datasets')
        base_dir = os.path.normpath(base_dir)
        
        self.data_dir = os.path.join(base_dir, 'data_modular', 'pubmed_data')
        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        
        # Crear directorios si no existen
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        if not os.path.exists(self.consolidados_dir):
            os.makedirs(self.consolidados_dir)

    def obtener_todos_articulos(self, termino_busqueda, max_resultados=100):
        print(f"Buscando en PubMed: '{termino_busqueda}'")
        try:
            search_params = {
                'db': 'pmc',
                'term': termino_busqueda,
                'retmax': max_resultados,
                'retmode': 'json',
                'sort': 'relevance'
            }
            if self.email:
                search_params['email'] = self.email

            search_response = requests.get(f"{self.base_url}/esearch.fcgi", params=search_params)
            if search_response.status_code == 429:
                print("Rate limit alcanzado en PubMed. Esperando 60 segundos...")
                time.sleep(60)
                return self.obtener_todos_articulos(termino_busqueda, max_resultados)

            search_response.raise_for_status()
            search_data = search_response.json()
            id_list = search_data.get('esearchresult', {}).get('idlist', [])
            total_articulos = int(search_data.get('esearchresult', {}).get('count', 0))

            print(f"  Encontrados {total_articulos} artículos, obteniendo {len(id_list)}")
            if not id_list:
                return []

            fetch_params = {
                'db': 'pmc',
                'id': ','.join(id_list),
                'retmode': 'xml',
                'rettype': 'abstract'
            }
            if self.email:
                fetch_params['email'] = self.email

            fetch_response = requests.get(f"{self.base_url}/efetch.fcgi", params=fetch_params)
            if fetch_response.status_code == 429:
                print("Rate limit en fetch. Esperando 60 segundos...")
                time.sleep(60)
                fetch_response = requests.get(f"{self.base_url}/efetch.fcgi", params=fetch_params)

            fetch_response.raise_for_status()
            articulos = self.parsear_xml_response(fetch_response.text, termino_busqueda)

            print(f"  Total procesados: {len(articulos)} artículos")
            time.sleep(3)
            return articulos

        except requests.exceptions.RequestException as e:
            print(f"Error en conexión PubMed: {e}")
            time.sleep(10)
            return []
        except Exception as e:
            print(f"Error inesperado en PubMed: {e}")
            return []

    def parsear_xml_response(self, xml_content, termino_busqueda):
        articulos = []
        try:
            root = ET.fromstring(xml_content)
            for article in root.findall('.//article'):
                try:
                    articulo_procesado = self.procesar_articulo_xml(article, termino_busqueda)
                    if articulo_procesado:
                        articulos.append(articulo_procesado)
                except Exception as e:
                    print(f"    Error procesando artículo XML: {e}")
        except ET.ParseError as e:
            print(f"Error parseando XML: {e}")
        return articulos

    def procesar_articulo_xml(self, article_element, termino_busqueda):
        try:
            articulo_id = self.extraer_texto(article_element, './/article-id[@pub-id-type="pmc"]')
            if not articulo_id:
                articulo_id = self.extraer_texto(article_element, './/article-id[@pub-id-type="pmid"]')

            titulo = self.extraer_texto(article_element, './/article-title')
            abstract = self.extraer_abstract(article_element)
            autores = self.extraer_autores(article_element)
            fecha_publicacion = self.extraer_fecha(article_element)
            keywords = self.extraer_keywords(article_element)

            return {
                "id": articulo_id or f"pubmed_{hash(str(article_element))}",
                "titulo": titulo or "Sin título",
                "fecha_publicacion": fecha_publicacion,
                "url": f"https://www.ncbi.nlm.nih.gov/pmc/articles/{articulo_id}/" if articulo_id else "",
                "contenido_texto": abstract,
                "resumen": abstract[:500] + "..." if len(abstract) > 500 else abstract,
                "autores": autores,
                "palabras_clave": keywords,
                "doi": self.extraer_texto(article_element, './/article-id[@pub-id-type="doi"]'),
                "fuente": "PubMed Central",
                "termino_busqueda": termino_busqueda,
                "tipo_publicacion": self.extraer_texto(article_element, './/article/@article-type'),
                "longitud_contenido": len(abstract)
            }
        except Exception as e:
            print(f"    Error procesando artículo: {e}")
            return None

    def extraer_texto(self, element, xpath):
        try:
            target = element.find(xpath)
            return target.text.strip() if target is not None and target.text else ""
        except:
            return ""

    def extraer_abstract(self, article_element):
        try:
            abstract_elements = article_element.findall('.//abstract//p')
            if abstract_elements:
                return " ".join([p.text.strip() for p in abstract_elements if p.text])
            abstract_elem = article_element.find('.//abstract')
            return abstract_elem.text.strip() if abstract_elem is not None and abstract_elem.text else ""
        except:
            return ""

    def extraer_autores(self, article_element):
        autores = []
        try:
            for author in article_element.findall('.//contrib[@contrib-type="author"]'):
                nombre = self.extraer_texto(author, './/name/given-names')
                apellido = self.extraer_texto(author, './/name/surname')
                if nombre or apellido:
                    autores.append(f"{nombre} {apellido}".strip())
        except:
            pass
        return autores

    def extraer_fecha(self, article_element):
        try:
            pub_date = article_element.find('.//pub-date[@pub-type="epub"]')
            if pub_date is None:
                pub_date = article_element.find('.//pub-date')
            if pub_date is not None:
                year = self.extraer_texto(pub_date, 'year')
                month = self.extraer_texto(pub_date, 'month')
                day = self.extraer_texto(pub_date, 'day')
                if year:
                    return f"{year}-{month.zfill(2) if month else '01'}-{day.zfill(2) if day else '01'}"
        except:
            pass
        return datetime.now().strftime('%Y-%m-%d')

    def extraer_keywords(self, article_element):
        keywords = []
        try:
            for kwd in article_element.findall('.//kwd'):
                if kwd.text:
                    keywords.append(kwd.text.strip())
        except:
            pass
        return keywords

    def guardar_json(self, datos_articulos, termino_busqueda):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        nombre_seguro = termino_busqueda.replace(' ', '_').replace('/', '_')[:50]
        if termino_busqueda.startswith("CONSOLIDADO"):
            ruta_completa = os.path.join(self.consolidados_dir, f"pubmed_{nombre_seguro}_{timestamp}.json")
        else:
            ruta_completa = os.path.join(self.data_dir, f"pubmed_{nombre_seguro}_{timestamp}.json")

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
            # 📜 Estrategias regulatorias y políticas públicas
            "social media regulation children",
            "government policies to reduce social media addiction among youth",
            "legislative actions to limit smartphone use in teenagers",
            "digital wellbeing national programs adolescents",
            "regulations on screen time for minors",
            "public policy initiatives to improve attention span adolescents",
            "school or government programs to promote digital balance",
            "government campaigns on digital addiction prevention",
            
            # 🧠 Intervenciones con respaldo empírico
            "evidence-based interventions to enhance attention in adolescents",
            "attention training programs school evaluation results",
            "mindfulness-based cognitive training attention adolescents",
            "executive function training programs teenagers",
            "randomized controlled trials attention span interventions",
            "meta-analysis focus improvement techniques students",
            
            # 💻 Tecnologías y herramientas aplicadas
            "digital wellbeing tools effectiveness adolescents",
            "attention management mobile apps effectiveness studies",
            "digital detox programs outcome evaluation",
            "attention tracking technologies in educational contexts",
            
            # 🏫 Programas educativos y comunitarios
            "media literacy curriculum and attention improvement",
            "digital citizenship programs evaluation results students",
            "mindfulness in education programs focus improvement",
            "community-based interventions reducing smartphone dependence"
        ]

        resultados_totales = {
            "metadata": {
                "proyecto": "Evaluación empírica de políticas y programas sobre bienestar digital y atención",
                "fecha_ejecucion": datetime.now().isoformat(),
                "fuente": "PubMed Central API",
                "total_terminos_busqueda": len(terminos_busqueda),
                "email_contacto": self.email
            },
            "estadisticas_por_termino": {},
            "articulos_consolidados": []
        }

        articulos_unicos = {}
        for i, termino in enumerate(terminos_busqueda):
            print(f"\n{'-'*60}")
            print(f"PROCESANDO ({i+1}/{len(terminos_busqueda)}): {termino}")
            print(f"{'-'*60}")

            articulos_crudos = self.obtener_todos_articulos(termino, max_resultados=50)
            articulos_procesados = []
            for articulo in articulos_crudos:
                if articulo and articulo.get("longitud_contenido", 0) > 50:
                    if articulo["id"] not in articulos_unicos:
                        articulos_unicos[articulo["id"]] = articulo
                        articulos_procesados.append(articulo)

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
                print("Pausa de 10 segundos antes de la siguiente búsqueda...")
                time.sleep(10)

        resultados_totales["articulos_consolidados"] = list(articulos_unicos.values())
        resultados_totales["metadata"]["total_articulos_unicos"] = len(articulos_unicos)

        ruta_consolidada = self.guardar_json(resultados_totales, "CONSOLIDADO_FINAL")
        self.mostrar_resumen_final(resultados_totales)
        return ruta_consolidada

    def mostrar_resumen_final(self, resultados_totales):
        print(f"\n{'='*60}")
        print("RECOPILACIÓN PubMed COMPLETADA - RESUMEN FINAL")
        print(f"{'='*60}")
        total_unicos = resultados_totales["metadata"]["total_articulos_unicos"]
        total_terminos = resultados_totales["metadata"]["total_terminos_busqueda"]
        print(f"Artículos únicos recopilados: {total_unicos}")
        print(f"Términos de búsqueda procesados: {total_terminos}")
        print(f"Fecha de ejecución: {resultados_totales['metadata']['fecha_ejecucion']}")
        print("\nEstadísticas por término:")
        for termino, stats in resultados_totales["estadisticas_por_termino"].items():
            print(f"   - {termino[:45]}...: {stats['articulos_unicos_agregados']} artículos")
        print(f"\nDatos individuales guardados en: {self.data_dir}/")
        print(f"Archivo consolidado en: {self.consolidados_dir}/")

if __name__ == "__main__":
    collector = PubMedDataCollector(email="sincalcamilo@gmail.com")
    collector.ejecutar_recopilacion_completa()
