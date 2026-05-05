import streamlit as st
from auth import login_user

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Inventory Dashboard",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS – colorful & vibrant theme ────────────────────────────────────
st.markdown("""
<style>
/* Sidebar gradient */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
}
[data-testid="stSidebar"] * {
    color: #e0e0e0 !important;
}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] h1, h2, h3 {
    color: #ffffff !important;
}

/* Metric cards */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 12px;
    padding: 16px;
    color: white !important;
    box-shadow: 0 4px 15px rgba(102,126,234,0.4);
}
[data-testid="metric-container"] * { color: white !important; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    color: white !important;
    border: none;
    border-radius: 8px;
    padding: 10px 24px;
    font-weight: 600;
    transition: transform 0.2s, box-shadow 0.2s;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(245,87,108,0.4);
}

/* Page title */
h1 { color: #0f3460 !important; }
h2, h3 { color: #16213e !important; }

/* Dataframe */
[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }

/* Success / Error */
.stSuccess { border-left: 4px solid #00d2ff; }
.stError   { border-left: 4px solid #f5576c; }
</style>
""", unsafe_allow_html=True)

# ── Session state defaults ────────────────────────────────────────────────────
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = None

# ── Role → allowed pages mapping ─────────────────────────────────────────────
ROLE_PAGES = {
    "admin":   ["🏠 Dashboard", "👥 Customers", "📦 Inventory",
                "🛒 Sales", "📋 Orders", "🏭 Suppliers", "🚚 Purchase"],
    "manager": ["🏠 Dashboard", "👥 Customers", "📦 Inventory",
                "🛒 Sales", "📋 Orders", "🏭 Suppliers"],
    "staff":   ["🏠 Dashboard", "📦 Inventory", "📋 Orders"],
}

# ── Login screen ─────────────────────────────────────────────────────────────
if not st.session_state.logged_in:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.markdown("""
        <div style='text-align:center; padding: 40px 0 20px 0;'>
            <span style='font-size:56px;'>📦</span>
            <h1 style='color:#0f3460; margin:10px 0 4px 0;'>Inventory Dashboard</h1>
            <p style='color:#888; margin:0;'>Sign in to continue</p>
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            email    = st.text_input("📧 Email", placeholder="you@example.com")
            password = st.text_input("🔒 Password", type="password", placeholder="••••••••")

            if st.button("Login", use_container_width=True):
                if not email or not password:
                    st.warning("Please enter both email and password.")
                else:
                    user = login_user(email.strip(), password)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user = user
                        st.success(f"Welcome back, {user.get('name', 'User')}! 🎉")
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")
    st.stop()

# ── Sidebar ───────────────────────────────────────────────────────────────────
user = st.session_state.user
role = user["role"]

with st.sidebar:
    st.markdown(f"""
    <div style='text-align:center; padding:20px 0 10px 0;'>
        <span style='font-size:40px;'>👤</span>
        <h3 style='margin:8px 0 2px 0;'>{user['name']}</h3>
        <span style='background:#f5576c; color:white; padding:3px 12px;
                     border-radius:20px; font-size:12px; font-weight:700;'>
            {role.upper()}
        </span>
    </div>
    <hr style='border-color:#ffffff22; margin:10px 0;'>
    """, unsafe_allow_html=True)

    pages = ROLE_PAGES.get(role, ["🏠 Dashboard"])
    page  = st.selectbox("Navigation", pages, label_visibility="collapsed")

    st.markdown("<hr style='border-color:#ffffff22; margin:10px 0;'>", unsafe_allow_html=True)
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user      = None
        st.rerun()

# ── Page routing ──────────────────────────────────────────────────────────────
if page == "🏠 Dashboard":
    from pages.dashboard import show_dashboard
    show_dashboard(role)

elif page == "👥 Customers":
    from pages.customers import show_customers
    show_customers(role)

elif page == "📦 Inventory":
    from pages.inventory import show_inventory
    show_inventory(role)

elif page == "🛒 Sales":
    from pages.sales import show_sales
    show_sales(role)

elif page == "📋 Orders":
    from pages.orders import show_orders
    show_orders(role)

elif page == "🏭 Suppliers":
    from pages.suppliers import show_suppliers
    show_suppliers(role)

elif page == "🚚 Purchase":
    from pages.purchase import show_purchase
    show_purchase(role)
