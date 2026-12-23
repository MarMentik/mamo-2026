"""Сборка презентации: ПРЕЗЕНТАЦИЯ.pptx (python-pptx), ПРЕЗЕНТАЦИЯ.pdf (reportlab), ПРЕЗЕНТАЦИЯ.md.
Минималистичный черно-белый стиль. Повествование: данные -> наблюдения -> гипотезы -> два признака -> проверка -> результат.
Запуск: .venv/bin/python make_deck.py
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
              'Родион Подчувалов',
              'команда Ismailov_podchuvalov'],
         notes='Здравствуйте. Мы представляем проект по прогнозу месячных продаж товаров на три месяца вперед. Расскажу по порядку: что нам дали, что мы заметили в данных, какие гипотезы проверили и что в итоге получилось.'),
    dict(layout='content', title='Что нам дали и что нужно сделать', bullets=[
        'таблица: 1656 товаров и их продажи за 35 месяцев',
        'нужно предсказать продажи на декабрь, январь и февраль',
        'это 4968 строк: каждый товар умножить на три месяца',
        'качество меряют WAPE: какую долю всех продаж мы промахнули',
        'наш итог 0.35422, то есть промахнулись на 35.4% объема продаж',
        'на лидерборде есть три простые идеи, которые нужно обойти'],
         notes='Нам дали историю продаж: строка это товар, столбцы это месяцы. Нужно заполнить продажи на три зимних месяца вперед. Качество меряют метрикой WAPE: складываем все ошибки без знака и делим на все продажи. Наш итог 0.35422, то есть суммарный промах около 35 процентов объема продаж. Чем меньше, тем лучше.'),
    dict(layout='two-img', title='Смотрим на данные: три наблюдения', bullets=[
        'товары очень разные по размеру:',
        'от десятков до сотен тысяч в месяц',
        'продажи повторяются по месяцам год к году - сезонность',
        'каталог летний: зима ниже годового уровня',
        'у 90.6% продающих товаров зима - спад (товар 0 - исключение)',
        'есть нули, мертвые товары и новые товары'],
         images=[('charts/scale_hist.png', 5.5, 1.5, 7.3, 2.7), ('charts/season_profile.png', 5.5, 4.3, 7.3, 2.7)],
         notes='Первое наблюдение: товары несопоставимы по размеру, поэтому считаем каждый отдельно, а не все вместе. Второе: есть сезонность, продажи повторяются по месяцам, но каталог в целом летний: зима ниже годового уровня у 90.6% продающих товаров; товар 0 - зимнее исключение. Третье: есть нули и товары которые умерли или только появились, их надо обрабатывать отдельно.'),
    dict(layout='right-img', title='Наши гипотезы', bullets=[
        'гипотеза 1: смотреть на тот же месяц год назад,',
        'он несет сезонность товара',
        'гипотеза 2: смотреть на типичный уровень,',
        'медиану последних 12 месяцев, она не боится выбросов',
        'гипотеза 3: смешать их, потому что по отдельности',
        'каждая ошибается по-своему',
        'на графике: серое - простые идеи, черное - наша смесь'],
         images=[('charts/wape_main.png', 6.5, 1.7, 6.3, 4.6)],
         notes='Из наблюдений родились гипотезы. Первая: продажи того же месяца год назад должны быть похожи, это сезонность. Вторая: типичный уровень продаж за последние 12 месяцев, причем медиана, потому что среднее тянут оптовые пики и нули. Третья: смешать оба источника, потому что сезонность не знает роста товара, а уровень не знает формы года. На графике видно, что в среднем по четырём окнам смесь обходит все три эталона.'),
    dict(layout='right-img', title='Два признака и формула', bullets=[
        'признак 1: продажи того же месяца год назад, вес 0.8',
        'признак 2: медиана последних 12 месяцев, вес 0.2',
        'прогноз = 0.8 * признак1 + 0.2 * признак2',
        'отрицательный прогноз обрезаем до нуля',
        'товар 0: 0.8*271 + 0.2*260.5 = 268.9 на декабрь',
        'любой товар можно посчитать руками по этой формуле'],
         images=[('charts/sku0_forecast.png', 6.5, 1.7, 6.3, 4.6)],
         notes='В итоговом решении всего два признака. Первый это продажи того же месяца год назад, он несет фазу товара: пик или спад. Второй это медиана последних 12 месяцев, устойчивый уровень. Смешиваем с весами 0.8 и 0.2. На примере товара ноль: медиана 260.5, декабрь год назад 271, прогноз 268.9. Это число можно проверить на калькуляторе.'),
    dict(layout='right-img', title='Как проверяли, не имея ответов', bullets=[
        'ответов за будущие месяцы нет,',
        'поэтому прячем три месяца собственной истории',
        'прогнозируем их и сравниваем с известным фактом',
        'так четыре раза плюс три зимних окна',
        'вес для зимы 0.8 - лучший по среднему за зиму (0.3041)',
        'на янв-2021 чуть лучше 0.5-0.7: берём среднее, не одно окно',
        'метрики те же, что в соревновании: WAPE и MASE'],
         images=[('charts/weight_sweep.png', 6.5, 1.7, 6.3, 4.6)],
         notes='Проверка устроена так: берем момент в прошлом, прячем следующие три месяца, прогнозируем их и сравниваем с тем, что реально было. Так четыре раза на разных периодах, плюс три зимних окна, потому что тест именно зимний. На этом же этапе подбирали вес: 0.8 лучший по среднему за три зимних окна, 0.3041 против 0.3061 у 0.7. На отдельном окне янв-2021 чуть лучше веса 0.5-0.7, поэтому смотрим на среднее, а не на одно окно. Годовой уровень зимой завышает прогноз, поэтому зимой доверяем сезонности больше. Метрики считаем официальным скриптом курса evaluate_sku.py: те же формулы WAPE и MASE, что и в соревновании, свои не пишем.'),
    dict(layout='two-img', title='Что получилось на проверке', bullets=[
        'на каждом зимнем окне итог лучше всех трёх эталонов',
        'главное окно: WAPE 0.2956 против 0.3205 у сезонного',
        'серое - наша общая смесь 0.5/0.5; на янв-2021 она чуть лучше итога',
        '(0.324 против 0.329) - вес 0.8 взят по среднему за зиму',
        'MASE = наша средняя ошибка / ошибка "как год назад", по товару;',
        'меньше 1 = лучше наивного',
        'медиана MASE: наш 0.6187 против 0.6494 у сезонного;',
        '73.9% товаров лучше наивного; на янв-2021 сезонный 1.0121, наш 0.9023'],
         images=[('charts/wape_winter.png', 5.5, 1.5, 7.3, 2.7), ('charts/mase_hist.png', 5.5, 4.3, 7.3, 2.7)],
         notes='На каждом зимнем окне итог лучше всех трёх эталонов: на главном окне 0.2956 против 0.3205 у сезонного. Серый столбик на графике - наша общая смесь 0.5 на 0.5, это не эталон; на окне янв-2021 она чуть лучше итога, 0.324 против 0.329, и мы это признаём: вес 0.8 выбран по среднему за три зимних окна. Вторая метрика MASE - наша средняя ошибка, делённая на ошибку наивного прогноза как год назад, по каждому товару; меньше единицы значит лучше. Медиана 0.6187: типичный товар на 38% точнее наивного, и 73.9% товаров лучше наивного. По MASE мы тоже лучше сезонного на каждом зимнем окне: на главном наш 0.6187 против 0.6494 у сезонного, а на янв-2021 сезонный 1.0121, то есть хуже наивного, наш 0.9023.'),
    dict(layout='right-img', title='Что получилось на Kaggle', bullets=[
        'Public это 30% строк, Private это 70% и итог',
        'Public 0.38577, Private 0.35422, место 35',
        'обошли все три простые идеи на обеих частях',
        'запас над лучшей из них на Private 0.00085',
        'место почти не изменилось: 36 -> 35,',
        'значит под Public не подгонялись'],
         images=[('charts/kaggle_results.png', 6.3, 1.9, 6.6, 4.2)],
         notes='На Kaggle итоговая версия обошла все три простые идеи и на Public и на Private. Public это 30 процентов строк, Private это остальные 70 и итоговое место. Запас над лучшей простой идеей небольшой, 0.00085, но он есть. Место почти не изменилось между частями, значит мы не подгонялись под Public, а проверяли на своей истории.'),
    dict(layout='right-img', title='Что мы поняли и где слабые места', bullets=[
        'вывод 1: месяц не равен среднему году:',
        'уровень завышает зиму (1.36-1.44 от факта),'
        'сезонность занижает из-за роста (0.86), смесь попадает (0.96)',
        'вывод 2: метрика решает, какое число лучше:',
        'WAPE считает модули, поэтому уровень = медиана',
        'вывод 3: проверять на похожем периоде, вес брать по сезону',
        'слабые места: новые товары, скачки спроса, малый запас',
        'решение простое, воспроизводится с нуля за полминуты'],
         images=[('charts/scatter_winter.png', 7.0, 1.6, 5.6, 5.0)],
         notes='Три вывода. Первый: месяц не равен среднему году: годовой уровень завышает зимний прогноз, 1.36-1.44 от факта, чистая сезонность занижает из-за роста товаров, 0.86 от факта, а смесь попадает почти точно, 0.96. Второй: метрика решает, какое число лучше: WAPE складывает модули, а сумму модулей минимизирует медиана, поэтому уровень товара мы берём медианой. Третий: проверять надо на похожем периоде, зима на зиму, и вес смеси брать по сезону: для зимы 0.8, для лета 0.5. Слабые места признаем: товары моложе года, резкие скачки спроса, малый запас над сезонным на Private. Решение простое и воспроизводится с нуля примерно за полминуты.'),
    dict(layout='end', title='СПАСИБО ЗА ВНИМАНИЕ', sub=[],
         notes='Спасибо за внимание.'),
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
            tb = slide.shapes.add_textbox(Inches(1), Inches(2.6), Inches(W - 2), Inches(2))
            tf = tb.text_frame
            tf.word_wrap = True
            for i, line in enumerate(s['title'].split('\n')):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text, p.font.size, p.font.bold, p.font.color.rgb = line, Pt(40), True, BLACK
                p.alignment = 1
            if s.get('sub'):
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
            y = H * 72 / 2 + 20
            for line in lines:
                c.drawCentredString(W * 72 / 2, y, line)
                y -= 46
            if s.get('sub'):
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
