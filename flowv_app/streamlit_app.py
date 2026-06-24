import streamlit as st
import backend as bg
import sqlite3
import os

# Инициализация страницы с крутым темным оформлением
st.set_page_config(page_title="FLOWV", page_icon="🌊", layout="centered")
bg.init_db()

# Внедряем стильный кастомный CSS дизайн
st.markdown("""
<style>
    @import url('https://googleapis.com');
    
    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Inter', sans-serif;
        background-color: #0d0f12 !important;
        color: #e2e8f0;
    }
    .main-title {
        font-size: 3rem;
        font-weight: 700;
        background: linear-gradient(45deg, #3b82f6, #8b5cf6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0px;
    }
    .post-card {
        background: #151922;
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
        border: 1px solid #222936;
    }
    .post-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
    }
    .post-author {
        font-weight: 600;
        color: #60a5fa;
        font-size: 1.1rem;
    }
    .post-time {
        color: #64748b;
        font-size: 0.85rem;
    }
    .post-content {
        font-size: 1rem;
        line-height: 1.6;
        color: #f1f5f9;
        margin-bottom: 15px;
    }
    .comment-block {
        background: #1e2530;
        border-radius: 8px;
        padding: 10px 15px;
        margin-top: 8px;
        font-size: 0.9rem;
        border-left: 3px solid #3b82f6;
    }
</style>
""", unsafe_allow_html=True)

if 'logged_in' not in st.session_state: st.session_state['logged_in'] = False
if 'username' not in st.session_state: st.session_state['username'] = ""

# Логотип и анаграмма
st.markdown('<h1 class="main-title">🌊 FLOWV</h1>', unsafe_allow_html=True)
st.caption("⚡ **F**lexible  **L**ocal  **O**pen  **W**eb  **V**iew")
st.markdown("---")

# --- БОКОВАЯ ПАНЕЛЬ ---
with st.sidebar:
    if not st.session_state['logged_in']:
        st.markdown("### 🔑 Вход в систему")
        u = st.text_input("Логин", key="lin_u")
        p = st.text_input("Пароль", type="password", key="lin_p")
        if st.button("Войти", use_container_width=True, type="primary"):
            if bg.check_login(u, p):
                st.session_state['logged_in'], st.session_state['username'] = True, u
                st.rerun()
            else: st.error("Неверный логин или пароль")
        
        st.markdown("---")
        st.markdown("### 📝 Создать аккаунт")
        ru = st.text_input("Новое Имя")
        rp = st.text_input("Новый Пароль", type="password")
        if st.button("Зарегистрироваться", use_container_width=True):
            if ru and rp and bg.register_user(ru, rp): st.success("Аккаунт создан! Войдите.")
            else: st.error("Имя занято или пусто")
    else:
        st.markdown(f"### 🟢 Профиль: **{st.session_state['username']}**")
        
        # Гости (ОК стиль) в красивом меню
        st.markdown("#### 👁️ Гости вашей страницы")
        conn = sqlite3.connect(bg.DB_PATH)
        c = conn.cursor()
        c.execute("SELECT visitor, timestamp FROM guests WHERE host = ? ORDER BY timestamp DESC LIMIT 3", (st.session_state['username'],))
        guests = c.fetchall()
        conn.close()
        if guests:
            for g_name, g_time in guests: 
                st.markdown(f"💬 **{g_name}** заглядывал в `{g_time[11:16]}`")
        else:
            st.caption("Пока гостей не было")
            
        st.markdown("     ")
        if st.button("Выйти из аккаунта", use_container_width=True):
            st.session_state['logged_in'], st.session_state['username'] = False, ""
            st.rerun()

# --- МУЗЫКАЛЬНЫЙ ПЛЕЕР ---
music_files = [f for f in os.listdir('music') if f.endswith('.mp3')]
if music_files:
    with st.expander("🎵 Открыть музыкальный плеер", expanded=False):
        track = st.selectbox("Выберите трек:", music_files)
        st.audio(os.path.join('music', track))

# --- ОСНОВНОЙ БЛОК ПРИЛОЖЕНИЯ ---
if st.session_state['logged_in']:
    tab1, tab2 = st.tabs(["📋 Лента обновлений", "💬 Личные диалоги"])
    
    # --- ВХОДЯЩАЯ ЛЕНТА ---
    with tab1:
        f_mode = st.radio("Режим отображения:", ["Все публикации", "Только подписки"], horizontal=True, label_visibility="collapsed")
        
        # Красивая минималистичная форма нового поста
        with st.get_container():
            txt = st.text_area("Поделитесь мыслями...", max_chars=300, label_visibility="collapsed", placeholder="Что у вас нового?")
            img = st.text_input("Вставьте URL картинки (если нужно)", placeholder="http://example.com")
            if st.button("Опубликовать во FLOWV", type="primary", use_container_width=True):
                if txt.strip(): 
                    bg.add_post(st.session_state['username'], txt, img if img.strip() else None)
                    st.rerun()
        st.markdown("###")
        
        # Рендеринг постов
        for post in bg.get_feed_data(filter_by_following=(f_mode=="Только подписки"), current_user=st.session_state['username']):
            bg.log_visit(post['author'], st.session_state['username'])
            
            # HTML шаблон карточки
            st.markdown(f"""
            <div class="post-card">
                <div class="post-header">
                    <span class="post-author">👤 {post['author']}</span>
                    <span class="post-time">⏱ {post['time'][11:16]}</span>
                </div>
                <div class="post-content">{post['content']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            # Элементы управления внутри контейнера карточки
            with st.container():
                if post['img']:
                    try: st.image(post['img'], use_container_width=True)
                    except: pass
                
                col_f, col_l, col_dl = st.columns([2, 1, 1])
                
                # Кнопка подписки (ВК стиль)
                if post['author'] != st.session_state['username']:
                    f_lbl = "✅ Вы подписаны" if post['is_following'] else "➕ Подписаться"
                    if col_f.button(f_lbl, key=f"f_{post['id']}", use_container_width=True): 
                        bg.toggle_follow(st.session_state['username'], post['author'])
                        st.rerun()
                
                # Лайки/дизлайки
                l_lbl = f"❤️ {post['likes'][0]}" if post['user_react'] == 'like' else f"🤍 {post['likes'][0]}"
                dl_lbl = f"👎 {post['dislikes'][0]}" if post['user_react'] == 'dislike' else f"🖤 {post['dislikes'][0]}"
                
                if col_l.button(l_lbl, key=f"l_{post['id']}", use_container_width=True): 
                    bg.set_reaction(st.session_state['username'], post['id'], 'like'); st.rerun()
                if col_col_dl := col_dl.button(dl_lbl, key=f"dl_{post['id']}", use_container_width=True): 
                    bg.set_reaction(st.session_state['username'], post['id'], 'dislike'); st.rerun()
                
                # Вывод комментариев
                for c_auth, c_txt in post['comments']:
                    st.markdown(f'<div class="comment-block"><b>{c_auth}</b>: {c_txt}</div>', unsafe_allow_html=True)
                
                # Форма отправки коммента
                with st.form(key=f"c_f_{post['id']}", clear_on_submit=True):
                    c_t = st.text_input("Оставить комментарий...", label_visibility="collapsed", placeholder="Написать комментарий...")
                    if st.form_submit_button("Отправить") and c_t.strip(): 
                        bg.add_comment(post['id'], st.session_state['username'], c_t)
                        st.rerun()
            st.markdown("<br>", unsafe_allow_html=True)

    # --- ЛИЧНЫЕ СООБЩЕНИЯ ---
    with tab2:
        all_users = [u[0] for u in bg.get_all_users() if u[0] != st.session_state['username']]
        if all_users:
            chat_with = st.selectbox("Выберите собеседника:", all_users)
            st.markdown(f"### 💬 Чат с **{chat_with}**")
            
            chat_box = st.container(height=300, border=True)
            for snd, msg, tm in bg.get_direct_messages(st.session_state['username'], chat_with):
                side = "Вы" if snd == st.session_state['username'] else snd
                chat_box.markdown(f"`{tm[11:16]}` **{side}**: {msg}")
                
            with st.form(key="dm_form", clear_on_submit=True):
                dm_t = st.text_input("Напишите сообщение...", placeholder="Ваше сообщение...")
                if st.form_submit_button("Отправить 🚀") and dm_t.strip():
                    bg.send_direct_message(st.session_state['username'], chat_with, dm_t)
                    st.rerun()
        else:
            st.info("Вы пока единственный пользователь в сети. Некому писать.")
else:
    st.info("💡 Пожалуйста, авторизуйтесь или создайте аккаунт на панели слева, чтобы войти в сеть FLOWV.")
