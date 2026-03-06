"""
Токенизатор текста.
Использует NLTK для разбиения текста на токены (слова).
"""

import re
from typing import List
import nltk
from nltk.tokenize import word_tokenize


class Tokenizer:
    """Класс для токенизации текста."""
    
    def __init__(self):
        """Инициализация токенизатора."""
        self._ensure_nltk_data()
    
    def _ensure_nltk_data(self):
        """Загружает необходимые данные NLTK."""
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt', quiet=True)
        
        try:
            nltk.data.find('tokenizers/punkt_tab')
        except LookupError:
            nltk.download('punkt_tab', quiet=True)
    
    def tokenize(self, text: str) -> List[str]:
        """
        Разбивает текст на токены (слова).
        
        Args:
            text: Входной текст.
            
        Returns:
            Список токенов.
        """
        if not text:
            return []
        
        tokens = word_tokenize(text.lower())
        
        words = [token for token in tokens if token.isalpha()]
        
        return words
    
    def tokenize_sentences(self, text: str) -> List[str]:
        """
        Разбивает текст на предложения.
        
        Args:
            text: Входной текст.
            
        Returns:
            Список предложений.
        """
        if not text:
            return []
        
        from nltk.tokenize import sent_tokenize
        return sent_tokenize(text)
    
    def get_word_count(self, text: str) -> int:
        """
        Возвращает количество слов в тексте.
        
        Args:
            text: Входной текст.
            
        Returns:
            Количество слов.
        """
        return len(self.tokenize(text))
