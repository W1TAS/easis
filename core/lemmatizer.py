"""
Лемматизатор текста.
Использует NLTK WordNetLemmatizer для приведения слов к начальной форме.
"""

from typing import List, Tuple
import nltk
from nltk.stem import WordNetLemmatizer
from nltk.corpus import wordnet


class Lemmatizer:
    """Класс для лемматизации слов."""
    
    def __init__(self):
        """Инициализация лемматизатора."""
        self._ensure_nltk_data()
        self._lemmatizer = WordNetLemmatizer()
    
    def _ensure_nltk_data(self):
        """Загружает необходимые данные NLTK."""
        resources = [
            ('corpora/wordnet', 'wordnet'),
            ('taggers/averaged_perceptron_tagger', 'averaged_perceptron_tagger'),
            ('taggers/averaged_perceptron_tagger_eng', 'averaged_perceptron_tagger_eng'),
            ('corpora/omw-1.4', 'omw-1.4'),
        ]
        
        for resource_path, resource_name in resources:
            try:
                nltk.data.find(resource_path)
            except LookupError:
                nltk.download(resource_name, quiet=True)
    
    def _get_wordnet_pos(self, treebank_tag: str) -> str:
        """
        Преобразует тег Penn Treebank в тег WordNet.
        
        Args:
            treebank_tag: Тег Penn Treebank (NN, VB, JJ, RB).
            
        Returns:
            Тег WordNet.
        """
        if treebank_tag.startswith('J'):
            return wordnet.ADJ
        elif treebank_tag.startswith('V'):
            return wordnet.VERB
        elif treebank_tag.startswith('N'):
            return wordnet.NOUN
        elif treebank_tag.startswith('R'):
            return wordnet.ADV
        else:
            return wordnet.NOUN  # По умолчанию - существительное
    
    def lemmatize(self, word: str, pos: str = None) -> str:
        """
        Приводит слово к начальной форме (лемме).
        
        Args:
            word: Слово для лемматизации.
            pos: Часть речи (опционально).
            
        Returns:
            Лемма слова.
        """
        if not word:
            return word
        
        word_lower = word.lower()
        
        if pos:
            return self._lemmatizer.lemmatize(word_lower, pos)
        
        lemmas = []
        for pos_tag in [wordnet.VERB, wordnet.NOUN, wordnet.ADJ, wordnet.ADV]:
            lemma = self._lemmatizer.lemmatize(word_lower, pos_tag)
            lemmas.append(lemma)
        
        return min(lemmas, key=len)
    
    def lemmatize_with_pos(self, words: List[str]) -> List[Tuple[str, str, str]]:
        """
        Лемматизирует список слов с определением части речи.
        
        Args:
            words: Список слов.
            
        Returns:
            Список кортежей (слово, лемма, часть_речи).
        """
        if not words:
            return []
        
        pos_tags = nltk.pos_tag(words)
        
        result = []
        for word, pos_tag in pos_tags:
            wordnet_pos = self._get_wordnet_pos(pos_tag)
            lemma = self._lemmatizer.lemmatize(word.lower(), wordnet_pos)
            result.append((word, lemma, pos_tag))
        
        return result
    
    def lemmatize_list(self, words: List[str]) -> List[str]:
        """
        Лемматизирует список слов.
        
        Args:
            words: Список слов.
            
        Returns:
            Список лемм.
        """
        return [self.lemmatize(word) for word in words]
