"""
Анализатор частот слов.
Подсчитывает частоту встречаемости словоформ и лемм.
"""

from typing import Dict, List, Tuple
from collections import Counter

from core.tokenizer import Tokenizer
from core.lemmatizer import Lemmatizer


class FrequencyAnalyzer:
    """Класс для частотного анализа текста."""
    
    def __init__(self):
        """Инициализация анализатора."""
        self._tokenizer = Tokenizer()
        self._lemmatizer = Lemmatizer()
    
    def analyze(self, text: str) -> List[Dict]:
        """
        Выполняет полный анализ текста.
        
        Args:
            text: Входной текст.
            
        Returns:
            Список словарей с информацией о словоформах:
            [{"word_form": str, "lemma": str, "frequency": int, "morphology": str}, ...]
        """
        if not text:
            return []
        
        tokens = self._tokenizer.tokenize(text)
        
        if not tokens:
            return []
        
        lemmatized = self._lemmatizer.lemmatize_with_pos(tokens)
        
        frequency_map: Dict[Tuple[str, str], Dict] = {}
        
        for word, lemma, pos_tag in lemmatized:
            key = (word.lower(), lemma)
            
            if key not in frequency_map:
                frequency_map[key] = {
                    "word_form": word.lower(),
                    "lemma": lemma,
                    "frequency": 0,
                    "morphology": pos_tag
                }
            
            frequency_map[key]["frequency"] += 1
        
        result = sorted(frequency_map.values(), key=lambda x: x["word_form"])
        
        return result
    
    def get_word_frequencies(self, text: str) -> Dict[str, int]:
        """
        Возвращает частоты словоформ.
        
        Args:
            text: Входной текст.
            
        Returns:
            Словарь {словоформа: частота}.
        """
        tokens = self._tokenizer.tokenize(text)
        return dict(Counter(tokens))
    
    def get_lemma_frequencies(self, text: str) -> Dict[str, int]:
        """
        Возвращает частоты лемм.
        
        Args:
            text: Входной текст.
            
        Returns:
            Словарь {лемма: частота}.
        """
        tokens = self._tokenizer.tokenize(text)
        lemmas = self._lemmatizer.lemmatize_list(tokens)
        return dict(Counter(lemmas))
    
    def get_statistics(self, text: str) -> Dict:
        """
        Возвращает статистику по тексту.
        
        Args:
            text: Входной текст.
            
        Returns:
            Словарь со статистикой.
        """
        tokens = self._tokenizer.tokenize(text)
        lemmas = self._lemmatizer.lemmatize_list(tokens)
        
        return {
            "total_words": len(tokens),
            "unique_words": len(set(tokens)),
            "unique_lemmas": len(set(lemmas)),
        }
