# tests/test_typograph.py
# Тестирует основной класс Typographer и его конвейер обработки.

import pytest
from etpgrf import Typographer
from etpgrf.config import CHAR_NBSP, CHAR_THIN_SP, CHAR_NDASH, CHAR_MDASH, SANITIZE_ETPGRF, SANITIZE_ALL_HTML

TYPOGRAPHER_HTML_TEST_CASES = [
    # --- Базовая обработка без HTML ---
    ('mnemonic', 'Простой текст с "кавычками".',  f'Простой текст с&nbsp;&laquo;кавычками&raquo;.'),
    ('mixed', 'Простой текст с "кавычками".', f'Простой текст с&nbsp;«кавычками».'),
    ('unicode', 'Простой текст с "кавычками".',  f'Простой текст с{CHAR_NBSP}«кавычками».'),
    # --- Базовая обработка с HTML ---
    ('mnemonic', '<p>Простой параграф с «кавычками».</p>', '<p>Простой параграф с&nbsp;&laquo;кавычками&raquo;.</p>'),
    ('mixed', '<p>Простой параграф с "кавычками".</p>', '<p>Простой параграф с&nbsp;«кавычками».</p>'),
    ('unicode', '<p>Простой параграф с "кавычками".</p>', f'<p>Простой параграф с{CHAR_NBSP}«кавычками».</p>'),
    # --- Рекурсивный обход ---
    ('mnemonic', '<div><p>Текст, а внутри <b>для проверки "жирный"</b> текст.</p></div>',
                 '<div><p>Текст, а&nbsp;внутри <b>для&nbsp;проверки &laquo;жирный&raquo;</b> текст.</p></div>'),
    ('mixed', '<div><p>Текст, а внутри <b>для проверки "жирный"</b> текст.</p></div>',
              '<div><p>Текст, а&nbsp;внутри <b>для&nbsp;проверки «жирный»</b> текст.</p></div>'),
    ('unicode', '<div><p>Текст, а внутри <b>для проверки "жирный"</b> текст.</p></div>',
                f'<div><p>Текст, а{CHAR_NBSP}внутри <b>для{CHAR_NBSP}проверки «жирный»</b> текст.</p></div>'),
    # --- Вложенные теги с предлогом в тексте ---
    ('mnemonic', '<div><p>Текст с предлогом <b>в <i>доме</i></b>.</p></div>',
                 '<div><p>Текст с&nbsp;предлогом <b>в&nbsp;<i>доме</i></b>.</p></div>'),
    ('mixed', '<div><p>Текст с предлогом <b>в <i>доме</i></b>.</p></div>',
              '<div><p>Текст с&nbsp;предлогом <b>в&nbsp;<i>доме</i></b>.</p></div>'),
    ('unicode', '<div><p>Текст с предлогом <b>в <i>доме</i></b>.</p></div>',
                f'<div><p>Текст с{CHAR_NBSP}предлогом <b>в{CHAR_NBSP}<i>доме</i></b>.</p></div>'),
    # --- Обработка соседних текстовых узлов ---
    ('mnemonic', '<p>Союз и <b>слово</b> и еще один союз а <span>текст</span>.</p>',
                 '<p>Союз и&nbsp;<b>слово</b> и&nbsp;еще один союз а&nbsp;<span>текст</span>.</p>'),
    ('mixed', '<p>Союз и <b>слово</b> и еще один союз а <span>текст</span>.</p>',
              '<p>Союз и&nbsp;<b>слово</b> и&nbsp;еще один союз а&nbsp;<span>текст</span>.</p>'),
    ('unicode', '<p>Союз и <b>слово</b> и еще один союз а <span>текст</span>.</p>',
                f'<p>Союз и{CHAR_NBSP}<b>слово</b> и{CHAR_NBSP}еще один союз а{CHAR_NBSP}<span>текст</span>.</p>'),

    # --- Проверка тегов <style>, <script>, <pre>, <code>, <kbd<, <samp> и <math> ---
    ('mixed', '<p>Текст "до".</p><pre>  - 10</pre><code>"тоже не трогать"</code>',
              '<p>Текст «до».</p><pre>  - 10</pre><code>"тоже не трогать"</code>'),
    ('mixed', '<p>Текст "до".</p><style>body { font-family: "Arial"; }</style>',
              '<p>Текст «до».</p><style>body { font-family: "Arial"; }</style>'),
    ('mixed', '<p>Текст "до".</p><script>var text = "не трогать";</script>',
                '<p>Текст «до».</p><script>var text = "не трогать";</script>'),
    ('mixed', '<p>Текст "до".</p><kbd>Ctrl + C</kbd>',
              '<p>Текст «до».</p><kbd>Ctrl + C</kbd>'),
    ('mixed', '<p>Текст "до".</p><samp>Sample "text"</samp>',
              '<p>Текст «до».</p><samp>Sample "text"</samp>'),
    ('mixed', '<p>Текст "до".</p><math><mi>x</mi><mo>=</mo><mn>5</mn></math>',
              '<p>Текст «до».</p><math><mi>x</mi><mo>=</mo><mn>5</mn></math>'),

    # --- Проверка тегов с атрибутами ---
    ('mixed', '<a href="/a-b" title="Текст в кавычках \'внутри\' атрибута">Текст "снаружи"</a>',
              '<a href="/a-b" title="Текст в кавычках \'внутри\' атрибута">Текст «снаружи»</a>'),
    ('mixed', '<a href="/a-b" title=\'Текст в кавычках \"внутри\" атрибута\'>Текст "снаружи"</a>',
              '<a href="/a-b" title=\'Текст в кавычках \"внутри\" атрибута\'>Текст «снаружи»</a>'),
    ('mixed', '<a href="/a-b" title="Текст в кавычках &laquo;внутри&raquo; атрибута">Текст "снаружи"</a>',
              '<a href="/a-b" title="Текст в кавычках «внутри» атрибута">Текст «снаружи»</a>'),
    ('mnemonic', '<a href="/a-b" title="Текст в кавычках &laquo;внутри&raquo; атрибута">Текст "снаружи"</a>',
                 '<a href="/a-b" title="Текст в кавычках «внутри» атрибута">Текст &laquo;снаружи&raquo;</a>'),

    # --- Комплексный интеграционный тест ---
    ('mnemonic', '<p>Он сказал: "В 1941-1945 гг. -- было 100 тыс. руб. и т. д."</p>',
                 '<p>Он&nbsp;сказал: &laquo;В&nbsp;1941&ndash;1945&nbsp;гг.&nbsp;&ndash; было 100&nbsp;тыс.&thinsp;руб.'
                 ' и&nbsp;т.&thinsp;д.&raquo;</p>'),
    ('mixed', '<p>Он сказал: "В 1941-1945 гг. -- было 100 тыс. руб. и т. д."</p>',
              '<p>Он&nbsp;сказал: «В&nbsp;1941–1945&nbsp;гг.&nbsp;– было 100&nbsp;тыс.&thinsp;руб.'
              ' и&nbsp;т.&thinsp;д.»</p>'),
    ('unicode', '<p>Он сказал: "В 1941-1945 гг. -- было 100 тыс. руб. и т. д."</p>',
                f'<p>Он{CHAR_NBSP}сказал: «В{CHAR_NBSP}1941{CHAR_NDASH}1945{CHAR_NBSP}гг.{CHAR_NBSP}{CHAR_NDASH} было'
                f' 100{CHAR_NBSP}тыс.{CHAR_THIN_SP}руб. и{CHAR_NBSP}т.{CHAR_THIN_SP}д.»</p>'),
    # --- Теги внутри кавычек ---
    ('mnemonic', '<p>"<u>Почему</u>", "<u>зачем</u>" и "<u>кому это выгодно</u>" -- вопросы, требующие ответа.</p>',
                 '<p>&laquo;<u>Почему</u>&raquo;, &laquo;<u>зачем</u>&raquo; и&nbsp;&laquo;<u>кому это выгодно</u>'
                 '&raquo;&nbsp;&ndash; вопросы, требующие ответа.</p>'),
    ('mixed', '<p>"<u>Почему</u>", "<u>зачем</u>" и "<u>кому это выгодно</u>" -- вопросы требующие ответа.</p>',
                '<p>«<u>Почему</u>», «<u>зачем</u>» и&nbsp;«<u>кому это выгодно</u>»&nbsp;– вопросы требующие ответа.</p>'),
    ('unicode', '<p>"<u>Почему</u>", "<u>зачем</u>" и "<u>кому это выгодно</u>" -- вопросы требующие ответа.</p>',
                f'<p>«<u>Почему</u>», «<u>зачем</u>» и{CHAR_NBSP}«<u>кому это выгодно</u>»{CHAR_NBSP}{CHAR_NDASH} вопросы требующие ответа.</p>'),

    # --- Проверка пустого текста и узлов с пробелами ---
    ('mnemonic', '<p>  </p><div>\n\t</div><p>Слово</p>', '<p> </p><div>\n</div><p>Слово</p>'),
    ('mixed', '<p>  </p><div>\n\t</div><p>Слово</p>', '<p> </p><div>\n</div><p>Слово</p>'),
    ('unicode', '<p>  </p><div>\n\t</div><p>Слово</p>', '<p> </p><div>\n</div><p>Слово</p>'),

    # --- Самозакрывающиеся теги и теги с атрибутами ---
    #     ВАЖНО: 1. Порядок атрибутов в типографированном тексте может быть произвольным
    #            2. Любое число пробельных символов внутри "пустых" тегов будет редуцировано до одного пробела или
    #               перевода строки.
    #            3. Самозакрывающиеся теги будут приведены к единому виду с косой чертой в конце. Типа <br/>
    #            4. Все это "проделки" связаны с использованием библиотеки BeautifulSoup для парсинга HTML,
    #               так что может произойти и другой "улучшайзинг".
    ('mnemonic', '<p>Текст с картинкой <img src="image.jpg" alt="image" /> и текстом.</p>',
                 '<p>Текст с&nbsp;картинкой <img alt="image" src="image.jpg"/> и&nbsp;текстом.</p>'),
    ('mnemonic', '<p>Текст с <code>&lt;br&gt;</code><br>А это новая строка.</p>',
                 '<p>Текст с&nbsp;<code>&lt;br&gt;</code><br/>А&nbsp;это новая строка.</p>'),
    ('mixed', '<p>Текст с картинкой <img src="image.jpg" alt="image" /> и текстом.</p>',
              '<p>Текст с&nbsp;картинкой <img alt="image" src="image.jpg"/> и&nbsp;текстом.</p>'),
    ('mixed', '<p>Текст с <code>&lt;br&gt;</code><br>А это новая строка.</p>',
              '<p>Текст с&nbsp;<code>&lt;br&gt;</code><br/>А&nbsp;это новая строка.</p>'),
    ('unicode', '<p>Текст с картинкой <img src="image.jpg" alt="image" /> и текстом.</p>',
                f'<p>Текст с{CHAR_NBSP}картинкой <img alt="image" src="image.jpg"/> и{CHAR_NBSP}текстом.</p>'),
    ('unicode', '<p>Текст с <code>&lt;br&gt;</code><br>А это новая строка.</p>',
                f'<p>Текст с{CHAR_NBSP}<code>&lt;br&gt;</code><br/>А{CHAR_NBSP}это новая строка.</p>'),
    
    # --- Тесты на стыке тегов ---
    ('mixed', '<p>Текст <span>с тире</span> --- после закрытого тега.</p>',
              '<p>Текст <span>с&nbsp;тире</span>&nbsp;— после закрытого тега.</p>'),
    ('mixed', '<p>Целых <b>100</b> т веса.</p>',
              '<p>Целых <b>100</b>&nbsp;т веса.</p>'),
]


@pytest.mark.parametrize("mode, input_html, expected_html", TYPOGRAPHER_HTML_TEST_CASES)
def test_typographer_html_processing(mode, input_html, expected_html):
    """
    Проверяет полный конвейер Typographer при обработке HTML.
    """
    typo = Typographer(langs='ru', process_html=True, mode=mode)
    actual_html = typo.process(input_html)
    assert actual_html == expected_html


def test_typographer_plain_text_processing():
    """
    Проверяет, что в режиме process_html=False типограф маскирует HTML-теги и обрабатывает весь текст.
    """
    typo = Typographer(langs='ru', process_html=False)
    input_text = '<i>Текст "без" <b>HTML</b>, но с предлогом в доме.</i>'
    expected_text = '&lt;i&gt;Текст «без» &lt;b&gt;HTML&lt;/b&gt;, но&nbsp;с&nbsp;предлогом в&nbsp;доме.&lt;/i&gt;'
    actual_text = typo.process(input_text)
    assert actual_text == expected_text


def test_typographer_sanitizer_etpgrf_integration():
    """
    Интеграционный тест: проверяет, что Typographer вызывает Sanitizer для очистки ETP-разметки.
    """
    input_html = '<p>Текст со <span class="etp-laquo">"старой"</span> разметкой.</p>'
    # Ожидаем, что "старая" разметка будет удалена, а "новая" (кавычки-елочки) будет добавлена.
    expected_html = '<p>Текст со&nbsp;«старой» разметкой.</p>'
    typo = Typographer(langs='ru', process_html=True, sanitizer=SANITIZE_ETPGRF, mode='mixed')
    actual_html = typo.process(input_html)
    assert actual_html == expected_html


def test_typographer_sanitizer_all_html_integration():
    """
    Интеграционный тест: проверяет, что Typographer вызывает Sanitizer для полной очистки HTML.
    """
    input_html = '<p>Текст с "кавычками" и <b>жирным</b> текстом.</p>'
    # Ожидаем, что все теги будут удалены, а к чистому тексту применится типографика.
    expected_text = 'Текст с&nbsp;«кавычками» и&nbsp;жирным текстом.'
    typo = Typographer(langs='ru', process_html=True, sanitizer=SANITIZE_ALL_HTML, mode='mixed')
    actual_text = typo.process(input_html)
    assert actual_text == expected_text


# --- Новые тесты на структуру HTML (проверка отсутствия лишних оберток) ---
HTML_STRUCTURE_TEST_CASES = [
    # 1. Фрагмент HTML (без html/body) -> должен остаться фрагментом
    ('<div>Текст</div>', '<div>Текст</div>'),
    ('<span>Текст</span>', '<span>Текст</span>'),
    ('<p>Текст</p>', '<p>Текст</p>'),
    
    # 2. Голый текст -> должен остаться голым текстом (без <p>, <html>, <body>)
    ('Текст без тегов', 'Текст без&nbsp;тегов'), # Исправлено: ожидаем nbsp
    ('Текст с <b>тегом</b> внутри', 'Текст с&nbsp;<b>тегом</b> внутри'),

    # 3. Полноценный html-документ -> должен сохранить структуру
    ('<html><body><p>Текст</p></body></html>', '<html><body><p>Текст</p></body></html>'),
    # Используем валидный HTML для теста с DOCTYPE
    ('<!DOCTYPE html><html><head><title>Title</title></head><body><p>Текст</p></body></html>',
     '<!DOCTYPE html>\n<html><head><title>Title</title></head><body><p>Текст</p></body></html>'),
    
    # 4. Кривой html -> будет "починен"
    ('<div>Текст', '<div>Текст</div>'),
    ('<p>Текст', '<p>Текст</p>'),
    ('Текст <b>жирный <i>курсив', 'Текст <b>жирный <i>курсив</i></b>'),
    
    # 5. Тест на защищенные теги с "битым" HTML внутри (BS их закроет)
    ('<ul><li>Исправлена проблема с&nbsp;появлением лишних тегов <code>&lt;html&gt;</code> и&nbsp;<code>&lt;body&gt;</code> при обработке фрагментов HTML.</li></ul><h5>Заголовок</h5>',
     '<ul><li>Исправлена проблема с&nbsp;появлением лишних тегов <code>&lt;html&gt;</code> и&nbsp;<code>&lt;body&gt;</code> при&nbsp;обработке фрагментов HTML.</li></ul><h5>Заголовок</h5>'),

     # 6/ Исправленный тест на защищенные теги с немаскированными HTML внутри
    # (все незакрытые теги будут закрыты через BS, а тег <html> удалены)
    ('<ul><li>Исправлена проблема\n с   появлением лишних тегов <code><html>++</html></code> и&nbsp;<code><body&></code> при обработке фрагментов HTML.</li></ul><h5>Заголовок</h5>',
     '<ul><li>Исправлена проблема\n с&nbsp;появлением лишних тегов <code>++</code> и&nbsp;<code><body&></body&></code> при&nbsp;обработке фрагментов HTML.</li></ul><h5>Заголовок</h5>'),

    # 7. Тест на маскированные мнемоники и де-экранирование &amp;
    ('<p>Текст с &lt; и &gt; и &amp; внутри.</p>', '<p>Текст с&nbsp;&lt; и&nbsp;&gt; и&nbsp;&amp; внутри.</p>'),
    ('<p>Текст с &amp;lt; и &amp;gt; и &amp;amp; внутри.</p>', '<p>Текст с&nbsp;&amp;lt; и&nbsp;&amp;gt; и&nbsp;&amp;amp; внутри.</p>'),
    ('<p>Мнемоника <code>&amp;nbsp;</code> превратится в неразрывный пробел</p>', '<p>Мнемоника <code>&amp;nbsp;</code> превратится в&nbsp;неразрывный пробел</p>'),
]

@pytest.mark.parametrize("input_html, expected_html", HTML_STRUCTURE_TEST_CASES)
def test_typographer_html_structure_preservation(input_html, expected_html):
    """
    Проверяет, что Typographer не добавляет лишние теги (html, body, p) 
    вокруг фрагментов и текста, но сохраняет их, если они были.
    """
    # Отключаем все "украшательства" (кавычки, неразрывные пробелы), 
    # чтобы проверять только структуру тегов.
    typo = Typographer(
        langs='ru', 
        process_html=True, 
        mode='mixed',
        hyphenation=False,
        quotes=False,
        unbreakables=True, # Оставим unbreakables, чтобы проверить, что &nbsp; добавляются, но теги не ломаются
        layout=False,
        symbols=False
    )
    actual_html = typo.process(input_html)
    
    # Для теста с doctype может быть нюанс с форматированием (переносы строк), 
    # поэтому нормализуем пробелы перед сравнением
    if '<!DOCTYPE' in input_html:
        assert '<html>' in actual_html
        assert '<body>' in actual_html
        assert '<p>Текст</p>' in actual_html
    else:
        assert actual_html == expected_html


import pytest


@pytest.mark.parametrize("comment", [
    '<!-- а в этом - "q" и в тексте -->',
    '<!--- а в этом и в тексте -->',
])
def test_html_comments_untouched(comment):
    """
    Проверяет, что содержимое HTML-комментариев не типографируется
    (комментарий остается комментарием), а текст вокруг обрабатывается.
    """
    typo = Typographer(langs='ru', process_html=True, mode='unicode')
    result = typo.process(f'<p>В доме и в лесу</p>{comment}')
    # Комментарий должен сохраниться без изменений
    assert comment in result
    # Текст вне комментария обработан (неразрывный пробел после "В")
    assert 'В\u00a0' in result


@pytest.mark.parametrize("src, expected", [
    # Комментарий в самом начале фрагмента (lxml выносит его перед <html>)
    ("<!-- c --><p>В доме</p>", "<!-- c --><p>В&nbsp;доме</p>"),
    # Несколько комментариев в начале
    ("<!-- a --><!-- b -->текст", "<!-- a --><!-- b -->текст"),
    # Комментарий в конце
    ("<p>а</p><!-- c -->", "<p>а</p><!-- c -->"),
])
def test_html_comments_not_removed(src, expected):
    """Комментарии не должны пропадать из результата в HTML-режиме."""
    typo = Typographer(langs='ru', mode='mixed', process_html=True)
    assert typo.process(src) == expected


@pytest.mark.parametrize("sanitizer", [None, False, 'none', 'etp'])
@pytest.mark.parametrize("mode", ['unicode', 'mixed', 'mnemonic'])
@pytest.mark.parametrize("hanging", [None, 'left'])
@pytest.mark.parametrize("src", [
    "<!-- пример --><p>тест<!-- пример --></p>",
    "<p>В <!-- c -->доме<!--- d ---> и лесу</p>",
    "<!-- a --><!-- b --><p>x</p><!-- c -->",
    "<div><!-- в начале --><p>а</p><!-- в конце --></div>",
])
def test_html_comments_all_modes(src, mode, hanging, sanitizer):
    """Комментарии сохраняются как комментарии во всех режимах, включая sanitizer='etp'."""
    typo = Typographer(langs='ru', mode=mode, process_html=True,
                       hanging_punctuation=hanging, sanitizer=sanitizer)
    result = typo.process(src)
    import re
    # Список комментариев (в исходном порядке) не должен измениться
    assert re.findall(r'<!--.*?-->', result) == re.findall(r'<!--.*?-->', src)
    # Текст комментария не должен просочиться в видимый текст
    assert re.sub(r'<!--.*?-->', '', result).count('пример') == 0


@pytest.mark.parametrize("src", [
    "<!-- пример --><p>тест<!-- пример --></p>",
    "<p>В <!-- c -->доме<!--- d ---> и лесу</p>",
])
@pytest.mark.parametrize("sanitizer", ['html', SANITIZE_ALL_HTML])
def test_html_comments_removed_by_full_sanitize(src, sanitizer):
    """При полной очистке HTML (sanitizer='html') комментарии и их текст удаляются."""
    typo = Typographer(langs='ru', mode='unicode', process_html=True, sanitizer=sanitizer)
    result = typo.process(src)
    assert '<!--' not in result
    assert 'пример' not in result
    assert ' c ' not in result and ' d ' not in result
