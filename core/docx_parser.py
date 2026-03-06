"""
Парсер документов DOC/DOCX.
Использует библиотеку python-docx для извлечения текста.
"""

from pathlib import Path
from typing import Optional
from docx import Document


class DocxParser:
    """Класс для парсинга документов DOC/DOCX."""
    
    SUPPORTED_EXTENSIONS = {'.doc', '.docx'}
    
    def __init__(self):
        """Инициализация парсера."""
        self._last_error: Optional[str] = None
    
    @property
    def last_error(self) -> Optional[str]:
        """Возвращает последнюю ошибку."""
        return self._last_error
    
    def is_supported(self, file_path: str) -> bool:
        """
        Проверяет, поддерживается ли формат файла.
        
        Args:
            file_path: Путь к файлу.
            
        Returns:
            True, если формат поддерживается.
        """
        path = Path(file_path)
        return path.suffix.lower() in self.SUPPORTED_EXTENSIONS
    
    def parse(self, file_path: str) -> Optional[str]:
        """
        Извлекает текст из документа DOC/DOCX.
        
        Args:
            file_path: Путь к файлу документа.
            
        Returns:
            Извлечённый текст или None в случае ошибки.
        """
        self._last_error = None
        path = Path(file_path)
        
        if not path.exists():
            self._last_error = f"Файл не найден: {file_path}"
            return None
        
        if not self.is_supported(file_path):
            self._last_error = f"Неподдерживаемый формат файла: {path.suffix}"
            return None
        
        try:
            document = Document(file_path)
            
            paragraphs = []
            for paragraph in document.paragraphs:
                text = paragraph.text.strip()
                if text:
                    paragraphs.append(text)
            
            for table in document.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text = cell.text.strip()
                        if text:
                            paragraphs.append(text)
            
            return '\n'.join(paragraphs)
            
        except Exception as e:
            self._last_error = f"Ошибка при чтении файла: {str(e)}"
            return None
    
    def get_metadata(self, file_path: str) -> Optional[dict]:
        """
        Извлекает метаданные документа.
        
        Args:
            file_path: Путь к файлу документа.
            
        Returns:
            Словарь с метаданными или None в случае ошибки.
        """
        self._last_error = None
        
        try:
            document = Document(file_path)
            core_props = document.core_properties
            
            return {
                'author': core_props.author or '',
                'title': core_props.title or '',
                'subject': core_props.subject or '',
                'created': str(core_props.created) if core_props.created else '',
                'modified': str(core_props.modified) if core_props.modified else '',
            }
            
        except Exception as e:
            self._last_error = f"Ошибка при чтении метаданных: {str(e)}"
            return None
