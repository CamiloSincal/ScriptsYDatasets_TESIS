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

class APNewsCollectorFast:
    def __init__(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..','..','datasets')
        base_dir = os.path.normpath(base_dir)

        self.data_dir = os.path.join(base_dir, 'data_modular', 'apnews')
        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.consolidados_dir, exist_ok=True)

        self.articulos_unicos = self.cargar_articulos_existentes()

    def cargar_articulos_existentes(self):
        articulos_unicos = {}
        archivos = glob.glob(os.path.join(self.data_dir, "ap_news_*.json"))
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
                "fuente": "AP News Selenium + Requests",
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
                container = wait.until(EC.presence_of_element_located((By.CLASS_NAME, "SearchResultsModule-main")))
                links = container.find_elements(By.TAG_NAME, "a")
                for a in links:
                    href = a.get_attribute("href")
                    if href and href.startswith("https://apnews.com") and href not in urls_articulos:
                        urls_articulos.append(href)
            except:
                break

            # Intentar ir a la siguiente página
            try:
                next_button = driver.find_element(By.CLASS_NAME, "Pagination-nextPage")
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
                content_div = soup.find('div', class_='RichTextStoryBody')
                texto = "\n".join([p.get_text(strip=True) for p in content_div.find_all('p')]) if content_div else ""
                articulo = {
                    "id": url,
                    "titulo": soup.title.string if soup.title else "",
                    "fecha_publicacion": datetime.now().strftime('%Y-%m-%d'),
                    "url": url,
                    "contenido_texto": texto,
                    "resumen": texto[:200]+"..." if len(texto)>200 else texto,
                    "autores": [],
                    "temas": [termino_busqueda],
                    "fuente": "AP News",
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

    def extraer_termino_busqueda(self, url):
        if "q=" in url:
            inicio = url.find("q=")+2
            fin = url.find("&", inicio)
            if fin==-1: fin = len(url)
            return url[inicio:fin].replace('+',' ')
        return "termino_desconocido"

    def guardar_json(self, datos, termino):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        nombre_seguro = termino.replace(' ','_')[:50]
        path = os.path.join(self.data_dir, f"ap_news_{nombre_seguro}_{timestamp}.json")
        with open(path,'w',encoding='utf-8') as f:
            json.dump(datos,f,ensure_ascii=False,indent=2)
        print(f"Datos guardados en {path}")

if __name__ == "__main__":
    urls = [
        # Políticas y regulaciones
        "https://apnews.com/search?q=social+media+regulation+children&s=0",
        "https://apnews.com/search?q=government+policy+digital+wellbeing+adolescents&s=0",
        "https://apnews.com/search?q=legislation+screen+time+regulation+schools&s=0",
        "https://apnews.com/search?q=national+initiatives+improve+youth+attention+span&s=0",
        "https://apnews.com/search?q=public+policy+improve+focus+adolescents&s=0",
        "https://apnews.com/search?q=education+ministry+program+digital+balance&s=0",
        "https://apnews.com/search?q=government+programs+reducing+teen+social+media+use&s=0",
        "https://apnews.com/search?q=digital+wellbeing+laws+implementation+youth&s=0",
        
        # Intervenciones basadas en evidencia
        "https://apnews.com/search?q=evidence+based+interventions+attention+improvement+adolescents&s=0",
        "https://apnews.com/search?q=Pomodoro+technique+effectiveness+study+students&s=0",
        "https://apnews.com/search?q=school+based+mindfulness+attention+outcomes&s=0",
        "https://apnews.com/search?q=validated+cognitive+training+programs+focus+improvement&s=0",
        "https://apnews.com/search?q=CBT+smartphone+overuse+implementation+adolescents&s=0",
        "https://apnews.com/search?q=focus+training+classroom+evaluation&s=0",
        "https://apnews.com/search?q=digital+detox+program+results+attention+span&s=0",

        # Herramientas tecnológicas
        "https://apnews.com/search?q=digital+wellbeing+apps+evaluation+results&s=0",
        "https://apnews.com/search?q=screen+time+tracking+tool+study+outcomes&s=0",
        "https://apnews.com/search?q=attention+monitoring+technology+real+world+implementation&s=0",
        "https://apnews.com/search?q=parental+control+app+focus+improvement+evaluation&s=0",
        "https://apnews.com/search?q=data+driven+interventions+improve+attention+span+youth&s=0",
        
        # Educación y comunidad
        "https://apnews.com/search?q=school+curriculum+attention+improvement+evaluation&s=0",
        "https://apnews.com/search?q=community+based+focus+training+program+outcomes&s=0",
        "https://apnews.com/search?q=mindfulness+in+schools+evaluation+focus+improvement&s=0",
        "https://apnews.com/search?q=attention+restoration+practices+in+education+policy&s=0",
        "https://apnews.com/search?q=digital+citizenship+education+attention+outcomes&s=0",

        # Iniciativas internacionales
        "https://apnews.com/search?q=OECD+policy+digital+wellbeing+education&s=0",
        "https://apnews.com/search?q=WHO+youth+attention+health+initiative&s=0",
        "https://apnews.com/search?q=UNESCO+digital+citizenship+evaluation&s=0"
    ]
    colector = APNewsCollectorFast()
    colector.scrape_all_urls(urls)
