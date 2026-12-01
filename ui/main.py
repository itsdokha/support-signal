import os
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = os.environ.get('API_URL', 'http://localhost:18000')
st.set_page_config(page_title='Support Signal', page_icon='📨', layout='wide')
st.title('Support Signal')
st.caption('Сортировка обращений поддержки по теме и срочности')


def get(path, **params):
    response = requests.get(f'{API}{path}', params=params, timeout=10)
    response.raise_for_status()
    return response.json()


with st.form('ticket'):
    text = st.text_area('Текст обращения', placeholder='Например: Срочно, приложение не работает у всех клиентов',
                        height=110)
    submitted = st.form_submit_button('Отправить на обработку', type='primary')

if submitted:
    if len(text.strip()) < 10:
        st.warning('Введите минимум 10 символов.')
    else:
        try:
            response = requests.post(f'{API}/tickets', json={'text': text.strip()}, timeout=10)
            response.raise_for_status()
            st.session_state['ticket_id'] = response.json()['id']
        except requests.RequestException as exc:
            st.error(f'Не удалось отправить обращение: {exc}')

if st.session_state.get('ticket_id'):
    try:
        ticket = None
        for _ in range(10):
            ticket = get(f"/tickets/{st.session_state['ticket_id']}")
            if ticket['status'] != 'queued':
                break
            time.sleep(0.5)
        if ticket['status'] == 'done':
            st.success(f"Тема: {ticket['category']} · Срочность: {ticket['priority']} · Уверенность: {ticket['confidence']:.0%}")
        elif ticket['status'] == 'failed':
            st.error('Обработка не удалась. Проверьте журналы сервиса.')
        else:
            st.info('Обращение в очереди. Обновите страницу через несколько секунд.')
    except requests.RequestException as exc:
        st.error(f'Не удалось получить результат: {exc}')

st.divider()
st.subheader('Показатели')
try:
    summary = get('/metrics/summary')
    columns = st.columns(4)
    columns[0].metric('Всего обращений', summary['total'])
    columns[1].metric('Обработано', summary['processed'])
    columns[2].metric('Срочных', summary['urgent'])
    columns[3].metric('В очереди', summary['queued'])

    category_data = pd.DataFrame(summary['by_category'])
    if not category_data.empty:
        st.plotly_chart(px.bar(category_data, x='category', y='count', title='Обращения по темам'),
                        use_container_width=True)

    daily = pd.DataFrame(get('/metrics/daily'))
    if not daily.empty:
        st.plotly_chart(px.bar(daily, x='day', y='ticket_count', color='priority',
                               title='Обращения по дням и срочности', barmode='group'),
                        use_container_width=True)

    left, right = st.columns(2)
    priority = left.selectbox('Срочность', ['Все', 'high', 'normal'])
    category = right.selectbox('Тема', ['Все', 'access', 'billing', 'delivery', 'product'])
    params = {'limit': 100}
    if priority != 'Все':
        params['priority'] = priority
    if category != 'Все':
        params['category'] = category
    history = pd.DataFrame(get('/tickets', **params))
    st.subheader('История обращений')
    if history.empty:
        st.info('Обращений пока нет.')
    else:
        st.dataframe(history[['created_at', 'text', 'status', 'category', 'priority', 'confidence']],
                     use_container_width=True, hide_index=True)
except requests.RequestException as exc:
    st.error(f'Данные временно недоступны: {exc}')
