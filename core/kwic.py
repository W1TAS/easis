"""
KWIC (Key Word In Context) анализатор.
Извлекает контексты употребления слова в тексте.
"""

import re
from typing import List, Tuple
from dataclasses import dataclass


@dataclass
class KWICResult:
    """Результат KWIC — слово в контексте."""
    
    left_context: str
    keyword: str
    right_context: str
    position: int
    
    def __str__(self) -> str:
        return f"...{self.left_context} [{self.keyword}] {self.right_context}..."


class KWICAnalyzer:
    """Анализатор KWIC (Key Word In Context)."""
    
    def __init__(self, context_size: int = 5):
        """
        Инициализация анализатора.
        
        Args:
            context_size: Количество слов контекста с каждой стороны.
        """
        self._context_size = context_size
    
    @property
    def context_size(self) -> int:
        """Возвращает размер контекста."""
        return self._context_size
    
    @context_size.setter
    def context_size(self, value: int):
        """Устанавливает размер контекста."""
        self._context_size = max(1, value)
    
    def find_contexts(self, text: str, word: str, case_sensitive: bool = False) -> List[KWICResult]:
        """
        Находит все контексты употребления слова в тексте.
        
        Args:
            text: Исходный текст.
            word: Искомое слово.
            case_sensitive: Учитывать регистр.
            
        Returns:
            Список результатов KWICResult.
        """
        if not text or not word:
            return []
        
        words = self._tokenize_with_positions(text)
        
        if not words:
            return []
        
        results = []
        search_word = word if case_sensitive else word.lower()
        
        for i, (token, pos) in enumerate(words):
            compare_token = token if case_sensitive else token.lower()
            
            if compare_token == search_word:
                left_start = max(0, i - self._context_size)
                right_end = min(len(words), i + self._context_size + 1)
                
                left_tokens = [w for w, _ in words[left_start:i]]
                right_tokens = [w for w, _ in words[i + 1:right_end]]
                
                left_context = " ".join(left_tokens)
                right_context = " ".join(right_tokens)
                
                results.append(KWICResult(
                    left_context=left_context,
                    keyword=token,
                    right_context=right_context,
                    position=pos
                ))
        
        return results
    
    def find_contexts_by_lemma(self, text: str, word: str, lemmatizer) -> List[KWICResult]:
        """
        Находит контексты по лемме (включая все словоформы).
        
        Args:
            text: Исходный текст.
            word: Искомое слово (будет лемматизировано).
            lemmatizer: Экземпляр Lemmatizer.
            
        Returns:
            Список результатов KWICResult.
        """
        if not text or not word:
            return []
        
        target_lemma = lemmatizer.lemmatize(word.lower())
        words = self._tokenize_with_positions(text)
        
        if not words:
            return []
        
        results = []
        
        for i, (token, pos) in enumerate(words):
            token_lemma = lemmatizer.lemmatize(token.lower())
            
            if token_lemma == target_lemma:
                left_start = max(0, i - self._context_size)
                right_end = min(len(words), i + self._context_size + 1)
                
                left_tokens = [w for w, _ in words[left_start:i]]
                right_tokens = [w for w, _ in words[i + 1:right_end]]
                
                left_context = " ".join(left_tokens)
                right_context = " ".join(right_tokens)
                
                results.append(KWICResult(
                    left_context=left_context,
                    keyword=token,
                    right_context=right_context,
                    position=pos
                ))
        
        return results
    
    def _tokenize_with_positions(self, text: str) -> List[Tuple[str, int]]:
        """
        Токенизирует текст с сохранением позиций.
        
        Args:
            text: Входной текст.
            
        Returns:
            Список кортежей (токен, позиция).
        """
        pattern = r'\b\w+\b'
        matches = re.finditer(pattern, text)
        return [(m.group(), m.start()) for m in matches]
    
    def format_concordance(self, results: List[KWICResult], width: int = 40) -> str:
        """
        Форматирует результаты в виде конкорданса.
        
        Args:
            results: Список результатов KWIC.
            width: Ширина контекста в символах.
            
        Returns:
            Отформатированная строка.
        """
        if not results:
            return "Контексты не найдены."
        
        lines = []
        
        for r in results:
            left = r.left_context.rjust(width)[-width:]
            right = r.right_context.ljust(width)[:width]
            lines.append(f"{left} [{r.keyword}] {right}")
        
        return "\n".join(lines)
