"""Regenerate the A4 PDF from project facts (requires matplotlib)."""

import textwrap

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams['font.family'] = 'DejaVu Sans'
fig = plt.figure(figsize=(8.27, 11.69), facecolor='white')
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis('off')


def label(x, y, value, size=10, color='#152539', weight='normal'):
    ax.text(x, y, value, ha='left', va='top', fontsize=size, color=color, fontweight=weight)


def box(top, height, title, body):
    ax.add_patch(FancyBboxPatch(
        (0.07, top - height), 0.86, height,
        boxstyle='round,pad=0.01,rounding_size=0.012',
        linewidth=0, facecolor='#edf5f9',
    ))
    label(0.095, top - 0.025, title, 14, '#0c466b', 'bold')
    for index, line in enumerate(textwrap.wrap(body, 76)):
        label(0.095, top - 0.068 - index * 0.023, line)


label(0.07, 0.94, 'Support Signal', 26, '#0c466b', 'bold')
label(0.07, 0.89, 'Автоматическая сортировка обращений поддержки', 14, '#314b61')
box(0.83, 0.16, 'Бизнес-задача',
    'Критичные случаи могут затеряться среди обычных вопросов. Сервис выделяет '
    'срочные сообщения и помогает оператору быстрее выбрать очередь обработки. '
    'Руководитель видит распределение обращений и нагрузку команды.')
box(0.64, 0.19, 'Данные и модель',
    '64 новых размеченных русскоязычных примера. Темы: доступ, платежи, доставка, '
    'продукт. Срочность: высокая или обычная. TF-IDF символьных n-грамм и '
    'логистическая регрессия.')
box(0.42, 0.19, 'Работа сервиса',
    'Веб-форма и OpenAPI принимают обращения. RabbitMQ передает задачи ML worker. '
    'Результаты хранятся в PostgreSQL. Dagster обновляет дневную витрину, Grafana '
    'и Streamlit показывают показатели и историю.')
box(0.20, 0.13, 'Воспроизводимость',
    'Одна команда docker-compose up поднимает всю систему. Модель обучается из '
    'включенного CSV. Повторное обучение обновляет ее без остановки worker.')
label(0.07, 0.045,
      'Демонстрационные данные. Качество и пропускная способность не заявляются без испытаний.',
      8, '#506478')
fig.savefig('one-pager.pdf', format='pdf')
