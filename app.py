import os, io, csv, json, re
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, abort

import sys
sys.path.insert(0, str(Path(__file__).parent))

from nlp.processor import (analyze_text, get_statistics, kwic_search,
                            find_idioms_in_text, get_idioms_list, search_idioms,
                            idiom_analyzer)
from models.database import (init_db, save_text, get_all_texts, get_text,
                              delete_text, get_words_for_text,
                              get_corpus_word_frequencies, get_corpus_stats,
                              update_word_morphology, get_db, search_corpus)

app = Flask(__name__)
app.secret_key = 'corpus-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

UPLOAD_FOLDER = Path(__file__).parent / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

# Инициализируем БД при старте приложения (работает и с flask run, и с python app.py)
with app.app_context():
    init_db()


def extract_text(filepath, ext):
    if ext == 'txt':
        for enc in ('utf-8', 'utf-16', 'latin-1'):
            try:
                return open(filepath, encoding=enc).read()
            except Exception:
                pass
    elif ext in ('docx', 'doc'):
        try:
            from docx import Document
            doc = Document(filepath)
            return '\n'.join(p.text.strip() for p in doc.paragraphs if p.text.strip())
        except Exception:
            pass
    return ""


@app.route('/')
def index():
    return render_template('index.html',
        stats=get_corpus_stats(),
        texts=get_all_texts(),
        top_words=get_corpus_word_frequencies(15),
        idiom_count=idiom_analyzer.idiom_count)


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        text_input = request.form.get('text_content', '').strip()
        file = request.files.get('file')
        content, filename = '', ''

        if file and file.filename:
            ext = file.filename.rsplit('.', 1)[-1].lower()
            if ext not in ('txt', 'docx', 'doc'):
                flash('Unsupported format. Use TXT or DOCX.', 'danger')
                return redirect(url_for('upload'))
            filename = file.filename
            path = UPLOAD_FOLDER / filename
            file.save(str(path))
            content = extract_text(str(path), ext)
            if not title:
                title = Path(filename).stem.replace('_', ' ').replace('-', ' ').title()
        elif text_input:
            content, filename = text_input, 'manual'
            if not title:
                title = f"Text {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        if not content:
            flash('No content found.', 'warning')
            return redirect(url_for('upload'))

        stats = get_statistics(content)
        words = analyze_text(content)
        text_id = save_text(title, content, filename, stats, words)
        flash(f'"{title}" added — {stats["total_words"]} words, {stats["unique_lemmas"]} lemmas.', 'success')
        return redirect(url_for('text_view', text_id=text_id))

    return render_template('upload.html')


@app.route('/text/<int:text_id>')
def text_view(text_id):
    text = get_text(text_id)
    if not text: abort(404)
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'word_form')
    order = request.args.get('order', 'asc')
    words = get_words_for_text(text_id, search, sort, order)
    return render_template('text_view.html', text=text, words=words,
                           search=search, sort=sort, order=order)


@app.route('/text/<int:text_id>/delete', methods=['POST'])
def text_delete(text_id):
    t = get_text(text_id)
    if t:
        delete_text(text_id)
        flash(f'"{t["title"]}" deleted.', 'info')
    return redirect(url_for('index'))


@app.route('/text/<int:text_id>/edit', methods=['GET', 'POST'])
def text_edit(text_id):
    text = get_text(text_id)
    if not text: abort(404)
    if request.method == 'POST':
        new_title = request.form.get('title', '').strip()
        if new_title:
            with get_db() as conn:
                conn.execute("UPDATE texts SET title=?, updated_at=? WHERE id=?",
                             (new_title, datetime.now().isoformat(), text_id))
                conn.commit()
            flash('Title updated.', 'success')
        return redirect(url_for('text_view', text_id=text_id))
    return render_template('text_edit.html', text=text)


@app.route('/text/<int:text_id>/export/<fmt>')
def export(text_id, fmt):
    text = get_text(text_id)
    if not text: abort(404)
    words = get_words_for_text(text_id)
    name = text['title'].replace(' ', '_')

    if fmt == 'csv':
        out = io.StringIO()
        csv.writer(out).writerows([['Word Form', 'Lemma', 'POS', 'Frequency']] +
                                   [[w['word_form'], w['lemma'], w['pos'], w['frequency']] for w in words])
        return send_file(io.BytesIO(out.getvalue().encode()),
                         mimetype='text/csv', as_attachment=True, download_name=f"{name}_words.csv")
    elif fmt == 'json':
        data = {"title": text['title'], "created_at": text['created_at'],
                "statistics": {k: text[k] for k in ('total_words','unique_words','unique_lemmas','total_sentences')},
                "words": words}
        return send_file(io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode()),
                         mimetype='application/json', as_attachment=True, download_name=f"{name}_dict.json")
    abort(404)


@app.route('/kwic', methods=['GET', 'POST'])
def kwic():
    texts = get_all_texts()
    results, keyword, text_id_sel, searched = [], '', '', False
    context_size, use_lemma = 5, False

    if request.method == 'POST':
        keyword = request.form.get('keyword', '').strip()
        text_id_sel = request.form.get('text_id', 'all')
        context_size = int(request.form.get('context_size', 5))
        use_lemma = bool(request.form.get('use_lemma'))
        searched = True

        pool = [get_text(int(text_id_sel))] if text_id_sel != 'all' else texts
        for t in [x for x in pool if x]:
            for r in kwic_search(t['content'], keyword, context_size, use_lemma):
                r.update({'text_title': t['title'], 'text_id': t['id']})
                results.append(r)

    return render_template('kwic.html', texts=texts, results=results, keyword=keyword,
                           text_id_sel=text_id_sel, context_size=context_size,
                           use_lemma=use_lemma, searched=searched)


@app.route('/frequency')
def frequency():
    texts = get_all_texts()
    text_id_sel = request.args.get('text_id', '')
    limit = int(request.args.get('limit', 50))
    pos_filter = request.args.get('pos', '')
    selected_text, words = None, []

    if text_id_sel:
        selected_text = get_text(int(text_id_sel))
        if selected_text:
            words = get_words_for_text(int(text_id_sel), sort='frequency', order='desc')
    else:
        words = get_corpus_word_frequencies(limit)

    if pos_filter:
        words = [w for w in words if w.get('pos', '') == pos_filter]

    all_pos = sorted(set(w.get('pos', '') for w in words if w.get('pos')))
    return render_template('frequency.html', texts=texts, words=words[:limit],
                           text_id_sel=text_id_sel, selected_text=selected_text,
                           limit=limit, pos_filter=pos_filter, all_pos=all_pos)


@app.route('/idioms')
def idioms():
    search = request.args.get('search', '')
    text_id_sel = request.args.get('text_id', '')
    idiom_list = search_idioms(search) if search else get_idioms_list()
    results, searched_text = [], None

    if text_id_sel:
        t = get_text(int(text_id_sel))
        if t:
            searched_text = t
            results = find_idioms_in_text(t['content'])

    return render_template('idioms.html', idioms=idiom_list, results=results,
                           search=search, texts=get_all_texts(),
                           text_id_sel=text_id_sel, searched_text=searched_text,
                           idiom_count=idiom_analyzer.idiom_count,
                           loaded=idiom_analyzer.is_loaded)


@app.route('/word/<int:word_id>/edit', methods=['POST'])
def word_edit(word_id):
    update_word_morphology(word_id, request.form.get('pos', ''))
    flash('POS updated.', 'success')
    return redirect(url_for('text_view', text_id=int(request.form.get('text_id', 0))))


@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message="Page not found"), 404


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

@app.route('/search')
def search():
    query = request.args.get('q', '').strip()
    text_results, word_results = [], []
    if query:
        text_results, word_results = search_corpus(query)
    return render_template('search.html', query=query,
                           text_results=text_results,
                           word_results=word_results)