"""
Основной скрипт для автоматической обработки PDF документов
Включает многопоточность, прогресс-бар, оптимизацию памяти
"""
import os
import sys
from pathlib import Path
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
import logging
import shutil
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import json
import numpy as np

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from config import *
from utils.image_processor import ImageProcessor

# Настройка логирования
try:
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(OUTPUT_DIR / 'processing.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
except Exception as e:
    # Если не удалось создать файл лога, используем только консоль
logging.basicConfig(
    level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

class PDFProcessor:
    """Класс для обработки PDF документов с оптимизацией"""
    
    def __init__(self):
        """Инициализация процессора"""
        try:
            self.processor = ImageProcessor(
                poppler_path=PDF_SETTINGS.get('poppler_path'),
                image_settings=IMAGE_SETTINGS,
                ocr_settings=OCR_SETTINGS
            )
        except Exception as e:
            logger.error(f"Ошибка при инициализации ImageProcessor: {str(e)}")
            raise
        self.processed_pages = set()  # Множество обработанных страниц
        
    def cleanup_temp(self):
        """Очистка временной папки"""
        try:
        if TEMP_DIR.exists():
            shutil.rmtree(TEMP_DIR)
        TEMP_DIR.mkdir(exist_ok=True)
        except Exception as e:
            logger.warning(f"Ошибка при очистке временной папки: {str(e)}")
    
    def is_page_processed(self, output_base_name, page_num):
        """Проверка, обработана ли страница"""
        if not OPTIMIZATION_SETTINGS.get('skip_processed', True):
            return False
        
        left_path = IMAGES_DIR / f"{output_base_name}_page{page_num}_left.jpg"
        right_path = IMAGES_DIR / f"{output_base_name}_page{page_num}_right.jpg"
        
        return left_path.exists() and right_path.exists()
    
    def process_single_page(self, page_data):
        """
        Обработка одной страницы PDF
        
        Args:
            page_data: словарь с данными страницы {
                'page_num': номер страницы,
                'image': PIL Image,
                'output_base_name': базовое имя для файлов
            }
            
        Returns:
            словарь с результатами обработки
        """
        try:
            page_num = page_data['page_num']
            image = page_data['image']
            output_base_name = page_data['output_base_name']
            
            # Проверяем, не обработана ли уже страница
            if self.is_page_processed(output_base_name, page_num):
                logger.info(f"Страница {page_num} уже обработана, пропускаем")
                return {
                    'page_num': page_num,
                    'success': True,
                    'skipped': True,
                    'text': ''
                }
            
            # Оптимизация памяти (опционально, может вызвать ошибки)
            try:
                memory_limit = OPTIMIZATION_SETTINGS.get('memory_limit_mb', 2048)
                if hasattr(self.processor, 'optimize_memory') and memory_limit > 0:
                    image_array = np.array(image)
                    optimized = self.processor.optimize_memory(
                        image_array, 
                        max_size_mb=memory_limit / 100  # Размер на страницу
                    )
                    if optimized is not None:
                        image = Image.fromarray(optimized)
            except Exception as e:
                logger.warning(f"Ошибка при оптимизации памяти для страницы {page_num}: {str(e)}")
                # Продолжаем с оригинальным изображением
            
            # Предобработка изображения
            if image is None:
                raise ValueError(f"Изображение страницы {page_num} пустое")
            
            processed_image = self.processor.preprocess_image(image)
            if processed_image is None:
                logger.warning(f"Предобработка вернула None для страницы {page_num}, используем оригинал")
                processed_image = np.array(image.convert('L')) if isinstance(image, Image.Image) else image
            
            # Разделение страницы пополам
            left_half, right_half = self.processor.split_page(processed_image)
            if left_half is None or right_half is None:
                raise ValueError(f"Не удалось разделить страницу {page_num} пополам")
            
            # Сохранение половинок
            left_path = IMAGES_DIR / f"{output_base_name}_page{page_num}_left.jpg"
            right_path = IMAGES_DIR / f"{output_base_name}_page{page_num}_right.jpg"
            
            try:
                self.processor.save_image(left_half, left_path)
            except Exception as e:
                logger.warning(f"Не удалось сохранить левую половину страницы {page_num}: {str(e)}")
            
            try:
                self.processor.save_image(right_half, right_path)
            except Exception as e:
                logger.warning(f"Не удалось сохранить правую половину страницы {page_num}: {str(e)}")
            
            # OCR для обеих половин (с обработкой ошибок)
            try:
                left_text = self.processor.perform_ocr(left_half)
            except Exception as e:
                logger.warning(f"Ошибка OCR для левой половины страницы {page_num}: {str(e)}")
                left_text = ""
            
            try:
                right_text = self.processor.perform_ocr(right_half)
            except Exception as e:
                logger.warning(f"Ошибка OCR для правой половины страницы {page_num}: {str(e)}")
                right_text = ""
            
            # Объединение текста
            page_text = f"\n--- Страница {page_num} (Левая половина) ---\n{left_text}\n"
            page_text += f"\n--- Страница {page_num} (Правая половина) ---\n{right_text}\n"
            page_text += "\n" + "="*80 + "\n"
            
            return {
                'page_num': page_num,
                'success': True,
                'skipped': False,
                'text': page_text,
                'left_path': str(left_path),
                'right_path': str(right_path)
            }
            
        except Exception as e:
            logger.error(f"Ошибка при обработке страницы {page_data.get('page_num', 'unknown')}: {str(e)}")
            return {
                'page_num': page_data.get('page_num', 0),
                'success': False,
                'error': str(e),
                'text': ''
            }
    
    def process_pdf(self, pdf_path, output_base_name=None):
        """
        Основной метод обработки PDF с многопоточностью
        
        Args:
            pdf_path: путь к PDF файлу
            output_base_name: базовое имя для выходных файлов
            
        Returns:
            словарь с результатами обработки
        """
        try:
            # Очистка временных файлов
            self.cleanup_temp()
            
            # Имя для выходных файлов
            if output_base_name is None:
                output_base_name = Path(pdf_path).stem
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_base_name = f"{output_base_name}_{timestamp}"
            
            logger.info(f"Начало обработки PDF: {pdf_path}")
            
            # Шаг 1: Конвертация PDF в JPEG
            logger.info("Конвертация PDF в изображения...")
            try:
                # Параметры для convert_from_path
                convert_params = {
                    'dpi': PDF_SETTINGS.get('dpi', 300),
                    'output_folder': str(TEMP_DIR),
                    'fmt': 'jpeg',
                }
                
                # Добавляем poppler_path только если он указан
                poppler_path = PDF_SETTINGS.get('poppler_path')
                if poppler_path:
                    convert_params['poppler_path'] = poppler_path
                
                # Опциональные параметры
                if PDF_SETTINGS.get('first_page'):
                    convert_params['first_page'] = PDF_SETTINGS['first_page']
                if PDF_SETTINGS.get('last_page'):
                    convert_params['last_page'] = PDF_SETTINGS['last_page']
                if PDF_SETTINGS.get('thread_count'):
                    convert_params['thread_count'] = PDF_SETTINGS['thread_count']
                
                images = convert_from_path(str(pdf_path), **convert_params)
            except FileNotFoundError as e:
                error_msg = f'Poppler не найден. Установите Poppler по пути: {PDF_SETTINGS.get("poppler_path", "не указан")}'
                logger.error(f"Ошибка при конвертации PDF: {error_msg}")
                return {'success': False, 'error': error_msg}
            except Exception as e:
                logger.error(f"Ошибка при конвертации PDF: {str(e)}")
                return {'success': False, 'error': f'Ошибка конвертации: {str(e)}'}
            
            if not images or len(images) == 0:
                logger.error("Не удалось конвертировать PDF в изображения")
                return {'success': False, 'error': 'Не удалось конвертировать PDF в изображения. Проверьте что Poppler установлен правильно.'}
            
            logger.info(f"Конвертировано {len(images)} страниц")
            
            # Подготовка данных для обработки
            page_data_list = []
            for page_num, image in enumerate(images, 1):
                if image is not None:
                    page_data_list.append({
                        'page_num': page_num,
                        'image': image,
                        'output_base_name': output_base_name
                    })
                else:
                    logger.warning(f"Страница {page_num} пустая, пропускаем")
            
            if not page_data_list:
                return {'success': False, 'error': 'Все страницы PDF пустые или повреждены'}
            
            # Шаг 2: Обработка страниц (с многопоточностью или без)
            all_text = []
            results = []
            
            use_multithreading = OPTIMIZATION_SETTINGS.get('use_multithreading', True)
            max_workers = OPTIMIZATION_SETTINGS.get('max_workers')
            
            if use_multithreading and len(images) > 1:
                # Многопоточная обработка
                logger.info(f"Обработка {len(images)} страниц в многопоточном режиме...")
                
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    # Создаем прогресс-бар
                    with tqdm(total=len(images), desc="Обработка страниц", unit="стр") as pbar:
                        # Запускаем задачи
                        future_to_page = {
                            executor.submit(self.process_single_page, page_data): page_data['page_num']
                            for page_data in page_data_list
                        }
                        
                        # Собираем результаты по мере выполнения
                        for future in as_completed(future_to_page):
                            page_num = future_to_page[future]
                            try:
                                result = future.result()
                                results.append(result)
                                if result['success'] and not result.get('skipped', False):
                                    all_text.append(result['text'])
                                pbar.update(1)
                            except Exception as e:
                                logger.error(f"Ошибка при обработке страницы {page_num}: {str(e)}")
                                results.append({
                                    'page_num': page_num,
                                    'success': False,
                                    'error': str(e)
                                })
                                pbar.update(1)
            else:
                # Последовательная обработка
                logger.info(f"Обработка {len(images)} страниц в последовательном режиме...")
                
                for page_data in tqdm(page_data_list, desc="Обработка страниц", unit="стр"):
                    result = self.process_single_page(page_data)
                    results.append(result)
                    if result['success'] and not result.get('skipped', False):
                        all_text.append(result['text'])
                
            # Сортировка результатов по номеру страницы
            results.sort(key=lambda x: x.get('page_num', 0))
            
            # Сортировка текста по номеру страницы (безопасная)
            def get_page_num(text):
                try:
                    if 'Страница ' in text:
                        parts = text.split('Страница ')[1].split(' ')[0]
                        return int(parts)
                except (ValueError, IndexError):
                    pass
                return 0
            all_text.sort(key=get_page_num)
            
            # Шаг 3: Сохранение всего текста
            text_output_path = TEXT_DIR / f"{output_base_name}_text.txt"
            try:
            with open(text_output_path, 'w', encoding='utf-8') as f:
                    if all_text:
                f.write('\n'.join(all_text))
                    else:
                        f.write('Текст не был извлечен из документа.\n')
            except Exception as e:
                logger.error(f"Ошибка при сохранении текста: {str(e)}")
                text_output_path = None
            
            # Сохранение метаданных
            metadata = {
                'pdf_path': str(pdf_path),
                'output_base_name': output_base_name,
                'total_pages': len(images),
                'processed_pages': len([r for r in results if r['success']]),
                'skipped_pages': len([r for r in results if r.get('skipped', False)]),
                'failed_pages': len([r for r in results if not r['success']]),
                'timestamp': datetime.now().isoformat(),
                'settings': {
                    'dpi': PDF_SETTINGS['dpi'],
                    'multithreading': use_multithreading
                }
            }
            
            metadata_path = TEXT_DIR / f"{output_base_name}_metadata.json"
            try:
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.error(f"Ошибка при сохранении метаданных: {str(e)}")
                metadata_path = None
            
            # Очистка временных файлов
            self.cleanup_temp()
            
            # Статистика
            processed_count = len([r for r in results if r['success'] and not r.get('skipped', False)])
            skipped_count = len([r for r in results if r.get('skipped', False)])
            failed_count = len([r for r in results if not r['success']])
            
            logger.info(f"Обработка завершена!")
            logger.info(f"  Всего страниц: {len(images)}")
            logger.info(f"  Обработано: {processed_count}")
            logger.info(f"  Пропущено: {skipped_count}")
            logger.info(f"  Ошибок: {failed_count}")
            logger.info(f"Изображения сохранены в: {IMAGES_DIR}")
            if text_output_path:
            logger.info(f"Текст сохранен в: {text_output_path}")
            if metadata_path:
                logger.info(f"Метаданные сохранены в: {metadata_path}")
            
            return {
                'success': True,
                'message': f'Обработано {processed_count} из {len(images)} страниц',
                'images_dir': str(IMAGES_DIR),
                'text_file': str(text_output_path) if text_output_path else None,
                'metadata_file': str(metadata_path) if metadata_path else None,
                'total_pages': len(images),
                'processed_pages': processed_count,
                'skipped_pages': skipped_count,
                'failed_pages': failed_count
            }
            
        except Exception as e:
            logger.error(f"Ошибка при обработке PDF: {str(e)}", exc_info=True)
            return {'success': False, 'error': str(e)}

def main():
    """Основная функция для запуска из командной строки"""
    # Проверка наличия Poppler
    poppler_path = PDF_SETTINGS.get('poppler_path')
    if not poppler_path:
        print("\n" + "="*60)
        print("ОШИБКА: Poppler не найден!")
        print("="*60)
        print("Убедитесь что Poppler установлен по пути:")
        try:
            # Попытка импортировать POPPLER_BASE_PATH из config
            if 'POPPLER_BASE_PATH' in globals():
                print(f"  {POPPLER_BASE_PATH}")
            else:
                from config import POPPLER_BASE_PATH
                print(f"  {POPPLER_BASE_PATH}")
        except (ImportError, AttributeError):
            print("  C:\\Users\\mecht\\Desktop\\Release-25.12.0-0")
        print("\nСкачать Poppler можно с:")
        print("  https://github.com/oschwartz10612/poppler-windows/releases")
        print("="*60 + "\n")
        return
    
    # Ищем PDF файлы в папке input
    pdf_files = list(INPUT_DIR.glob("*.pdf"))
    
    if not pdf_files:
        logger.warning(f"Поместите PDF файлы в папку: {INPUT_DIR}")
        print(f"\n[WARNING] PDF файлы не найдены в папке: {INPUT_DIR}")
        print(f"Поместите PDF файлы в эту папку и запустите скрипт снова.\n")
        return
    
    print("\n" + "="*60)
    print("PDF PROCESSOR - Автоматическая обработка документов")
    print("="*60)
    print(f"\nНайдено PDF файлов: {len(pdf_files)}")
    
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"  {i}. {pdf_file.name}")
    
    print("\n" + "="*60)
    
    # Обрабатываем все PDF файлы
    processor = PDFProcessor()
    
    for pdf_file in pdf_files:
        print(f"\n{'='*60}")
        print(f"Обработка: {pdf_file.name}")
        print(f"{'='*60}")
        
        result = processor.process_pdf(pdf_file)
        
        if result['success']:
            print(f"\n[OK] Успешно обработано!")
            print(f"  Страниц всего: {result['total_pages']}")
            print(f"  Обработано: {result['processed_pages']}")
            print(f"  Пропущено: {result['skipped_pages']}")
            print(f"  Ошибок: {result['failed_pages']}")
            if result.get('text_file'):
            print(f"  Текст: {Path(result['text_file']).name}")
            if result.get('metadata_file'):
                print(f"  Метаданные: {Path(result['metadata_file']).name}")
        else:
            print(f"\n[ERROR] Ошибка: {result['error']}")
    
    print(f"\n{'='*60}")
    print("Обработка всех файлов завершена!")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
