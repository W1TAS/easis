"""
Анализатор устойчивых выражений (идиом).
Загружает базу идиом и находит их в тексте.
"""

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Optional, Set, Tuple


@dataclass
class Idiom:
    """Устойчивое выражение (идиома)."""
    expression: str
    meaning: str
    example: str = ""
    
    @property
    def words(self) -> List[str]:
        """Возвращает список слов в идиоме."""
        return re.findall(r'\b[a-zA-Z]+\b', self.expression.lower())
    
    @property
    def word_count(self) -> int:
        """Количество слов в идиоме."""
        return len(self.words)


@dataclass 
class IdiomMatch:
    """Найденная идиома в тексте."""
    idiom: Idiom
    position: int  # Позиция в тексте (номер символа)
    matched_text: str  # Фактический текст, который совпал
    context: str  # Контекст вокруг идиомы


class IdiomAnalyzer:
    """Анализатор устойчивых выражений."""
    
    DEFAULT_PATH = Path(__file__).parent.parent / "data" / "idioms" / "idioms.csv"
    
    def __init__(self, idioms_path: Optional[str] = None):
        """
        Инициализация анализатора.
        
        Args:
            idioms_path: Путь к CSV файлу с идиомами.
        """
        self._idioms: List[Idiom] = []
        self._idiom_index: Dict[str, List[Idiom]] = {}  # Индекс по первому слову
        self._words_in_idioms: Set[str] = set()  # Все слова, входящие в идиомы
        self._loaded = False
        self._path = Path(idioms_path) if idioms_path else self.DEFAULT_PATH
        
        self._load_idioms()
    
    def _load_idioms(self) -> bool:
        """
        Загружает идиомы из CSV файла.
        
        Returns:
            True если загрузка успешна.
        """
        if not self._path.exists():
            return False
        
        try:
            with open(self._path, 'r', encoding='utf-8') as f:
                # Попробуем определить разделитель
                sample = f.read(2048)
                f.seek(0)
                
                # Определяем разделитель
                if '\t' in sample:
                    delimiter = '\t'
                elif ';' in sample:
                    delimiter = ';'
                else:
                    delimiter = ','
                
                reader = csv.DictReader(f, delimiter=delimiter)
                
                # Нормализуем названия колонок
                for row in reader:
                    # Пробуем разные варианты названий колонок
                    expression = (
                        row.get('idiom') or 
                        row.get('Idiom') or 
                        row.get('idioms') or 
                        row.get('Idioms') or 
                        row.get('expression') or 
                        row.get('Expression') or
                        row.get('phrase') or
                        row.get('Phrase') or
                        ''
                    ).strip()
                    
                    meaning = (
                        row.get('meaning') or 
                        row.get('Meaning') or 
                        row.get('definition') or 
                        row.get('Definition') or
                        ''
                    ).strip()
                    
                    example = (
                        row.get('example') or 
                        row.get('Example') or 
                        row.get('sentence') or
                        row.get('Sentence') or
                        ''
                    ).strip()
                    
                    if expression:
                        idiom = Idiom(expression=expression, meaning=meaning, example=example)
                        self._idioms.append(idiom)
                        
                        # Индексируем по первому слову
                        words = idiom.words
                        if words:
                            first_word = words[0]
                            if first_word not in self._idiom_index:
                                self._idiom_index[first_word] = []
                            self._idiom_index[first_word].append(idiom)
                            
                            # Добавляем все слова в множество
                            self._words_in_idioms.update(words)
            
            self._loaded = len(self._idioms) > 0
            return self._loaded
            
        except Exception:
            return False
    
    @property
    def is_loaded(self) -> bool:
        """Загружена ли база идиом."""
        return self._loaded
    
    @property
    def idiom_count(self) -> int:
        """Количество загруженных идиом."""
        return len(self._idioms)
    
    @property
    def all_idioms(self) -> List[Idiom]:
        """Все загруженные идиомы."""
        return self._idioms.copy()
    
    def word_in_idiom(self, word: str) -> bool:
        """
        Проверяет, входит ли слово в какую-либо идиому.
        
        Args:
            word: Слово для проверки.
            
        Returns:
            True если слово входит хотя бы в одну идиому.
        """
        return word.lower() in self._words_in_idioms
    
    def get_idioms_with_word(self, word: str) -> List[Idiom]:
        """
        Возвращает все идиомы, содержащие данное слово.
        
        Args:
            word: Слово для поиска.
            
        Returns:
            Список идиом, содержащих слово.
        """
        word_lower = word.lower()
        result = []
        
        for idiom in self._idioms:
            if word_lower in idiom.words:
                result.append(idiom)
        
        return result
    
    def find_in_text(self, text: str, context_size: int = 50) -> List[IdiomMatch]:
        """
        Находит все идиомы в тексте.
        
        Args:
            text: Текст для анализа.
            context_size: Размер контекста вокруг найденной идиомы.
            
        Returns:
            Список найденных идиом с позициями.
        """
        if not self._loaded or not text:
            return []
        
        matches = []
        text_lower = text.lower()
        
        # Токенизируем текст с сохранением позиций
        tokens_with_pos = []
        for match in re.finditer(r'\b[a-zA-Z]+\b', text_lower):
            tokens_with_pos.append((match.group(), match.start(), match.end()))
        
        # Проходим по токенам и ищем идиомы
        i = 0
        while i < len(tokens_with_pos):
            token, start_pos, _ = tokens_with_pos[i]
            
            # Проверяем, есть ли идиомы, начинающиеся с этого слова
            if token in self._idiom_index:
                for idiom in self._idiom_index[token]:
                    idiom_words = idiom.words
                    idiom_len = len(idiom_words)
                    
                    # Проверяем, совпадают ли следующие слова
                    if i + idiom_len <= len(tokens_with_pos):
                        text_words = [tokens_with_pos[i + j][0] for j in range(idiom_len)]
                        
                        if text_words == idiom_words:
                            # Нашли совпадение
                            end_pos = tokens_with_pos[i + idiom_len - 1][2]
                            matched_text = text[start_pos:end_pos]
                            
                            # Извлекаем контекст
                            ctx_start = max(0, start_pos - context_size)
                            ctx_end = min(len(text), end_pos + context_size)
                            context = text[ctx_start:ctx_end]
                            
                            # Добавляем многоточия если обрезали
                            if ctx_start > 0:
                                context = "..." + context
                            if ctx_end < len(text):
                                context = context + "..."
                            
                            matches.append(IdiomMatch(
                                idiom=idiom,
                                position=start_pos,
                                matched_text=matched_text,
                                context=context
                            ))
            i += 1
        
        # Сортируем по позиции
        matches.sort(key=lambda m: m.position)
        
        return matches
    
    def get_statistics(self, text: str) -> Dict:
        """
        Возвращает статистику по идиомам в тексте.
        
        Args:
            text: Текст для анализа.
            
        Returns:
            Словарь со статистикой.
        """
        matches = self.find_in_text(text)
        unique_idioms = set(m.idiom.expression for m in matches)
        
        return {
            "total_matches": len(matches),
            "unique_idioms": len(unique_idioms),
            "idioms_in_db": self.idiom_count,
            "matches": matches
        }
    
    def search_idioms(self, query: str) -> List[Idiom]:
        """
        Ищет идиомы по запросу (в выражении или значении).
        
        Args:
            query: Поисковый запрос.
            
        Returns:
            Список подходящих идиом.
        """
        query_lower = query.lower()
        result = []
        
        for idiom in self._idioms:
            if (query_lower in idiom.expression.lower() or 
                query_lower in idiom.meaning.lower()):
                result.append(idiom)
        
        return result
