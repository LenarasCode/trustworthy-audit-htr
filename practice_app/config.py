"""
Конфигурационный файл для проекта обработки PDF
Автоматически находит Poppler и настраивает все пути
"""
import os
from pathlib import Path

# Базовый путь проекта
BASE_DIR = Path(__file__).parent

# Пути к папкам
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"

# Создание папок
for directory in [INPUT_DIR, OUTPUT_DIR, TEMP_DIR]:
    directory.mkdir(exist_ok=True)

# Пути для результатов
IMAGES_DIR = OUTPUT_DIR / "images"
TEXT_DIR = OUTPUT_DIR / "text"
EXCEL_DIR = OUTPUT_DIR / "excel"

# Создаем папки, если они не существуют
# Проверяем, что это действительно папка, а не файл
def ensure_dir(path):
    """Создает папку, если она не существует или является файлом"""
    if path.exists():
        if path.is_file():
            # Если это файл, удаляем его и создаем папку
            try:
                path.unlink()
            except Exception:
                pass
        elif path.is_dir():
            # Уже папка, ничего не делаем
            return
    # Создаем папку
    path.mkdir(parents=True, exist_ok=True)

ensure_dir(IMAGES_DIR)
ensure_dir(TEXT_DIR)
ensure_dir(EXCEL_DIR)

# Автоматический поиск Poppler
POPPLER_BASE_PATH = Path(r"C:\Users\mecht\Desktop\Release-25.12.0-0")
POPPLER_BIN_PATH = None

def find_poppler_in_path():
    """Поиск Poppler в системном PATH"""
    import shutil
    pdftoppm_path = shutil.which("pdftoppm")
    if pdftoppm_path:
        poppler_dir = Path(pdftoppm_path).parent
        if (poppler_dir / "pdftoppm.exe").exists():
            return str(poppler_dir)
    return None

def find_poppler():
    """Автоматический поиск Poppler"""
    global POPPLER_BIN_PATH
    
    # ПЕРВЫМ ДЕЛОМ: Проверяем системный PATH (если Poppler установлен через установщик)
    path_result = find_poppler_in_path()
    if path_result:
        POPPLER_BIN_PATH = path_result
        print(f"[OK] Poppler найден в PATH: {POPPLER_BIN_PATH}")
        return POPPLER_BIN_PATH
    
    # Список путей для проверки
    paths_to_check = []
    
    # 1. Проверяем указанный путь
    if POPPLER_BASE_PATH.exists():
        paths_to_check.append(POPPLER_BASE_PATH)
        paths_to_check.append(POPPLER_BASE_PATH / "bin")
    
    # 2. Проверяем стандартные пути
    standard_paths = [
        Path(r"C:\poppler\bin"),
        Path(r"C:\Program Files\poppler\bin"),
        Path(r"C:\Program Files (x86)\poppler\bin"),
        Path(r"C:\Users\mecht\Desktop\poppler\bin"),
        Path(r"C:\Users\mecht\Desktop\poppler"),
    ]
    paths_to_check.extend(standard_paths)
    
    # 3. Ищем на рабочем столе все папки с "release" или "poppler"
    try:
        desktop = Path(r"C:\Users\mecht\Desktop")
        if desktop.exists():
            for item in desktop.iterdir():
                if item.is_dir():
                    name_lower = item.name.lower()
                    if "poppler" in name_lower or "release" in name_lower:
                        paths_to_check.append(item)
                        paths_to_check.append(item / "bin")
    except Exception:
        pass
    
    # Проверяем все пути
    for path in paths_to_check:
        if not path.exists():
            continue
            
        # Проверяем папку bin
        bin_path = path / "bin" if path.is_dir() else path.parent / "bin"
        if bin_path.exists():
            pdftoppm = bin_path / "pdftoppm.exe"
            if pdftoppm.exists() and pdftoppm.is_file():
                POPPLER_BIN_PATH = str(bin_path)
                print(f"[OK] Poppler найден: {POPPLER_BIN_PATH}")
                return POPPLER_BIN_PATH
        
        # Проверяем сам путь
        if path.is_dir():
            pdftoppm = path / "pdftoppm.exe"
            if pdftoppm.exists() and pdftoppm.is_file():
                POPPLER_BIN_PATH = str(path)
                print(f"[OK] Poppler найден: {POPPLER_BIN_PATH}")
                return POPPLER_BIN_PATH
    
    # Рекурсивный поиск в указанном пути
    if POPPLER_BASE_PATH.exists():
        try:
            for pdftoppm_file in POPPLER_BASE_PATH.rglob("pdftoppm.exe"):
                if pdftoppm_file.is_file():
                    POPPLER_BIN_PATH = str(pdftoppm_file.parent)
                    print(f"[OK] Poppler найден (рекурсивный поиск): {POPPLER_BIN_PATH}")
                    return POPPLER_BIN_PATH
        except Exception:
            pass
    
    # Проверяем стандартные пути
    standard_paths = [
        Path(r"C:\poppler\bin"),
        Path(r"C:\Program Files\poppler\bin"),
        Path(r"C:\Program Files (x86)\poppler\bin"),
    ]
    
    for path in standard_paths:
        if path.exists():
            pdftoppm = path / "pdftoppm.exe"
            if pdftoppm.exists():
                POPPLER_BIN_PATH = str(path)
                print(f"[OK] Poppler найден в стандартном пути: {POPPLER_BIN_PATH}")
                return POPPLER_BIN_PATH
    
    print("[WARNING] Poppler не найден! Убедитесь что он установлен по пути:")
    print(f"  {POPPLER_BASE_PATH}")
    return None

def verify_poppler_files():
    """Проверка наличия необходимых файлов Poppler"""
    if not POPPLER_BIN_PATH:
        return False
    
    required_files = ["pdftoppm.exe", "pdftocairo.exe"]
    poppler_path = Path(POPPLER_BIN_PATH)
    
    missing_files = []
    for file in required_files:
        if not (poppler_path / file).exists():
            missing_files.append(file)
    
    if missing_files:
        print(f"[WARNING] Отсутствуют файлы Poppler: {', '.join(missing_files)}")
        return False
    
    print("[OK] Все необходимые файлы Poppler найдены")
    return True

# Инициализация Poppler
POPPLER_BIN_PATH = find_poppler()
if POPPLER_BIN_PATH:
    verify_poppler_files()

# Настройки обработки PDF
PDF_SETTINGS = {
    'dpi': 300,  # Качество изображений (баланс качества/скорости)
    'poppler_path': POPPLER_BIN_PATH,  # Автоматически найденный путь
    'thread_count': 4,  # Количество потоков для обработки
    'first_page': None,  # Первая страница для обработки (None = все)
    'last_page': None,   # Последняя страница для обработки (None = все)
}

# Настройки обработки изображений
# ВАЖНО: по вашему запросу — НИКАКИХ фильтров, кроме перевода в ч/б.
# Все параметры ниже сейчас фактически НЕ используются в preprocess_image.
IMAGE_SETTINGS = {
    'brightness': 0,
    'contrast': 0,
    'saturation': 0,
    'highlights': 0,
    'shadows': 0,
    'sharpness': 0,
    'threshold_value': 0,
    'denoise_strength': 0,
    'sharpening': False,
    'clahe_clip_limit': 0,
    'clahe_tile_size': (8, 8),
}

# Настройки OCR — русский + английский, рукопись и печать
OCR_SETTINGS = {
    'lang': 'rus+eng',
    'psm': 6,    # Единый блок текста
    'oem': 3,    # LSTM
    'config': '--oem 3 --psm 6',
}

# Настройки оптимизации
# По умолчанию перерабатываем ВСЕ страницы заново (skip_processed = False),
# чтобы применять новые фильтры и не пропускать уже обработанные изображения.
OPTIMIZATION_SETTINGS = {
    'skip_processed': False,       # НЕ пропускать уже обработанные страницы
    'use_multithreading': True,    # Использовать многопоточность
    'max_workers': None,           # Максимум потоков (None = автоматически)
    'chunk_size': 10,              # Размер чанка для обработки
    'memory_limit_mb': 2048,       # Лимит памяти в МБ
}

# Вывод информации о конфигурации
print("\n" + "="*60)
print("КОНФИГУРАЦИЯ ПРОЕКТА")
print("="*60)
print(f"Входная папка: {INPUT_DIR}")
print(f"Выходная папка: {OUTPUT_DIR}")
print(f"Временная папка: {TEMP_DIR}")
print(f"Папка изображений: {IMAGES_DIR}")
print(f"Папка текста: {TEXT_DIR}")
print(f"DPI: {PDF_SETTINGS['dpi']}")
print(f"Потоков обработки: {PDF_SETTINGS['thread_count']}")
print(f"Многопоточность: {'Включена' if OPTIMIZATION_SETTINGS['use_multithreading'] else 'Выключена'}")
print("="*60 + "\n")
