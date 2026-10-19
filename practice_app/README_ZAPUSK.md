# Приложение с практики: PDF → текст → Excel (локальный сайт)

Исходный проект практики (Flask-сайт). Он берёт PDF или картинку, режет страницу на левую и правую половины,
улучшает контраст и распознаёт текст через Tesseract, затем сохраняет результат в Excel.
Это **исходная система, с которой сравнивается наш подход**: Tesseract плохо читает рукопись
(на наших 27 фрагментах ошибка символов 1,48, см. главный README).

В папку не включены: виртуальное окружение `.venv`, исходный PDF журнала, страницы-картинки и результаты распознавания.

## Что нужно установить (Windows)

1. Python 3.10+ (python.org), при установке отметьте «Add Python to PATH».
2. Tesseract OCR с русским языком (установщик UB Mannheim; при установке отметьте Russian) и добавьте его в PATH.
3. Poppler для Windows (нужен для PDF): распакуйте, например, в `D:\poppler`, и добавьте `D:\poppler\...\bin` в PATH.
   Для картинок PNG/JPG Poppler не нужен.

## Запуск

```powershell
cd practice_app
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python web_app.py
```

Или двойным щелчком по `START_WEB.bat` (он сам подхватит `.venv`, если она есть).
Сайт откроется на http://127.0.0.1:5000. Перетащите на страницу PDF или картинку, дождитесь обработки и скачайте Excel.

## Что показать на демо

- Загрузите любой фрагмент из `../dataset/images/` (например `crop21.jpg`) и покажите, что Tesseract выдаёт набор символов вместо текста.
- Затем запустите наш построчный подход: из корня репозитория `python demo/demo_trocr_lines.py dataset/images/crop21.jpg`.

## Если что-то не запускается

- «Unable to get page count. Is poppler installed and in PATH?»: Poppler не найден, добавьте его `bin` в PATH.
- `TesseractNotFoundError`: Tesseract не установлен или не в PATH.
- В `config.py` и `quick_start.py` остались пути с вашего компьютера (`C:\Users\mecht\Desktop\...`). Они нужны только как запасной поиск Poppler, на других компьютерах просто не сработают, и программа будет искать Poppler в PATH.
