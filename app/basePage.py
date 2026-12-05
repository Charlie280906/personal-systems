# IMPORTS
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="My App", 
    page_icon="static/apple-touch-icon.png"
    )

components.html(
    """
    <script>
    const doc = window.parent.document;
    let link = doc.querySelector("link[rel='apple-touch-icon']");
    if (!link) {
        link = doc.createElement('link');
        link.rel = 'apple-touch-icon';
        doc.head.appendChild(link);
    }
    link.href = '/app/static/apple-touch-icon.png';
    </script>
    """,
    height=0,
)


# DEFINE YOUR APPLICATION PAGES
pages = [
    st.Page("homePage.py", title="Home", icon=":material/home:"),
    st.Page("brainBoard.py", title="Brain Board", icon=":material/developer_board:"),
    st.Page("finances.py", title="Financial portfolio", icon=":material/account_balance:"),
    st.Page("recipeBook.py", title="Recipe Book", icon=":material/kitchen:"),
    st.Page("cvBuilder.py", title="CV Builder", icon=":material/work_history:")
]


# --------------------------------
# 2. CONTROL NAVIGATION VISIBILITY
# --------------------------------

if st.user.is_logged_in:
    pg = st.navigation(pages, position="sidebar")
else:
    pg = st.navigation(pages, position="hidden")


# --------------------------------
# 3. AUTHENTICATION PAGE
# --------------------------------

if not st.user.is_logged_in:

    st.markdown(
        "<h1 style='text-align: center;'>Welcome to Personal Systems</h1>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<h4 style='text-align: center;'>Please log in to get started...</h4>",
        unsafe_allow_html=True,
    )

    st.write(" ")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.button(
            "Log in with Google",
            use_container_width=True,
            on_click=st.login
        )

    st.stop()


# --------------------------------
# 4. USER PROFILE
# --------------------------------


col1, col2 = st.sidebar.columns([2,4])
col1.image(st.user.picture, width = 60)
col2.subheader(st.user.name)


st.sidebar.button(
    "Log out", use_container_width=True,
    on_click=st.logout, icon=":material/logout:"
)


# --------------------------------
# 5. RUN APPLICATION
# --------------------------------

pg.run()
