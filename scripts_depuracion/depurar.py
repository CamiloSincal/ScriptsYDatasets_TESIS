import json
import glob
import os
from datetime import datetime
import random
import re

class Depurador:
    def __init__(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.join(script_dir, '..', 'datasets')
        base_dir = os.path.normpath(base_dir)

        end_dir = os.path.join(script_dir,'..')
        end_dir = os.path.normpath(end_dir)

        self.consolidados_dir = os.path.join(base_dir, 'consolidados')
        self.depurados_dir = os.path.join(end_dir, 'datasets_depurados')
        
        if not os.path.exists(self.depurados_dir):
            os.makedirs(self.depurados_dir)

        # Palabras clave para filtrado
        self.palabras_incluir = [
            # Términos específicos de atención y concentración
            "attention", "focus", "concentration", "cognitive control",
            "attention span", "mental focus", "sustained attention",
            "selective attention", "executive function",
            
            # Estrategias y técnicas
            "training", "exercise", "technique", "method", "strategy",
            "intervention", "practice", "program", "therapy",
            
            # Mejora y enhancement
            "improvement", "enhancement", "boost", "development",
            "strengthen", "increase", "expand",
            
            # Contextos de aplicación
            "classroom", "education", "learning", "workplace",
            "academic", "professional", "daily life"
        ]

        # Palabras clave para excluir
        self.palabras_excluir = [
            "celebrity", "entertainment", "movie", "music", "fashion", "sports",
            "game", "gaming", "hardware", "device", "tablet", "computer",
            "product", "sales", "market", "business", "financial",
            "review", "opinion", "blog", "personal", "celebrity"
        ]

        # Secciones que SI queremos incluir
        self.secciones_incluir = [
            "technology", "health", "education", "policy", "science", 
            "politics", "family", "parenting", "mental health", "digital"
        ]
        
        # Secciones que NO queremos
        self.secciones_excluir = [
            "arts", "sports", "fashion", "entertainment", "style", 
            "games", "travel", "food", "automotive", "real estate"
        ]

        self.tipos_excluir = ["blog", "op-ed", "review", "opinion", "personal"]

        # Pares de palabras que deben aparecer juntas para ser relevantes
        self.pares_contexto = [
            # Estrategias de mejora
            ("attention", "training"), ("focus", "enhancement"),
            ("concentration", "technique"), ("attention span", "improvement"),
            ("cognitive", "training"), ("mental", "focus"),
            
            # Métodos específicos
            ("mindfulness", "attention"), ("meditation", "concentration"),
            ("pomodoro", "technique"), ("deep", "work"),
            
            # Contextos de aplicación
            ("classroom", "attention"), ("education", "focus"),
            ("workplace", "concentration")
        ]

    def verificar_proximidad_palabras(self, texto, palabra1, palabra2, distancia_max=5):
        palabras = texto.split()
        try:
            idx1 = palabras.index(palabra1)
            idx2 = palabras.index(palabra2)
            return abs(idx1 - idx2) <= distancia_max
        except ValueError:
            return False

    def normalizar_texto(self, texto):
        if not texto:
            return ""
        texto = re.sub(r'[^\w\s]', '', texto)  # Remover puntuación
        texto = re.sub(r'\s+', ' ', texto)     # Normalizar espacios
        return texto.strip().lower()

    def cargar_consolidados(self):
        patron_busqueda = os.path.join(self.consolidados_dir, "*CONSOLIDADO*.json")
        archivos_encontrados = glob.glob(patron_busqueda)
        
        if not archivos_encontrados:
            print("No se encontraron archivos consolidados")
            return []
        
        print(f"Encontrados {len(archivos_encontrados)} archivos:")
        for archivo in archivos_encontrados:
            print(f"    {os.path.basename(archivo)}")
        
        todos_articulos = []
        estadisticas_fuentes = {}
        
        for archivo in archivos_encontrados:
            try:
                with open(archivo, 'r', encoding='utf-8') as f:
                    datos = json.load(f)
                
                if "articulos_consolidados" in datos:
                    articulos = datos["articulos_consolidados"]
                elif "articulos" in datos:
                    articulos = datos["articulos"]
                else:
                    articulos = []
                    for key, value in datos.items():
                        if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
                            if "titulo" in value[0] or "title" in value[0]:
                                articulos = value
                                break
                
                fuente = datos.get("metadata", {}).get("fuente", "desconocida")
                estadisticas_fuentes[fuente] = len(articulos)
                todos_articulos.extend(articulos)
                
                print(f"    {fuente}: {len(articulos)} articulos")
                
            except Exception as e:
                print(f"    Error cargando {archivo}: {e}")
                continue
        
        print(f"\nTotal articulos cargados: {len(todos_articulos)}")
        for fuente, cantidad in estadisticas_fuentes.items():
            print(f"   - {fuente}: {cantidad} articulos")
        
        return todos_articulos

    def aplicar_filtros_mejorado(self, articulos):
        articulos_filtrados = []
        razones_exclusion = {
            "sin_palabras_clave": 0,
            "contiene_palabras_excluir": 0,
            "muy_corto": 0,
            "falta_contexto_relevante": 0
        }

        for i, articulo in enumerate(articulos):
            if i % 500 == 0 and i > 0:
                print(f"Procesando {i} de {len(articulos)} articulos")

            titulo = articulo.get("titulo", articulo.get("title", "")).lower()
            contenido = articulo.get("contenido_texto", articulo.get("content", "")).lower()
            resumen = articulo.get("resumen", articulo.get("summary", "")).lower()
            
            texto_completo = f"{titulo} {contenido} {resumen}"
            
            # Verificar longitud mínima (aumentada)
            if len(texto_completo.strip()) < 200:
                razones_exclusion["muy_corto"] += 1
                continue
            
            # Verificar palabras a excluir
            contiene_excluir = any(palabra in texto_completo for palabra in self.palabras_excluir)
            if contiene_excluir:
                razones_exclusion["contiene_palabras_excluir"] += 1
                continue
            
            # Verificar palabras a incluir
            contiene_incluir = any(palabra in texto_completo for palabra in self.palabras_incluir)
            if not contiene_incluir:
                razones_exclusion["sin_palabras_clave"] += 1
                continue
            
            # Verificar contexto relevante
            contexto_relevante = any(
                palabra1 in texto_completo and palabra2 in texto_completo and
                self.verificar_proximidad_palabras(texto_completo, palabra1, palabra2)
                for palabra1, palabra2 in self.pares_contexto
            )
            
            if not contexto_relevante:
                razones_exclusion["falta_contexto_relevante"] += 1
                continue
                
            articulos_filtrados.append(articulo)

        print(f"Resumen de aplicacion de filtros mejorados:")
        print(f"Articulos que pasaron los filtros: {len(articulos_filtrados)}")
        print(f"Excluidos por:")
        for razon, cantidad in razones_exclusion.items():
            print(f" - {razon}: {cantidad}")

        return articulos_filtrados

    def aplicar_filtros_por_tipo_mejorado(self, articulos):
        articulos_filtrados = []
        razones_exclusion = {
            "seccion_no_relevante": 0,
            "seccion_excluida": 0,
            "tipo_no_relevante": 0,
            "sin_contenido_suficiente": 0
        }

        for articulo in articulos:
            seccion = articulo.get("seccion", articulo.get("section", "")).lower()
            tipo_material = articulo.get("tipo_material", articulo.get("type", "")).lower()
            longitud = articulo.get("longitud_contenido", 0)
            
            # Verificar si la sección está en la lista de inclusion
            if seccion and self.secciones_incluir:
                seccion_relevante = any(sec in seccion for sec in self.secciones_incluir)
                if not seccion_relevante:
                    razones_exclusion["seccion_no_relevante"] += 1
                    continue
            
            # Verificar secciones excluidas
            if any(sec in seccion for sec in self.secciones_excluir):
                razones_exclusion["seccion_excluida"] += 1
                continue
            
            # Filtro por tipo de material
            if any(tipo in tipo_material for tipo in self.tipos_excluir):
                razones_exclusion["tipo_no_relevante"] += 1
                continue
            
            # Longitud mínima aumentada
            if longitud < 300:
                razones_exclusion["sin_contenido_suficiente"] += 1
                continue
            
            articulos_filtrados.append(articulo)

        print(f"Resumen de aplicacion de filtros de metadatos mejorados:")
        print(f"Articulos que pasaron el filtro: {len(articulos_filtrados)}")
        print(f"Excluidos por:")
        for razon, cantidad in razones_exclusion.items():
            print(f" - {razon}: {cantidad}")
        
        return articulos_filtrados

    def eliminar_duplicados_mejorado(self, articulos):
        articulos_unicos = {}
        duplicados_encontrados = 0

        for articulo in articulos:
            articulo_id = articulo.get("id") or articulo.get("_id")
            titulo = articulo.get("titulo", articulo.get("title", "")).lower()
            
            # Normalizar el título para mejor comparación
            titulo_normalizado = self.normalizar_texto(titulo)
            
            # Usar combinación de ID y título normalizado
            clave_unica = articulo_id if articulo_id else titulo_normalizado[:150]
            
            if clave_unica not in articulos_unicos:
                articulos_unicos[clave_unica] = articulo
            else:
                # Conservar el artículo con más contenido
                existente = articulos_unicos[clave_unica]
                if articulo.get("longitud_contenido", 0) > existente.get("longitud_contenido", 0):
                    articulos_unicos[clave_unica] = articulo
                duplicados_encontrados += 1
        
        resultado = list(articulos_unicos.values())
        
        print(f"Resumen de eliminacion de duplicados mejorada:")
        print(f" - Articulos unicos: {len(resultado)}")
        print(f" - Duplicados eliminados: {duplicados_encontrados}")

        return resultado

    def mostrar_muestra_aleatoria(self, articulos, tamaño_muestra=10):
        print(f"\nMuestra aleatoria para validacion ({tamaño_muestra} articulos):")
        print("=" * 80)
        
        if not articulos or not isinstance(articulos, list):
            print("No hay articulos para mostrar o formato incorrecto")
            return
        
        tamaño_muestra = min(tamaño_muestra, len(articulos))
        
        try:
            indices_aleatorios = random.sample(range(len(articulos)), tamaño_muestra)
            muestra = [articulos[i] for i in indices_aleatorios]
            
            for i, articulo in enumerate(muestra, 1):
                titulo = articulo.get("titulo", articulo.get("title", "Sin titulo"))
                fuente = articulo.get("fuente", "Fuente desconocida")
                seccion = articulo.get("seccion", "Sin seccion")
                
                print(f"{i}. [{fuente}] {titulo}")
                print(f"   Seccion: {seccion}")
                print(f"   Longitud: {articulo.get('longitud_contenido', 0)} caracteres")
                print("-" * 80)
                
        except Exception as e:
            print(f"Error al generar muestra: {e}")
            print("Mostrando primeros articulos como alternativa:")
            for i, articulo in enumerate(articulos[:tamaño_muestra], 1):
                titulo = articulo.get("titulo", articulo.get("title", "Sin titulo"))
                fuente = articulo.get("fuente", "Fuente desconocida")
                print(f"{i}. [{fuente}] {titulo}")

    def guardar_dataset(self, articulos):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        nombre_archivo = f"dataset_depurado_{timestamp}_f1.json"
        ruta_completa = os.path.join(self.depurados_dir, nombre_archivo)
        
        dataset_final = {
            "metadata": {
                "proyecto": "Dataset Depurado - Fase 1 Mejorada",
                "fecha_depuracion": datetime.now().isoformat(),
                "total_articulos_original": getattr(self, 'total_original', 0),
                "total_articulos_depurados": len(articulos),
                "tasa_retencion": f"{(len(articulos) / getattr(self, 'total_original', 1)) * 100:.1f}%",
                "filtros_aplicados": [
                    "Palabras clave con verificacion de proximidad",
                    "Inclusion y exclusion de secciones especificas",
                    "Eliminacion de duplicados mejorada",
                    "Longitud minima de contenido aumentada",
                    "Verificacion de contexto relevante"
                ]
            },
            "articulos_depurados": articulos
        }
        
        try:
            with open(ruta_completa, 'w', encoding='utf-8') as f:
                json.dump(dataset_final, f, ensure_ascii=False, indent=2)
            
            print(f"\nDataset guardado exitosamente:")
            print(f" - Ubicacion: {ruta_completa}")
            print(f" - Articulos originales: {dataset_final['metadata']['total_articulos_original']}")
            print(f" - Articulos depurados: {dataset_final['metadata']['total_articulos_depurados']}")
            print(f" - Tasa de retencion: {dataset_final['metadata']['tasa_retencion']}")
            
            return ruta_completa
            
        except Exception as e:
            print(f"Error guardando dataset depurado: {e}")
            return None

    def ejecutar_depuracion_completa_mejorada(self):
        print("Depuracion mejorada iniciada")
        todos_articulos = self.cargar_consolidados()
        if not todos_articulos:
            print("No se pueden cargar articulos, verificar la ruta.")
            return
        
        self.total_original = len(todos_articulos)
        
        # Usar los metodos mejorados
        articulos_filtrados_palabras = self.aplicar_filtros_mejorado(todos_articulos)
        articulos_filtrados_metadatos = self.aplicar_filtros_por_tipo_mejorado(articulos_filtrados_palabras)
        articulos_unicos = self.eliminar_duplicados_mejorado(articulos_filtrados_metadatos)
        
        # Mostrar muestra para validacion
        self.mostrar_muestra_aleatoria(articulos_unicos)
        
        ruta_final = self.guardar_dataset(articulos_unicos)
        
        print(f"\nDepuracion completada")
        print(f"Dataset final: {len(articulos_unicos)} articulos relevantes")
        
        return ruta_final

if __name__ == "__main__":
    depurador = Depurador()
    depurador.ejecutar_depuracion_completa_mejorada()