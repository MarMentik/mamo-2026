"""Сборка презентации: ПРЕЗЕНТАЦИЯ.pptx (python-pptx), ПРЕЗЕНТАЦИЯ.pdf (reportlab), ПРЕЗЕНТАЦИЯ.md.
Минималистичный черно-белый стиль. Запуск: .venv/bin/python make_deck.py
"""
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth

W, H = 13.333, 7.5
BLACK = RGBColor(0x11, 0x11, 0x11)
GRAY = RGBColor(0x8c, 0x8c, 0x8c)

SLIDES = [
    dict(layout='title', title='ПРОГНОЗ ПРОДАЖ SKU\nНА ТРИ МЕСЯЦА ВПЕРЕД',
         sub=['соревнование Kaggle, дисциплина МАМО, ТюмГУ',
              'Исмаилов Марат Рамазанович, группа 23.03',
              'команда Ismailov_podchuvalov'],
         notes='Здравствуйте. Я представляю проект по прогнозу месячных продаж товаров на три месяца вперед по истории продаж. Работа выполнена в рамках соревнования Kaggle по дисциплине МАМО.'),
    dict(layout='content', title='Задача и метрика', bullets=[
        '1656 товаров, 35 месяцев истории: январь 2019 - ноябрь 2021',
        'прогноз: декабрь 2021, январь 2022, февраль 2022, всего 4968 строк',
        'WAPE = сумма |факт - прогноз| / сумма факта, меньше значит лучше',
        'наш Private 0.35422 = 35.4% суммарного промаха относительно объема факта',
        'три baseline которые нужно обойти: год назад, последний месяц, среднее 12',
        'дополнительно MASE по каждому товару, чтобы видеть и мелкие товары'],
         notes='Метрика WAPE это доля всех продаж, на которую мы суммарно промахнулись: ноль это идеал, единица это прогноз нулями. Наш итог 0.35422, то есть 35.4 процента. Кроме WAPE я смотрю MASE по каждому товару, потому что WAPE тянут крупные товары.'),
    dict(layout='two-img', title='Данные', bullets=[
        'единицы разные, считаю каждый товар отдельно',
        'топ-10 товаров = 31.6% продаж',
        'нулей 5.8%, мертвые товары получают 0',
        '209 новых товаров без годовой истории',
        'у 90.6% товаров зима ниже годовой медианы'],
         images=[('charts/scale_hist.png', 5.5, 1.5, 7.3, 2.7), ('charts/season_profile.png', 5.5, 4.3, 7.3, 2.7)],
         notes='Из данных я вынес три вещи: товары живут в разных масштабах, есть выбросы и нули, и есть сезонность. По объему каталог летний: у 90.6 процентов товаров зимние месяцы ниже годовой медианы, зима это спад. Отдельные товары наоборот зимние, например товар ноль.'),
    dict(layout='content', title='Валидация: проверка без ответов', bullets=[
        'ответов за тестовый период нет, проверяю на самой истории',
        'cutoff = последний известный месяц, следующие 3 месяца прячу и считаю фактом',
        '4 основных окна: 2020-10, 2021-02, 2021-05, 2021-08',
        'плюс зимнее окно 2020-11, потому что тест именно зимний',
        'несколько окон: на разных периодах выигрывают разные стратегии',
        'метрики считает скрипт преподавателя evaluate_sku.py',
        'под Public не подгонялся: место 36 на Public и 35 на Private'],
         notes='Проверка устроена так: прячу три месяца собственной истории, прогнозирую их и сравниваю с известным фактом. Окон несколько, потому что подгонка под одно окно обманывает. Зимнее окно добавил отдельно: проверять надо на похожем периоде. Все метрики считает официальный скрипт преподавателя.'),
    dict(layout='right-img', title='Решение: blend_winter', bullets=[
        'прогноз = 0.8 * (месяц год назад) + 0.2 * (медиана 12 месяцев)',
        'сезонность несет фазу каждого товара',
        'медиана несет устойчивый уровень',
        'медиана потому что WAPE это модули, их минимизирует медиана',
        'отрицательные прогнозы обрезаю до нуля',
        'товар 0: 0.8*271 + 0.2*260.5 = 268.9 на декабрь'],
         images=[('charts/sku0_forecast.png', 6.5, 1.7, 6.3, 4.6)],
         notes='Формула простая, любой товар могу посчитать руками. Сезонная часть знает, в каком месяце у товара пик или спад, медиана дает устойчивый уровень без влияния выбросов. Вес 0.8 не с потолка: первая версия 0.5 на 0.5 проиграла сезонному baseline, я разобрался на зимних окнах и перебрал веса.'),
    dict(layout='right-img', title='Попытки и отклоненные варианты', bullets=[
        'веса смеси 0...1: минимум плоский 0.4-0.5, для зимы 0.8',
        'trend_seasonal нестабилен: лучший на одном окне, худший на другом',
        'среднее того же месяца за два года не помогло',
        'LightGBM на 10 признаках: зима 0.3956 против 0.3041, отклонен',
        'важность признаков: lag1 доминирует, а зимнему тесту нужен lag12'],
         images=[('charts/weight_sweep.png', 6.5, 1.7, 6.3, 4.6)],
         notes='Я пробовал и более сложные варианты, включая градиентный бустинг LightGBM на лагах. Он проиграл на зимних окнах: 0.3956 против 0.3041. По важности признаков модель опиралась на последний месяц, а для зимнего теста важнее сезонность. Оставил простую смесь, потому что она устойчиво выигрывает. Сложнее не значит лучше.'),
    dict(layout='two-img', title='Результаты валидации', bullets=[
        'зима: лучше сезонного baseline на каждом окне',
        '0.2956 / 0.2880 / 0.3286 против 0.3205 / 0.3114 / 0.3564',
        'медиана MASE 0.6187, 73.9% товаров лучше наивного',
        'уровень завышает зиму: mean12 = 1.44 от факта',
        'смесь 0.8/0.2 = 0.96 от факта, почти точно'],
         images=[('charts/wape_winter.png', 5.5, 1.5, 7.3, 2.7), ('charts/mase_hist.png', 5.5, 4.3, 7.3, 2.7)],
         notes='На зимних окнах итоговая версия лучше сезонного baseline на каждом из трех. Медиана MASE 0.6187, то есть типичный товар прогнозируется лучше наивного, и 73.9 процента товаров тоже. Главная причина: годовой уровень завышает зимний прогноз в 1.44 раза, а смесь попадает почти точно в факт.'),
    dict(layout='right-img', title='Результаты Kaggle', bullets=[
        'Public 0.38577, Private 0.35422, место 35',
        'Private сезонный baseline 0.35507: обошли все три',
        'запас над сезонным 0.00085, небольшой но есть',
        'финальная пара: зимняя версия и первая, итог по лучшей',
        'сверху ML-команды около 0.30, наше проще и воспроизводимо'],
         images=[('charts/kaggle_results.png', 6.3, 1.9, 6.6, 4.2)],
         notes='На Kaggle итоговая версия обошла все три baseline и на Public и на Private. На Private запас над сезонным baseline небольшой, 0.00085, но он есть. Позиция почти не изменилась между Public и Private, значит решение не подгонялось под Public. Сверху лидерборда команды с ML моделями, наше решение уступает им по качеству но выигрывает по простоте.'),
    dict(layout='right-img', title='Качество по товарам и выводы', bullets=[
        'прогноз против факта на зимнем окне: близко к диагонали',
        'воспроизведение с нуля: 32 секунды, файл байт в байт',
        'слабые места: новые товары, скачки спроса, незимние периоды',
        'дальше: бустинг с нормировкой масштаба, правила для новых SKU'],
         images=[('charts/scatter_winter.png', 7.0, 1.6, 5.6, 5.0)],
         notes='По товарам прогноз близок к факту на зимнем окне, облако точек лежит около диагонали. Решение детерминированное и воспроизводится с нуля за полминуты. Слабые места признаю: товары моложе года и резкие скачки спроса. Спасибо, готов ответить на вопросы и запустить воспроизведение при вас.'),
    dict(layout='end', title='СПАСИБО. ВОПРОСЫ?',
         sub=['могу посчитать метрики руками, показать любой товар в данных',
              'и запустить воспроизведение с нуля по README'],
         notes='Спасибо за внимание. Готов ответить на вопросы: могу посчитать WAPE, MAE, MSE и MASE руками, показать любой товар в данных и запустить проект с нуля по инструкции из README.'),
]


def fit(path, box):
    x, y, w, h = box
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    nw, nh = iw * s, ih * s
    return x + (w - nw) / 2, y + (h - nh) / 2, nw, nh


def wrap(text, font, size, maxw):
    words, lines, cur = text.split(), [], ''
    for word in words:
        trial = (cur + ' ' + word).strip()
        if stringWidth(trial, font, size) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def build_pptx():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    for s in SLIDES:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.35), Inches(0.35), Inches(W - 0.7), Inches(H - 0.7))
        frame.fill.background()
        frame.line.color.rgb, frame.line.width = BLACK, Pt(0.75)
        if s['layout'] in ('title', 'end'):
            tb = slide.shapes.add_textbox(Inches(1), Inches(2.4), Inches(W - 2), Inches(2))
            tf = tb.text_frame
            tf.word_wrap = True
            for i, line in enumerate(s['title'].split('\n')):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text, p.font.size, p.font.bold, p.font.color.rgb = line, Pt(40), True, BLACK
                p.alignment = 1
            tb2 = slide.shapes.add_textbox(Inches(1), Inches(4.6), Inches(W - 2), Inches(1.6))
            for i, line in enumerate(s['sub']):
                p = tb2.text_frame.paragraphs[0] if i == 0 else tb2.text_frame.add_paragraph()
                p.text, p.font.size, p.font.color.rgb = line, Pt(16), GRAY
                p.alignment = 1
        else:
            tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.6), Inches(W - 1.4), Inches(0.9))
            p = tb.text_frame.paragraphs[0]
            p.text, p.font.size, p.font.bold, p.font.color.rgb = s['title'], Pt(28), True, BLACK
            bw = 5.4 if s['layout'] != 'content' else 11.9
            bb = slide.shapes.add_textbox(Inches(0.7), Inches(1.7), Inches(bw), Inches(5.2))
            tf = bb.text_frame
            tf.word_wrap = True
            for i, b in enumerate(s['bullets']):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text, p.font.size, p.font.color.rgb = '•  ' + b, Pt(16 if s['layout'] != 'content' else 18), BLACK
                p.space_after = Pt(10)
            for path, *box in s.get('images', []):
                x, y, w, h = fit(path, box)
                slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
        slide.notes_slide.notes_text_frame.text = s['notes']
    prs.save('ПРЕЗЕНТАЦИЯ.pptx')
    print('ПРЕЗЕНТАЦИЯ.pptx')


def build_pdf():
    import matplotlib
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    ttf = matplotlib.get_data_path() + '/fonts/ttf/'
    pdfmetrics.registerFont(TTFont('DejaVu', ttf + 'DejaVuSans.ttf'))
    pdfmetrics.registerFont(TTFont('DejaVu-Bold', ttf + 'DejaVuSans-Bold.ttf'))
    c = canvas.Canvas('ПРЕЗЕНТАЦИЯ.pdf', pagesize=(W * 72, H * 72))
    for s in SLIDES:
        c.setStrokeColorRGB(0.07, 0.07, 0.07)
        c.setLineWidth(0.75)
        c.rect(0.35 * 72, 0.35 * 72, (W - 0.7) * 72, (H - 0.7) * 72)
        if s['layout'] in ('title', 'end'):
            c.setFont('DejaVu-Bold', 34)
            lines = s['title'].split('\n')
            y = H * 72 / 2 + 40
            for line in lines:
                c.drawCentredString(W * 72 / 2, y, line)
                y -= 46
            c.setFont('DejaVu', 15)
            c.setFillColorRGB(0.55, 0.55, 0.55)
            y -= 20
            for line in s['sub']:
                c.drawCentredString(W * 72 / 2, y, line)
                y -= 22
            c.setFillColorRGB(0.07, 0.07, 0.07)
        else:
            c.setFont('DejaVu-Bold', 25)
            c.drawString(0.7 * 72, (H - 1.15) * 72, s['title'])
            bw = (5.4 if s['layout'] != 'content' else 11.9) * 72
            size = 15 if s['layout'] != 'content' else 17
            c.setFont('DejaVu', size)
            y = (H - 1.9) * 72
            for b in s['bullets']:
                for line in wrap('•  ' + b, 'DejaVu', size, bw):
                    c.drawString(0.7 * 72, y, line)
                    y -= size + 6
                y -= 6
            for path, *box in s.get('images', []):
                x, y2, w, h = fit(path, box)
                c.drawImage(ImageReader(path), x * 72, (H - y2 - h) * 72, w * 72, h * 72,
                            preserveAspectRatio=True, anchor='c', mask='auto')
        c.showPage()
    c.save()
    print('ПРЕЗЕНТАЦИЯ.pdf')


def build_md():
    out = ['# Презентация к защите (5 минут, 10 слайдов)', '',
           'Файлы: ПРЕЗЕНТАЦИЯ.pptx, ПРЕЗЕНТАЦИЯ.pdf. Графики: charts/. Заметки ниже = что говорить голосом.', '']
    for i, s in enumerate(SLIDES, 1):
        out.append(f"## Слайд {i}. {s['title'].replace(chr(10), ' ')}")
        for b in s.get('bullets', []):
            out.append('- ' + b)
        for line in s.get('sub', []):
            out.append(line)
        for path, *_ in s.get('images', []):
            out.append(f'график: {path}')
        out.append('')
        out.append('Голосом: ' + s['notes'])
        out.append('')
    open('ПРЕЗЕНТАЦИЯ.md', 'w').write('\n'.join(out))
    print('ПРЕЗЕНТАЦИЯ.md')


if __name__ == '__main__':
    build_pptx()
    build_pdf()
    build_md()
