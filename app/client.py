import requests
import streamlit as st

st.title('FastAPI ChatBot')

if 'messages' not in st.session_state:
    st.session_state['messages'] = []

for msg in st.session_state.messages:
    with st.chat_message(msg['role']):
        content =  msg['content']
        st.image(content)

if prompt := st.chat_input('Write your prompt in this input field'):

    response = requests.get('http://localhost:8000/generate/image', params={'prompt': prompt})

    response.raise_for_status()

    with st.chat_message('assistant'):
        st.text('Here is your generated image')
        st.image(response.content, output_format='PNG')