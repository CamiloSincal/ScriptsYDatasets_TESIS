from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import requests
import json
from datetime import datetime
import os
import glob
import time
import random
import re

class UNESCODataCollectorFast:
    def __init__(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..','..','datasets')
        base_dir = os.path.normpath(base_dir)

        self.data_dir = os.path.join(base_dir, 'data_modular', 'unesco')
        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.consolidados_dir, exist_ok=True)

        self.articulos_unicos = self.cargar_articulos_existentes()

    def cargar_articulos_existentes(self):
        articulos_unicos = {}
        archivos = glob.glob(os.path.join(self.data_dir, "unesco_*.json"))
        for archivo in archivos:
            try:
                with open(archivo, 'r', encoding='utf-8') as f:
                    datos = json.load(f)
                for articulo in datos.get("articulos", []):
                    articulos_unicos[articulo["id"]] = articulo
            except Exception:
                continue
        return articulos_unicos

    def scrape_all_urls(self, urls):
        driver = webdriver.Chrome(options=self.get_options())
        wait = WebDriverWait(driver, 8)
        resultados_totales = {
            "metadata": {
                "proyecto": "Análisis de Políticas de Redes Sociales - Tesis Ingeniería",
                "fecha_ejecucion": datetime.now().isoformat(),
                "fuente": "UNESCO Selenium + Requests",
                "total_urls_procesadas": len(urls),
                "articulos_previamente_cargados": len(self.articulos_unicos)
            },
            "estadisticas_por_termino": {},
            "articulos_consolidados": []
        }

        try:
            for idx, url in enumerate(urls):
                termino_busqueda = self.extraer_termino_busqueda(url)
                if termino_busqueda in {a["termino_busqueda"] for a in self.articulos_unicos.values()}:
                    resultados_totales["estadisticas_por_termino"][termino_busqueda] = {"estado":"ya_procesado"}
                    continue

                # Obtener URLs con Selenium
                urls_articulos = self.recolectar_urls(driver, wait, url)
                urls_nuevas = [u for u in urls_articulos if u not in self.articulos_unicos]
                
                # Descargar contenido con Requests
                articulos_termino = self.procesar_articulos_requests(urls_nuevas, termino_busqueda)
                
                resultados_totales["estadisticas_por_termino"][termino_busqueda] = {
                    "urls_encontradas": len(urls_articulos),
                    "urls_nuevas": len(urls_nuevas),
                    "articulos_procesados": len(articulos_termino),
                    "estado": "completado"
                }

                if articulos_termino:
                    datos_termino = {
                        "metadata": {
                            "termino_busqueda": termino_busqueda,
                            "fecha_descarga": datetime.now().isoformat(),
                            "total_articulos": len(articulos_termino)
                        },
                        "articulos": articulos_termino
                    }
                    self.guardar_json(datos_termino, termino_busqueda)
                
                time.sleep(random.uniform(3, 6))  # Pausa entre URLs
        finally:
            driver.quit()

        resultados_totales["articulos_consolidados"] = list(self.articulos_unicos.values())
        resultados_totales["metadata"]["total_articulos_unicos"] = len(self.articulos_unicos)
        self.guardar_json(resultados_totales, "CONSOLIDADO_FINAL")

    def get_options(self):
        from selenium.webdriver.chrome.options import Options
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        return options

    def recolectar_urls(self, driver, wait, url):
        urls_articulos = []
        driver.get(url)
        time.sleep(random.uniform(1,3))
        for pagina in range(5):
            try:
                container = wait.until(EC.presence_of_element_located((By.CLASS_NAME, "search-result-items")))
                links = container.find_elements(By.TAG_NAME, "a")
                for a in links:
                    href = a.get_attribute("href")
                    if href and href.startswith("https://www.unesco.org") and href not in urls_articulos:
                        urls_articulos.append(href)
            except:
                break

            # Intentar ir a la siguiente página
            try:
                next_button = driver.find_element(By.CLASS_NAME, "pager__item--next")
                next_link = next_button.find_element(By.TAG_NAME, "a")
                if next_link.is_enabled():
                    next_link.click()
                    time.sleep(random.uniform(2,4))
                else:
                    break
            except:
                break
        return urls_articulos

    def procesar_articulos_requests(self, urls, termino_busqueda):
        articulos_procesados = []
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        for url in urls:
            try:
                r = requests.get(url, headers=headers, timeout=10)
                if r.status_code != 200:
                    continue
                soup = BeautifulSoup(r.text, "html.parser")

                # Extraer título y contenido
                titulo = soup.find('h1')
                titulo_text = self.limpiar_texto(titulo.get_text(strip=True)) if titulo else ""

                main_content = soup.find('div', class_='main-node-content')
                texto = ""
                if main_content:
                    paragraphs = main_content.find_all('p')
                    texto = "\n".join([self.limpiar_texto(p.get_text(strip=True)) for p in paragraphs if p.get_text(strip=True)])

                articulo = {
                    "id": url,
                    "titulo": titulo_text or "Sin título",
                    "fecha_publicacion": datetime.now().strftime('%Y-%m-%d'),
                    "url": url,
                    "contenido_texto": texto,
                    "resumen": texto[:200]+"..." if len(texto)>200 else texto,
                    "autores": [],
                    "temas": [termino_busqueda],
                    "fuente": "UNESCO",
                    "termino_busqueda": termino_busqueda,
                    "longitud_contenido": len(texto),
                    "fuente_contenido": "articulo_completo" if texto else "ninguna"
                }
                if articulo["id"] not in self.articulos_unicos:
                    self.articulos_unicos[articulo["id"]] = articulo
                    articulos_procesados.append(articulo)
                time.sleep(random.uniform(0.5, 1.5))
            except:
                continue
        return articulos_procesados

    def limpiar_texto(self, texto):
        # Eliminar emojis y caracteres especiales
        texto = re.sub(r'[^\w\s.,;:!?()%-]', '', texto)
        return texto

    def extraer_termino_busqueda(self, url):
        if "query=" in url:
            inicio = url.find("query=")+6
            fin = url.find("&", inicio)
            if fin==-1: fin = len(url)
            return url[inicio:fin].replace('+',' ')
        return "termino_desconocido"

    def guardar_json(self, datos, termino):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        nombre_seguro = termino.replace(' ','_')[:50]
        path = os.path.join(self.data_dir, f"unesco_{nombre_seguro}_{timestamp}.json")
        with open(path,'w',encoding='utf-8') as f:
            json.dump(datos,f,ensure_ascii=False,indent=2)
        print(f"Datos guardados en {path}")

if __name__ == "__main__":
    urls = [
        # Estrategias regulatorias y políticas gubernamentales
        "https://www.unesco.org/en/search?category=UNESCO&query=teenager+smartphone+addiction+laws",
        "https://www.unesco.org/en/search?category=UNESCO&query=social+media+age+restrictions+law",
        "https://www.unesco.org/en/search?category=UNESCO&query=screen+time+limits+legislation",
        "https://www.unesco.org/en/search?category=UNESCO&query=digital+addiction+prevention+programs",
        "https://www.unesco.org/en/search?category=UNESCO&query=youth+social+media+restrictions",
        "https://www.unesco.org/en/search?category=UNESCO&query=implemented+social+media+addiction+prevention+policies",
        "https://www.unesco.org/en/search?category=UNESCO&query=government+initiatives+reducing+adolescent+social+media+use",
        "https://www.unesco.org/en/search?category=UNESCO&query=school+based+programs+digital+wellness+implementation",
        "https://www.unesco.org/en/search?category=UNESCO&query=workplace+policies+social+media+usage+limits",
        
        # Intervenciones basadas en evidencia científica
        "https://www.unesco.org/en/search?category=UNESCO&query=evidence+based+attention+training+programs+adolescents",
        "https://www.unesco.org/en/search?category=UNESCO&query=digital+mindfulness+interventions+clinical+trials",
        "https://www.unesco.org/en/search?category=UNESCO&query=cognitive+behavioral+therapy+internet+addiction+implemented",
        "https://www.unesco.org/en/search?category=UNESCO&query=focus+enhancement+techniques+classroom+effectiveness",
        
        # Herramientas y tecnologías desplegadas
        "https://www.unesco.org/en/search?category=UNESCO&query=digital+wellbeing+tools+implementation+results",
        "https://www.unesco.org/en/search?category=UNESCO&query=screen+time+tracking+apps+effectiveness+studies",
        "https://www.unesco.org/en/search?category=UNESCO&query=attention+monitoring+technologies+real+world+use",
        "https://www.unesco.org/en/search?category=UNESCO&query=parental+control+software+adoption+outcomes",
        
        # Programas educativos y comunitarios
        "https://www.unesco.org/en/search?category=UNESCO&query=media+literacy+curriculum+evaluation+results",
        "https://www.unesco.org/en/search?category=UNESCO&query=digital+citizenship+programs+implementation+metrics",
        "https://www.unesco.org/en/search?category=UNESCO&query=attention+restoration+practices+school+integration",
        "https://www.unesco.org/en/search?category=UNESCO&query=mindfulness+training+focus+improvement+outcomes"
    ]
    colector = UNESCODataCollectorFast()
    colector.scrape_all_urls(urls)
