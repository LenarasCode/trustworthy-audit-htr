"""
Веб-приложение: PDF → считывание текста (как сканер) → Excel.
Рукопись и печать → печатный текст, таблицы как на страницах.
"""
import logging
import uuid
from pathlib import Path

from flask import Flask, render_template, request, jsonify, send_file
from pdf2image import convert_from_path
from werkzeug.utils import secure_filename
from PIL import Image

from config import PDF_SETTINGS, TEMP_DIR, EXCEL_DIR, IMAGE_SETTINGS, OCR_SETTINGS
from utils.image_processor import ImageProcessor
from services.excel_export import text_to_excel

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB
app.config["SECRET_KEY"] = "pdf-processor-secret"

UPLOAD_FOLDER = TEMP_DIR / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def align_columns(rows: list[list[str]]) -> list[list[str]]:
    """Выравнивает число колонок во всех строках."""
    if not rows:
        return []
    max_cols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < max_cols:
            r.append("")
    return rows


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/process", methods=["POST"])
def process_document():
    """PDF → изображения → предобработка → Tesseract OCR → Excel."""
    if "file" not in request.files:
        return jsonify({"success": False, "error": "Файл не выбран"}), 400

    file = request.files["file"]
    if not file or file.filename == "":
        return jsonify({"success": False, "error": "Файл не выбран"}), 400

    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ("pdf", "png", "jpg", "jpeg"):
        return jsonify({"success": False, "error": "Разрешены только PDF, PNG, JPG"}), 400

    try:
        processor = ImageProcessor(
            poppler_path=PDF_SETTINGS.get("poppler_path"),
            image_settings=IMAGE_SETTINGS,
            ocr_settings=OCR_SETTINGS,
        )

        unique = str(uuid.uuid4())[:8]
        orig_name = (file.filename or "document").strip()
        filename = secure_filename(orig_name) or f"document_{unique}.{ext}"
        save_path = UPLOAD_FOLDER / f"{unique}_{filename}"
        file.save(str(save_path))

        # PDF → изображения
        poppler_path = PDF_SETTINGS.get("poppler_path")
        kwargs = {"dpi": 300, "fmt": "jpeg"}
        if poppler_path:
            kwargs["poppler_path"] = poppler_path

        if ext == "pdf":
            images = convert_from_path(str(save_path), **kwargs)
        else:
            images = [Image.open(save_path).convert("RGB")]

        all_table_rows = []
        full_text_parts = []
        for i, pil_img in enumerate(images):
            page_num = i + 1
            logger.info(f"Страница {page_num}/{len(images)}: левая и правая части...")

            # Предобработка: делает текст чётким и читабельным (осветление/затемнение, контраст)
            processed = processor.preprocess_image(pil_img)
            left_half, right_half = processor.split_page(processed)

            # Рукопись → печатный текст, структура как на странице
            left_rows = processor.perform_ocr_to_table(left_half)
            right_rows = processor.perform_ocr_to_table(right_half)

            page_rows = []
            max_lines = max(len(left_rows) if left_rows else 0, len(right_rows) if right_rows else 0)
            for j in range(max_lines):
                left_cells = left_rows[j] if left_rows and j < len(left_rows) else []
                right_cells = right_rows[j] if right_rows and j < len(right_rows) else []
                page_rows.append(left_cells + right_cells)

            if page_rows:
                all_table_rows.extend(page_rows)
                for r in page_rows:
                    full_text_parts.append(" | ".join(str(c).strip() for c in r if str(c).strip()))
                if i < len(images) - 1:
                    all_table_rows.append([f"─── Страница {page_num} ───"])

        try:
            save_path.unlink(missing_ok=True)
        except Exception:
            pass

        table_data = [r for r in all_table_rows if any(str(c).strip() for c in r)]
        if not table_data:
            return jsonify({"success": False, "error": "Не удалось распознать текст"}), 400

        table_data = align_columns(table_data)
        full_text = "\n".join(full_text_parts) if full_text_parts else ""
        excel_bytes = text_to_excel(table_data, sheet_name="Распознанные данные")

        excel_name = f"{Path(filename).stem}_result.xlsx"
        excel_path = EXCEL_DIR / excel_name
        excel_path.parent.mkdir(parents=True, exist_ok=True)
        with open(excel_path, "wb") as f:
            f.write(excel_bytes)

        return jsonify({
            "success": True,
            "text_preview": full_text[:500] + "..." if len(full_text) > 500 else full_text,
            "excel_filename": excel_name,
            "rows_count": len(table_data),
        })

    except Exception as e:
        logger.exception("Ошибка обработки")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/download/<filename>")
def download_excel(filename):
    filename = secure_filename(filename)
    path = EXCEL_DIR / filename
    if not path.exists():
        return jsonify({"error": "Файл не найден"}), 404
    return send_file(
        path,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def main():
    import webbrowser
    from threading import Timer
    Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(host="0.0.0.0", port=5000, debug=False)


if __name__ == "__main__":
    main()
