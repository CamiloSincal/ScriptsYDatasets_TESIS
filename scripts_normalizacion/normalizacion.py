import json
import glob
import os
import re
from datetime import datetime
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
from nltk import pos_tag
import nltk
import unicodedata

def descargar_recursos_nltk():
    recursos = ['punkt', 'stopwords', 'wordnet', 'averaged_perceptron_tagger']
    for recurso in recursos:
        try:
            nltk.download(recurso)
        except:
            print(f"Nota: No se pudo descargar {recurso}")

descargar_recursos_nltk()

class LimpiadorTextoAvanzado:
    def __init__(self):
        self.lematizador = WordNetLemmatizer()
        self.palabras_vacias_en = set(stopwords.words('english'))
        self.palabras_vacias_es = set(stopwords.words('spanish'))
        
        self.palabras_preservar = {
            'ai', 'ml', 'nlp', 'llm', 'online', 'safety', 'cyber', 'bullying',
            'attention', 'focus', 'cognitive', 'training', 'adolescent', 'teen',
            'social', 'media', 'digital', 'policy', 'regulation', 'restrictive',
            'prohibitive', 'educational', 'algorithm', 'dopamine', 'neuroplasticity'
        }
        
        self.palabras_vacias_personalizadas = {
            'etc', 'eg', 'ie', 'cf', 'viz', 'namely', 'specifically'
        }

    def normalizar_unicode(self, texto):
        return unicodedata.normalize('NFKD', texto).encode('ASCII', 'ignore').decode('ASCII')

    def eliminar_etiquetas_html(self, texto):
        return re.sub(r'<[^>]+>', '', texto)

    def eliminar_caracteres_especiales(self, texto, patrones_preservar=None):
        if patrones_preservar:
            marcadores_posicion = {}
            for i, patron in enumerate(patrones_preservar):
                marcador = f'__PATRON_{i}__'
                texto = texto.replace(patron, marcador)
                marcadores_posicion[marcador] = patron
            
            texto = re.sub(r'[^\w\s]', ' ', texto)
            
            for marcador, patron in marcadores_posicion.items():
                texto = texto.replace(marcador, patron)
        else:
            texto = re.sub(r'[^\w\s]', ' ', texto)
        
        return texto

    def corregir_contracciones(self, texto):
        contracciones = {
            r"won't": "will not", r"can't": "cannot", r"n't": " not",
            r"'re": " are", r"'s": " is", r"'d": " would", r"'ll": " will",
            r"'t": " not", r"'ve": " have", r"'m": " am"
        }
        
        for contraccion, expansion in contracciones.items():
            texto = re.sub(contraccion, expansion, texto)
        return texto

    def lematizar_texto(self, texto):
        tokens = word_tokenize(texto)
        etiquetas_pos = pos_tag(tokens)
        
        tokens_lematizados = []
        for token, etiqueta_pos in etiquetas_pos:
            if token.lower() in self.palabras_preservar:
                tokens_lematizados.append(token)
                continue
                
            if etiqueta_pos.startswith('V'):
                lema = self.lematizador.lemmatize(token, pos='v')
            elif etiqueta_pos.startswith('J'):
                lema = self.lematizador.lemmatize(token, pos='a')
            elif etiqueta_pos.startswith('R'):
                lema = self.lematizador.lemmatize(token, pos='r')
            else:
                lema = self.lematizador.lemmatize(token, pos='n')
            
            tokens_lematizados.append(lema)
        
        return ' '.join(tokens_lematizados)

    def eliminar_palabras_vacias_avanzado(self, texto):
        tokens = word_tokenize(texto)
        
        tokens_filtrados = []
        for token in tokens:
            token_minuscula = token.lower()
            
            if (token_minuscula in self.palabras_preservar or 
                len(token) <= 2 or
                token_minuscula in self.palabras_vacias_personalizadas):
                tokens_filtrados.append(token)
                continue
                
            if (token_minuscula not in self.palabras_vacias_en and 
                token_minuscula not in self.palabras_vacias_es and
                token.isalnum()):
                tokens_filtrados.append(token)
        
        return ' '.join(tokens_filtrados)

    def limpiar_texto_completo(self, texto):
        if not texto or not isinstance(texto, str):
            return ""
        
        texto = texto.lower()
        texto = self.normalizar_unicode(texto)
        texto = self.eliminar_etiquetas_html(texto)
        texto = self.corregir_contracciones(texto)
        texto = self.eliminar_caracteres_especiales(texto)
        texto = re.sub(r'\d+', '', texto)
        texto = re.sub(r'\s+', ' ', texto)
        texto = texto.strip()
        
        texto = self.eliminar_palabras_vacias_avanzado(texto)
        texto = self.lematizar_texto(texto)
        
        return texto

class ProcesadorIntegracionDatos:
    def __init__(self, directorio_base):
        self.directorio_base = directorio_base
        self.directorio_depurados = os.path.join(directorio_base,'..', 'datasets_depurados')
        self.directorio_ai_manuales = os.path.join(directorio_base,'..', 'ai_manuales')
        self.limpiador = LimpiadorTextoAvanzado()
        
    def cargar_dataset_depurado(self):
        patron = os.path.join(self.directorio_depurados, "dataset_depurado_*.json")
        archivos = glob.glob(patron)
        
        if not archivos:
            raise FileNotFoundError(f"No se encontraron datasets depurados en {self.directorio_depurados}")
        
        archivo_mas_reciente = max(archivos, key=os.path.getctime)
        print(f"Cargando dataset depurado: {os.path.basename(archivo_mas_reciente)}")
        
        with open(archivo_mas_reciente, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def cargar_datasets_ai_manuales(self):
        patron = os.path.join(self.directorio_ai_manuales, "*.json")
        archivos = glob.glob(patron)
        
        if not archivos:
            raise FileNotFoundError(f"No se encontraron datasets AI manuales en {self.directorio_ai_manuales}")
        
        todos_datasets = []
        for archivo in archivos:
            print(f"Cargando dataset AI manual: {os.path.basename(archivo)}")
            with open(archivo, 'r', encoding='utf-8') as f:
                dataset = json.load(f)
                todos_datasets.append(dataset)
        
        return todos_datasets
    
    def extraer_articulos_de_datasets(self, datasets):
        todos_articulos = []
        
        for dataset in datasets:
            if 'articulos_consolidados' in dataset:
                todos_articulos.extend(dataset['articulos_consolidados'])
            elif 'articulos_depurados' in dataset:
                todos_articulos.extend(dataset['articulos_depurados'])
            elif 'articles' in dataset:
                todos_articulos.extend(dataset['articles'])
        
        return todos_articulos
    
    def limpiar_texto_articulo(self, articulo):
        if 'contenido_texto' in articulo:
            articulo['texto_limpio'] = self.limpiador.limpiar_texto_completo(
                articulo['contenido_texto']
            )
        elif 'content' in articulo:
            articulo['texto_limpio'] = self.limpiador.limpiar_texto_completo(
                articulo['content']
            )
        
        if 'titulo' in articulo:
            articulo['titulo_limpio'] = self.limpiador.limpiar_texto_completo(
                articulo['titulo']
            )
        elif 'title' in articulo:
            articulo['titulo_limpio'] = self.limpiador.limpiar_texto_completo(
                articulo['title']
            )
        
        if 'resumen' in articulo:
            articulo['resumen_limpio'] = self.limpiador.limpiar_texto_completo(
                articulo['resumen']
            )
        elif 'summary' in articulo:
            articulo['resumen_limpio'] = self.limpiador.limpiar_texto_completo(
                articulo['summary']
            )
        
        return articulo
    
    def procesar_y_combinar_datasets(self):
        print("Iniciando proceso de integración y limpieza de datos...")
        
        datos_depurado = self.cargar_dataset_depurado()
        datos_ai_manuales = self.cargar_datasets_ai_manuales()
        
        todos_datasets = [datos_depurado] + datos_ai_manuales
        todos_articulos = self.extraer_articulos_de_datasets(todos_datasets)
        
        print(f"Total de artículos antes de la limpieza: {len(todos_articulos)}")
        
        articulos_limpios = []
        estadisticas_limpieza = {
            'total_procesados': 0,
            'limpiados_exitosamente': 0,
            'errores': 0
        }
        
        for i, articulo in enumerate(todos_articulos):
            if i % 100 == 0:
                print(f"Procesando artículo {i}/{len(todos_articulos)}")
            
            estadisticas_limpieza['total_procesados'] += 1
            
            try:
                articulo_limpio = self.limpiar_texto_articulo(articulo.copy())
                articulos_limpios.append(articulo_limpio)
                estadisticas_limpieza['limpiados_exitosamente'] += 1
                
            except Exception as e:
                print(f"Error limpiando artículo {i}: {e}")
                estadisticas_limpieza['errores'] += 1
                articulos_limpios.append(articulo)
        
        dataset_final = {
            "metadata": {
                "proyecto": "Dataset Integrado para Clasificación NLP - Fase de Limpieza Avanzada",
                "fecha_procesamiento": datetime.now().isoformat(),
                "total_articulos_original": len(todos_articulos),
                "total_articulos_limpios": len(articulos_limpios),
                "estadisticas_limpieza": estadisticas_limpieza,
                "fuentes_combinadas": [
                    "dataset_depurado",
                    "ai_manuales"
                ],
                "tecnicas_limpieza_aplicadas": [
                    "normalizacion_unicode",
                    "eliminacion_html",
                    "expansion_contracciones",
                    "eliminacion_caracteres_especiales",
                    "eliminacion_numeros",
                    "normalizacion_espacios",
                    "eliminacion_stopwords_avanzada",
                    "lematizacion_con_pos_tags"
                ]
            },
            "articulos_limpios": articulos_limpios
        }
        
        directorio_salida = os.path.join(self.directorio_base, 'datasets_limpios')
        os.makedirs(directorio_salida, exist_ok=True)
        
        marca_tiempo = datetime.now().strftime('%Y%m%d_%H%M')
        archivo_salida = os.path.join(directorio_salida, f"dataset_limpio_avanzado_{marca_tiempo}.json")
        
        with open(archivo_salida, 'w', encoding='utf-8') as f:
            json.dump(dataset_final, f, ensure_ascii=False, indent=2)
        
        print(f"\nProceso de limpieza completado!")
        print(f"Limpieza exitosa: {estadisticas_limpieza['limpiados_exitosamente']}/{estadisticas_limpieza['total_procesados']}")
        print(f"Errores encontrados: {estadisticas_limpieza['errores']}")
        print(f"Dataset final guardado en: {archivo_salida}")
        
        return dataset_final, archivo_salida

if __name__ == "__main__":
    directorio_base = os.path.dirname(os.path.abspath(__file__))
    
    procesador = ProcesadorIntegracionDatos(directorio_base)
    dataset_final, ruta_salida = procesador.procesar_y_combinar_datasets()
    
    print("\nMuestra de artículos limpios:")
    for i, articulo in enumerate(dataset_final['articulos_limpios'][:3]):
        print(f"\n--- Artículo {i+1} ---")
        print(f"Título original: {articulo.get('titulo', 'N/A')}")
        print(f"Título limpio: {articulo.get('titulo_limpio', 'N/A')}")
        print(f"Vista previa texto: {articulo.get('texto_limpio', 'N/A')[:200]}...")