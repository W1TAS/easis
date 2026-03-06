"""
NLP Processor — тонкая обёртка над модулями первой лабораторной.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core.tokenizer import Tokenizer
from core.lemmatizer import Lemmatizer
from core.frequency import FrequencyAnalyzer
from core.kwic import KWICAnalyzer
from core.idiom_analyzer import IdiomAnalyzer

# Инициализируем один раз при импорте
tokenizer = Tokenizer()
lemmatizer = Lemmatizer()
freq_analyzer = FrequencyAnalyzer()
kwic_analyzer = KWICAnalyzer()
idiom_analyzer = IdiomAnalyzer(str(ROOT / "data" / "idioms" / "idioms.csv"))


def analyze_text(text):
    """Возвращает список {word_form, lemma, pos, frequency}."""
    entries = freq_analyzer.analyze(text)
    return [
        {"word_form": e["word_form"], "lemma": e["lemma"],
         "pos": e.get("morphology", ""), "frequency": e["frequency"]}
        for e in entries
    ]


def get_statistics(text):
    """Статистика текста: слова, леммы, предложения."""
    tokens = tokenizer.tokenize(text)
    lemmas = lemmatizer.lemmatize_list(tokens)
    sentences = [s for s in re.split(r'[.!?]+', text) if s.strip()]
    n_sent = max(len(sentences), 1)
    return {
        "total_words": len(tokens),
        "unique_words": len(set(tokens)),
        "unique_lemmas": len(set(lemmas)),
        "total_sentences": n_sent,
        "avg_sentence_length": round(len(tokens) / n_sent, 1),
    }


def kwic_search(text, keyword, context_size=5, use_lemma=False):
    """KWIC поиск, возвращает список {left, keyword, right, position, sentence}."""
    kwic_analyzer.context_size = context_size
    if use_lemma:
        results = kwic_analyzer.find_contexts_by_lemma(text, keyword, lemmatizer)
    else:
        results = kwic_analyzer.find_contexts(text, keyword, case_sensitive=False)

    output = []
    for r in results:
        start = max(0, r.position - 150)
        end = min(len(text), r.position + 150)
        sentence = ("..." if start > 0 else "") + text[start:end].strip() + ("..." if end < len(text) else "")
        output.append({
            "left": r.left_context, "keyword": r.keyword,
            "right": r.right_context, "position": r.position, "sentence": sentence,
        })
    return output


def find_idioms_in_text(text):
    """Поиск идиом из CSV-датасета в тексте."""
    return [
        {"expression": m.idiom.expression, "meaning": m.idiom.meaning,
         "matched_text": m.matched_text, "context": m.context, "position": m.position}
        for m in idiom_analyzer.find_in_text(text)
    ]


def get_idioms_list():
    return [{"expression": i.expression, "meaning": i.meaning, "example": i.example}
            for i in idiom_analyzer.all_idioms]


def search_idioms(query):
    return [{"expression": i.expression, "meaning": i.meaning, "example": i.example}
            for i in idiom_analyzer.search_idioms(query)]
