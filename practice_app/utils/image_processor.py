"""
Класс ImageProcessor для обработки изображений из PDF
Включает предобработку, разделение страниц и OCR
"""
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
import os
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# Попытка найти Tesseract автоматически, если не в PATH
try:
    pytesseract.get_tesseract_version()
except Exception:
    # Стандартные пути к Tesseract в Windows
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Tesseract-OCR\tesseract.exe",
    ]
    for path in tesseract_paths:
        if Path(path).exists():
            pytesseract.pytesseract.tesseract_cmd = path
            logger.info(f"Tesseract найден: {path}")
            break

class ImageProcessor:
    """Класс для обработки изображений: предобработка, разделение, OCR"""
    
    def __init__(self, poppler_path=None, image_settings=None, ocr_settings=None):
        """
        Инициализация процессора изображений
        
        Args:
            poppler_path: Путь к Poppler (не используется напрямую, но сохраняется)
            image_settings: Словарь с настройками обработки изображений
            ocr_settings: Словарь с настройками OCR
        """
        self.poppler_path = poppler_path
        
        # Настройки по умолчанию
        self.image_settings = image_settings or {
            'brightness_factor': 1.5,
            'contrast_factor': 1.3,
            'threshold_value': 180,
            'denoise_strength': 3,
            'sharpening': True,
            'clahe_clip_limit': 3.0,
            'clahe_tile_size': (8, 8),
        }
        
        self.ocr_settings = ocr_settings or {
            'lang': 'rus+eng',
            'psm': 6,
            'oem': 3,
            'config': '--oem 3 --psm 6',
        }
    
    def preprocess_image(self, image):
        """
        Делает текст чётким и читабельным для OCR (рукопись → печатный).
        - Осветление/затемнение по яркости фона
        - Усиление контраста (CLAHE)
        - Резкость
        - Чёткий ч/б порог
        - Соединение разорванных штрихов рукописи
        """
        try:
            if isinstance(image, Image.Image):
                img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            else:
                img = image.copy()

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # 1. Коррекция яркости: если тёмный документ — осветляем, если бледный — затемняем
            mean_val = np.mean(gray)
            if mean_val < 120:
                gray = cv2.convertScaleAbs(gray, alpha=1.3, beta=40)
            elif mean_val > 200:
                gray = cv2.convertScaleAbs(gray, alpha=0.9, beta=-30)

            # 2. CLAHE — усиление контраста (слова чётче)
            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # 3. Усиление контраста
            enhanced = cv2.convertScaleAbs(enhanced, alpha=1.3, beta=-15)

            # 4. Резкость — буквы читабельнее
            kernel_sharp = np.array([[-0.5, -0.5, -0.5],
                                    [-0.5,  5.0, -0.5],
                                    [-0.5, -0.5, -0.5]])
            sharpened = cv2.filter2D(enhanced, -1, kernel_sharp)

            # 5. Сглаживание шума (ядро нечётное)
            blurred = cv2.GaussianBlur(sharpened, (3, 3), 0)

            # 6. Адаптивный порог — текст чёрный, фон белый
            binary = cv2.adaptiveThreshold(
                blurred, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                blockSize=11,
                C=5
            )

            # 7. Морфологическое замыкание — соединяет разорванные штрихи рукописи
            kernel = np.ones((2, 2), np.uint8)
            closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)

            # 8. Удаление мелкого шума
            cleaned = cv2.medianBlur(closed, 3)

            return cleaned

        except Exception as e:
            logger.error(f"Ошибка предобработки: {str(e)}")
            try:
                if isinstance(image, Image.Image):
                    arr = np.array(image.convert('L'))
                else:
                    arr = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
                return arr
            except Exception:
                return image
    
    def split_page(self, image):
        """
        Разделение изображения страницы на две равные половины
        
        Args:
            image: numpy array изображения
            
        Returns:
            tuple: (левая_половина, правая_половина)
        """
        try:
            # Получаем размеры изображения
            if len(image.shape) == 3:
                height, width = image.shape[:2]
            else:
                height, width = image.shape
            
            # Разделяем пополам
            mid_point = width // 2
            
            # Левая половина
            left_half = image[:, :mid_point]
            
            # Правая половина
            right_half = image[:, mid_point:]
            
            return left_half, right_half
            
        except Exception as e:
            logger.error(f"Ошибка при разделении страницы: {str(e)}")
            # Возвращаем оригинал в случае ошибки
            return image, image
    
    def perform_ocr(self, image, lang=None):
        """
        Распознавание текста с изображения с использованием Tesseract.
        """
        try:
            pil_image = self._to_pil(image)
            ocr_lang = lang or self.ocr_settings.get('lang', 'rus+eng')
            config = self.ocr_settings.get('config', '--oem 3 --psm 6')
            text = pytesseract.image_to_string(pil_image, lang=ocr_lang, config=config)
            return text.strip()
        except Exception as e:
            logger.error(f"Ошибка OCR: {str(e)}")
            return ""

    def _to_pil(self, image):
        """Конвертация в PIL Image."""
        if isinstance(image, np.ndarray):
            if len(image.shape) == 2:
                return Image.fromarray(image, mode='L')
            return Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        return image

    def perform_ocr_to_table(self, image, lang=None):
        """
        Считывание текста с сохранением структуры страницы (как на скане).
        Возвращает таблицу: каждая строка = строка на странице, колонки по расположению слева направо.
        """
        try:
            pil_image = self._to_pil(image)
            ocr_lang = lang or self.ocr_settings.get('lang', 'rus+eng')
            config = '--oem 3 --psm 6'
            data = pytesseract.image_to_data(pil_image, lang=ocr_lang, config=config, output_type=pytesseract.Output.DICT)

            words = []
            for i, text in enumerate(data['text']):
                t = (text or "").strip()
                if not t:
                    continue
                words.append({
                    'text': t,
                    'left': data['left'][i],
                    'top': data['top'][i],
                    'width': data['width'][i],
                    'height': data['height'][i],
                })

            if not words:
                # Fallback: обычный OCR по строкам
                text = pytesseract.image_to_string(pil_image, lang=ocr_lang, config=config)
                lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
                return [[ln] for ln in lines] if lines else []

            # Группируем по строкам (слова на одной линии по top)
            avg_h = sum(w['height'] for w in words) / len(words) if words else 10
            y_thresh = max(8, avg_h * 0.6)
            rows_dict = {}
            for w in words:
                row_key = int(w['top'] // y_thresh) * y_thresh
                if row_key not in rows_dict:
                    rows_dict[row_key] = []
                rows_dict[row_key].append(w)

            # Собираем строки, разбиваем на ячейки по промежуткам
            x_gap = 20
            table_rows = []
            for row_key in sorted(rows_dict.keys()):
                row_words = sorted(rows_dict[row_key], key=lambda w: w['left'])
                cells = []
                cell_text = []
                prev_right = -999
                for w in row_words:
                    if w['left'] - prev_right > x_gap and cell_text:
                        cells.append(' '.join(cell_text))
                        cell_text = []
                    cell_text.append(w['text'])
                    prev_right = w['left'] + w['width']
                if cell_text:
                    cells.append(' '.join(cell_text))
                if cells:
                    table_rows.append(cells)

            return table_rows if table_rows else []
        except Exception as e:
            logger.error(f"Ошибка OCR to table: {str(e)}")
            return []
    
    def save_image(self, image, path):
        """
        Сохранение обработанных изображений
        
        Args:
            image: numpy array или PIL Image
            path: путь для сохранения (Path или str)
        """
        try:
            # Создаем директорию если нужно
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            if isinstance(image, np.ndarray):
                # Сохраняем через OpenCV
                cv2.imwrite(str(path), image)
            else:
                # Сохраняем через PIL
                image.save(path)
                
        except Exception as e:
            logger.error(f"Ошибка при сохранении изображения {path}: {str(e)}")
    
    def optimize_memory(self, image, max_size_mb=10):
        """
        Оптимизация изображения для экономии памяти
        
        Args:
            image: numpy array изображения
            max_size_mb: максимальный размер в МБ
            
        Returns:
            Оптимизированное изображение
        """
        try:
            # Вычисляем текущий размер в МБ
            if isinstance(image, np.ndarray):
                size_mb = image.nbytes / (1024 * 1024)
            else:
                size_mb = image.size[0] * image.size[1] * 3 / (1024 * 1024)
            
            if size_mb <= max_size_mb:
                return image
            
            # Уменьшаем размер изображения
            scale_factor = np.sqrt(max_size_mb / size_mb)
            
            if isinstance(image, np.ndarray):
                height, width = image.shape[:2]
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                return cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
            else:
                new_size = (int(image.size[0] * scale_factor), int(image.size[1] * scale_factor))
                return image.resize(new_size, Image.Resampling.LANCZOS)
                
        except Exception as e:
            logger.warning(f"Ошибка при оптимизации памяти: {str(e)}")
            return image
