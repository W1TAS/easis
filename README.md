# Corpus Manager — English Music Corpus
## Лабораторная работа №2, Вариант 21

Web-приложение корпусного менеджера для английского музыкального корпуса текстов.

### Стек
- **Backend**: Flask + SQLite (sqlite3)
- **NLP**: NLTK (WordNetLemmatizer, pos_tag, word_tokenize) — модули из Лаб. №1
- **Идиомы**: CSV-датасет через IdiomAnalyzer из Лаб. №1
- **Frontend**: Bootstrap 5

### Установка и запуск

```bash
# 1. Установить зависимости
pip install flask nltk python-docx

# 2. Скачать данные NLTK (один раз)
python3 -c "import nltk; nltk.download('wordnet'); nltk.download('averaged_perceptron_tagger_eng'); nltk.download('punkt_tab'); nltk.download('omw-1.4')"

# 3. Запустить
python run.py

# 4. Открыть в браузере
http://localhost:5000
```

### Структура NLP (модули первой лабы)

```
core/
├── tokenizer.py      — NLTK word_tokenize
├── lemmatizer.py     — NLTK WordNetLemmatizer + pos_tag
├── frequency.py      — FrequencyAnalyzer (токены → частоты)
├── kwic.py           — KWICAnalyzer (конкордансные списки)
└── idiom_analyzer.py — IdiomAnalyzer (загрузка CSV, поиск в тексте)
```

### Датасет идиом

```
data/idioms/idioms.csv   ← CSV с колонками: idiom, meaning, example
```
Формат: `idiom,meaning,example` (поддерживаются разделители `,` `;` `\t`).
Можно заменить своим датасетом — IdiomAnalyzer автоматически определит разделитель.

### Функциональность

| Функция | Описание |
|---|---|
| Загрузка текстов | TXT, DOCX или прямой ввод |
| Словарь | Словоформы, леммы (NLTK), POS-теги, частота |
| KWIC | Конкордансные списки по слову или лемме, экспорт CSV |
| Частотный анализ | По тексту или всему корпусу, фильтр по POS |
| Идиомы | Поиск по CSV-датасету + сканирование текста |
| Экспорт | CSV и JSON для каждого текста |
| Редактирование | POS-теги вручную, заголовок текста |

### Структура БД (SQLite)

```
texts        — тексты корпуса (метаданные + контент)
words        — словарь: word_form, lemma, pos, frequency
corpus_stats — агрегированная статистика по корпусу
```
