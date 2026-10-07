"""
Экспорт распознанного текста в Excel.
"""
import io
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def text_to_excel(
    table_data: list[list[str]],
    sheet_name: str = "Данные",
    output_path: Optional[Path] = None,
) -> bytes:
    """
    Конвертирует табличные данные в Excel (xlsx).

    Args:
        table_data: список строк, каждая строка — список ячеек
        sheet_name: имя листа
        output_path: путь для сохранения (опционально)

    Returns:
        Байты xlsx-файла
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise ImportError("Установите openpyxl: pip install openpyxl")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]  # Excel ограничение 31 символ

    # Стили — деловой вид
    header_font = Font(bold=True, size=11)
    cell_alignment = Alignment(wrap_text=True, vertical="top")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for row_idx, row in enumerate(table_data, 1):
        for col_idx, value in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = cell_alignment
            cell.border = thin_border
            if row_idx == 1:
                cell.font = header_font

    # Автоширина столбцов
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        max_length = 0
        for row in ws[col_letter]:
            try:
                max_length = max(max_length, len(str(row.value or "")))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_length + 2, 50)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    data = buffer.getvalue()

    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(data)

    return data
