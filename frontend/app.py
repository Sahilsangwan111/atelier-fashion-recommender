"""Streamlit frontend for the fashion recommendation system — Dark Luxury Atelier."""

import io
import os
import urllib.parse
import hashlib

import requests
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

try:
    _secrets_backend = st.secrets.get("BACKEND_URL", None) if hasattr(st, "secrets") else None
except Exception:
    _secrets_backend = None
DEFAULT_BACKEND = _secrets_backend or os.environ.get("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Dark Luxury Atelier",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Initialize session state for selected fitting room item & wishlist
if "selected_item" not in st.session_state:
    st.session_state.selected_item = None
if "wishlist" not in st.session_state:
    st.session_state.wishlist = set()
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "NEW ARRIVALS"

# ---------- Dark Luxury CSS & Theme ----------
DARK_LUXURY_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');

:root {
    --bg-obsidian: #0B0B0D;
    --card-surface: #141417;
    --card-hover: #1A1A1F;
    --border-subtle: #26262C;
    --border-highlight: #3A3A42;
    --text-primary: #F5F5F7;
    --text-secondary: #8E8E93;
    --accent-amber: #E07A3C;
    --accent-amber-hover: #F08C4C;
    --radius-card: 16px;
    --shadow-luxury: 0 12px 36px rgba(0, 0, 0, 0.6);
}

/* Main background */
.stApp {
    background-color: var(--bg-obsidian) !important;
    font-family: 'Plus Jakarta Sans', sans-serif, -apple-system, BlinkMacSystemFont !important;
    color: var(--text-primary) !important;
}

/* Hide streamlit default header, footer & chrome */
header[data-testid="stHeader"],
footer,
#MainMenu {
    visibility: hidden !important;
    display: none !important;
}

/* Top Navbar */
.atelier-navbar {
    position: sticky;
    top: 0;
    z-index: 999;
    background: rgba(11, 11, 13, 0.92);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid #222226;
    padding: 1.1rem 2.5rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: -1rem -1rem 2rem -1rem;
}
.nav-links {
    display: flex;
    gap: 2rem;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 1.5px;
    color: var(--text-secondary);
}
.nav-links span:hover, .nav-links span.active {
    color: var(--accent-amber);
    cursor: pointer;
}
.brand-logo {
    font-size: 1.35rem;
    font-weight: 700;
    letter-spacing: 4px;
    color: var(--text-primary);
    text-transform: uppercase;
}
.brand-logo span {
    color: var(--accent-amber);
}
.nav-right {
    display: flex;
    gap: 1.25rem;
    align-items: center;
    font-size: 0.85rem;
    color: var(--text-secondary);
}
.wishlist-badge {
    background: var(--accent-amber);
    color: #0B0B0D;
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 10px;
    margin-left: 4px;
}

/* Typography override */
.stApp p, .stApp span, .stApp div, .stApp label,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
    color: var(--text-primary) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

/* Cards & Panels */
.dark-card {
    background: var(--card-surface);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-card);
    padding: 1.75rem;
    box-shadow: var(--shadow-luxury);
}

/* Fitting Room Sidebar Card */
.fitting-room-panel {
    background: var(--card-surface);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-card);
    padding: 1.5rem;
    position: relative;
    box-shadow: var(--shadow-luxury);
}
.fitting-room-frame {
    background: #0F0F12;
    border: 2px dashed #32323A;
    border-radius: 12px;
    min-height: 380px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 1rem;
    position: relative;
    overflow: hidden;
    transition: all 0.3s ease;
}
.fitting-room-frame:hover {
    border-color: var(--accent-amber);
    box-shadow: 0 0 20px rgba(224, 122, 60, 0.15);
}

/* Upload zone */
.upload-dropzone {
    background: #18181C;
    border: 1px dashed #32323A;
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
    margin-top: 1rem;
}

/* Streamlit Inputs in Dark Theme */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stNumberInput > div > div > input {
    background-color: #18181C !important;
    border: 1px solid var(--border-subtle) !important;
    color: var(--text-primary) !important;
    border-radius: 10px !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: var(--accent-amber) !important;
    box-shadow: 0 0 0 1px var(--accent-amber) !important;
}
.stSelectbox > div > div {
    background-color: #18181C !important;
    border: 1px solid var(--border-subtle) !important;
    color: var(--text-primary) !important;
    border-radius: 10px !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #E07A3C 0%, #C45F22 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    letter-spacing: 0.5px !important;
    padding: 0.6rem 1.2rem !important;
    transition: transform 0.2s ease, opacity 0.2s ease !important;
}
.stButton > button:hover {
    opacity: 0.9;
    transform: translateY(-1px);
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background-color: var(--card-surface) !important;
    border-right: 1px solid var(--border-subtle);
}

/* Footer */
.atelier-footer {
    text-align: center;
    padding: 3rem 0 1.5rem 0;
    color: var(--text-secondary);
    font-size: 0.85rem;
    letter-spacing: 1px;
    border-top: 1px solid var(--border-subtle);
    margin-top: 3rem;
}

/* Mobile responsiveness — max-width 768px */
@media (max-width: 768px) {
    /* Prevent horizontal scroll */
    html, body, .stApp {
        overflow-x: hidden !important;
        max-width: 100% !important;
    }
    /* Navbar: stack on mobile, tighter padding */
    .atelier-navbar {
        padding: 0.9rem 1rem !important;
        margin: -0.75rem -0.75rem 1.5rem -0.75rem !important;
        flex-direction: column !important;
        gap: 0.75rem !important;
        align-items: stretch !important;
    }
    .nav-links {
        gap: 0.7rem !important;
        font-size: 0.7rem !important;
        flex-wrap: wrap !important;
        justify-content: center !important;
    }
    .nav-right {
        gap: 0.6rem !important;
        font-size: 0.75rem !important;
        justify-content: center !important;
        width: 100% !important;
    }
    .brand-logo {
        font-size: 1.1rem !important;
        text-align: center !important;
        width: 100% !important;
    }
    /* Cards & panels */
    .dark-card, .fitting-room-panel, .fitting-room-frame {
        padding: 1rem !important;
        border-radius: 12px !important;
    }
    .fitting-room-frame {
        min-height: 280px !important;
    }
    /* Upload zone */
    .upload-dropzone {
        padding: 0.75rem !important;
    }
    /* Buttons full width on mobile */
    .stButton > button {
        width: 100% !important;
        padding: 0.7rem 1rem !important;
    }
    /* Typography scales down */
    .stApp p, .stApp span, .stApp div, .stApp label,
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
        font-size: 0.9rem !important;
    }
    /* Sidebar inputs full width */
    [data-testid="stSidebar"] .stTextInput > div > div > input,
    [data-testid="stSidebar"] .stSelectbox > div > div {
        width: 100% !important;
    }
}
</style>
"""

st.markdown(DARK_LUXURY_CSS, unsafe_allow_html=True)

# ---------- Top Navbar ----------
st.markdown(
    """
    <div class="atelier-navbar">
        <div class="nav-links">
            <span class="active">HOME</span>
            <span>SHOP</span>
            <span>NEW ARRIVALS</span>
            <span>SALE</span>
        </div>
        <div class="brand-logo">ATELIER <span>STUDIO</span></div>
        <div class="nav-right">
            <span>⚙️ Settings</span>
            <span>Wishlist <span class="wishlist-badge">0</span></span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------- Sidebar Settings Drawer ----------
with st.sidebar:
    st.markdown("### ⚙️ Atelier Settings")
    backend_url = st.text_input("Backend URL", value=DEFAULT_BACKEND)
    top_k = st.slider("Top-K (Candidates)", min_value=1, max_value=30, value=5)
    diverse_colors = st.toggle("Diverse Color Combinations", value=True)
    category_filter = st.text_input("Category Filter", value="").strip() or None
    text_query = st.text_input("Hybrid Text Query", value="").strip() or None
    include_caption = st.toggle("Generate BLIP Caption", value=False)

    st.markdown("---")
    if st.button("Check Backend Health", use_container_width=True):
        try:
            r = requests.get(f"{backend_url}/health", timeout=5)
            if r.status_code == 200:
                info = r.json()
                if info.get("status") == "ok":
                    st.success(f"✅ Online — {info.get('indexed_items', 0)} items indexed")
                else:
                    st.warning(f"⚠️ {info.get('status')} — {info.get('message', '')}")
            else:
                st.error(f"Error {r.status_code}")
        except Exception as e:
            st.error(f"❌ Cannot connect: {e}")

# ---------- Layout: Two Main Panels (Fitting Room + New Arrivals Grid) ----------
col_left, col_right = st.columns([1, 1.6], gap="large")

with col_left:
    st.markdown('<div class="fitting-room-panel">', unsafe_allow_html=True)
    st.markdown("### 🏛️ Virtual Fitting Room")
    st.markdown("<p style='color: #8E8E93; font-size: 0.85rem; margin-bottom: 1rem;'>Upload an outfit or active look to curate matching luxury pieces.</p>", unsafe_allow_html=True)

    # Fitting Room Studio Frame
    uploaded_file = st.file_uploader("Upload look", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")

    user_img = None
    if uploaded_file is not None:
        try:
            user_img = Image.open(uploaded_file).convert("RGB")
        except Exception:
            st.error("Failed to load image.")

    # Render frame content
    if st.session_state.selected_item:
        sel = st.session_state.selected_item
        sel_img_url = sel.get("image_url", "")
        sel_title = sel.get("title", "Selected Piece")
        sel_price = sel.get("price", "N/A")
        sel_cat = sel.get("category", "")
        sel_color = sel.get("color", "")
        sel_sim = sel.get("similarity_pct", "")

        st.markdown(
            f"""
            <div class="fitting-room-frame" style="border-color: #E07A3C; background: #121216;">
                <img src="{sel_img_url}" style="max-height: 240px; object-fit: contain; border-radius: 8px; margin-bottom: 0.75rem;" />
                <div style="font-weight: 600; font-size: 0.95rem; color: #F5F5F7;">{sel_title}</div>
                <div style="font-size: 0.78rem; color: #8E8E93; margin-top: 0.2rem;">{sel_cat.capitalize()} · {sel_color.capitalize()} · ${sel_price}</div>
                <div style="background: rgba(224,122,60,0.15); color: #E07A3C; font-size: 0.75rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; margin-top: 0.5rem;">Active Fitting Room Item ({sel_sim})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif user_img is not None:
        # Show uploaded image inside studio frame
        buf_prev = io.BytesIO()
        user_img.save(buf_prev, format="JPEG")
        import base64
        b64_img = base64.b64encode(buf_prev.getvalue()).decode()
        st.markdown(
            f"""
            <div class="fitting-room-frame" style="border-color: #E07A3C;">
                <img src="data:image/jpeg;base64,{b64_img}" style="max-height: 260px; object-fit: contain; border-radius: 8px;" />
                <div style="font-size: 0.85rem; color: #E07A3C; margin-top: 0.75rem; font-weight: 600;">✨ Active Look Loaded in Studio</div>
                <div style="font-size: 0.75rem; color: #8E8E93; margin-top: 0.2rem;">Drag a product here or click Try On to wear it</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="fitting-room-frame">
                <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">✨</div>
                <div style="font-size: 0.95rem; font-weight: 600; color: #F5F5F7;">No Look Loaded</div>
                <div style="font-size: 0.8rem; color: #8E8E93; margin-top: 0.3rem; max-width: 260px; line-height: 1.4;">
                    Drag a product here or click Try On, or upload an outfit photo below.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    get_recs_clicked = st.button("Curate Recommendations", type="primary", use_container_width=True, disabled=(user_img is None))
    st.markdown('</div>', unsafe_allow_html=True)


with col_right:
    st.markdown('<div class="dark-card">', unsafe_allow_html=True)
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem;">
            <div>
                <h3 style="margin: 0; font-size: 1.2rem; font-weight: 700; letter-spacing: 0.5px;">New Arrivals</h3>
                <span style="font-size: 0.78rem; color: #8E8E93;">5 curated luxury recommendations</span>
            </div>
            <div style="display: flex; gap: 0.5rem; align-items: center;">
                <span style="background: rgba(224,122,60,0.12); color: #E07A3C; border: 1px solid rgba(224,122,60,0.3); font-size: 0.7rem; font-weight: 600; padding: 4px 10px; border-radius: 20px;">Diverse Colors</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Fetch recommendations if triggered or if we have session recommendations
    recommendations = []
    caption_text = None

    if user_img is not None and get_recs_clicked:
        with st.spinner("Curating luxury collection..."):
            try:
                buf = io.BytesIO()
                user_img.save(buf, format="JPEG")
                buf.seek(0)
                files = {"image": (uploaded_file.name, buf, uploaded_file.type or "image/jpeg")}
                data = {
                    "top_k": top_k,
                    "include_caption": str(include_caption).lower(),
                }
                if category_filter:
                    data["category"] = category_filter
                if text_query:
                    data["text_query"] = text_query

                resp = requests.post(f"{backend_url}/recommend", files=files, data=data, timeout=300)
                if resp.status_code == 200:
                    res_json = resp.json()
                    caption_text = res_json.get("query_caption")
                    recs_raw = res_json.get("recommendations", [])

                    # Diverse color filtering
                    if diverse_colors and recs_raw:
                        seen_c = set()
                        div_list = []
                        for r in recs_raw:
                            c_val = (r.get("color") or "unknown").lower()
                            if c_val not in seen_c:
                                seen_c.add(c_val)
                                div_list.append(r)
                            if len(div_list) >= 5:
                                break
                        if len(div_list) < 5:
                            for r in recs_raw:
                                if r not in div_list:
                                    div_list.append(r)
                                    if len(div_list) >= 5:
                                        break
                        recommendations = div_list
                    else:
                        recommendations = recs_raw[:5]
                    st.session_state.recommendations = recommendations
                    st.session_state.caption_text = caption_text
                else:
                    st.error(f"Backend error {resp.status_code}: {resp.text}")
            except Exception as e:
                st.error(f"Connection error: {e}")
    elif "recommendations" in st.session_state:
        recommendations = st.session_state.recommendations
        caption_text = st.session_state.get("caption_text")

    if caption_text:
        st.markdown(f"<div style='background: #18181C; border: 1px solid #26262C; border-radius: 10px; padding: 0.75rem 1rem; margin-bottom: 1rem; font-style: italic; color: #8E8E93; font-size: 0.85rem;'>📝 {caption_text}</div>", unsafe_allow_html=True)

    if not recommendations:
        # Fallback placeholder items so grid always looks pristine & luxurious
        recommendations = [
            {"title": "Structured Wool Blazer", "category": "blazer", "color": "black", "price": 480, "similarity": 0.94, "filename": "placeholder1.jpg"},
            {"title": "Silk Midi Slip Dress", "category": "dress", "color": "amber", "price": 320, "similarity": 0.89, "filename": "placeholder2.jpg"},
            {"title": "Tailored Pleated Trousers", "category": "pants", "color": "navy", "price": 260, "similarity": 0.85, "filename": "placeholder3.jpg"},
            {"title": "Cashmere Crewneck Knit", "category": "sweater", "color": "beige", "price": 340, "similarity": 0.82, "filename": "placeholder4.jpg"},
            {"title": "Asymmetric Wrap Skirt", "category": "skirt", "color": "emerald", "price": 290, "similarity": 0.79, "filename": "placeholder5.jpg"},
        ]

    # Build interactive 3-column HTML grid with 3D moving tilt effect & Try On / Wishlist actions
    cards_html_parts = []
    for idx, rec in enumerate(recommendations[:5]):
        fname = rec.get("filename", "")
        img_endpoint = f"{backend_url}/images/{fname}" if fname and not fname.startswith("placeholder") else "https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=600&auto=format&fit=crop&q=80"
        title = str(rec.get("title", "Luxury Garment")).replace("'", "\\'")
        category = str(rec.get("category", "fashion")).capitalize()
        color = str(rec.get("color", "neutral")).capitalize()

        # Price fallback: "Curated Pick" when missing/zero
        raw_price = rec.get("price", None)
        try:
            pval = float(raw_price)
        except (TypeError, ValueError):
            pval = 0.0
        if pval and pval > 0:
            price_display = f"${pval:.0f}"
            price_raw = f"{pval:.0f}"
            price_note = ""
            is_catalog = False
        else:
            price_display = "Curated Pick"
            price_raw = "catalog"
            price_note = ' <span class="price-note">(catalog)</span>'
            is_catalog = True
        # Also flag placeholder filenames as catalog previews
        if fname.startswith("placeholder"):
            is_catalog = True

        sim = rec.get("similarity", 0.88)
        try:
            sim_pct = f"{float(sim or 0.88) * 100:.0f}%"
        except:
            sim_pct = "88%"

        color_hex = {
            "red": "#DC3232", "blue": "#3264DC", "green": "#3CB45A",
            "yellow": "#F0D23C", "black": "#1E1E1E", "white": "#F5F5F5",
            "pink": "#E682BE", "navy": "#14285A", "grey": "#808080",
            "gray": "#808080", "brown": "#8B4513", "orange": "#FF8C00",
            "purple": "#800080", "beige": "#F5F5DC", "amber": "#E07A3C",
            "emerald": "#2E8B57"
        }.get(color.lower(), "#E07A3C")

        catalog_pill = '<span class="catalog-pill">Catalog Preview</span>' if is_catalog else ""

        cards_html_parts.append(f"""
        <div class="prod-card" data-index="{idx}"
             onclick="selectCard('{title}', '{img_endpoint}', '{price_raw}', '{category}', '{color}', '{sim_pct}')"
             data-title="{title}"
             data-img="{img_endpoint}"
             data-price="{price_raw}"
             data-category="{category}"
             data-color="{color}"
             data-sim="{sim_pct}">
            <div class="card-header-badges">
                <button class="wishlist-btn" onclick="event.stopPropagation(); toggleWishlist({idx})">♥</button>
                <div class="score-badge">★ {sim_pct}</div>
                {catalog_pill}
            </div>
            <div class="card-img-wrap">
                <img src="{img_endpoint}" alt="{title}" class="card-img" />
            </div>
            <div class="card-info">
                <div class="prod-title">{title}</div>
                <div class="prod-meta">
                    <span class="color-dot" style="background: {color_hex};"></span>
                    {category} · {color}
                </div>
                <div class="card-footer-row">
                    <span class="prod-price">{price_display}{price_note}</span>
                    <button class="bag-btn" onclick="event.stopPropagation(); openQuickShop('{title}', '{img_endpoint}', '{price_raw}', '{category}', '{color}', '{sim_pct}')"> bag </button>
                </div>
            </div>
        </div>
        """)

    grid_template = """
    <style>
    .grid-wrap {
        padding: 18px 8px 28px 8px;
        box-sizing: border-box;
    }
    .grid-container {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 1.25rem;
    }
    .prod-card {
        background: #18181C;
        border: 1px solid #26262C;
        border-radius: 14px;
        padding: 1rem;
        position: relative;
        transition: transform 0.25s cubic-bezier(0.25, 1, 0.5, 1), box-shadow 0.25s ease, border-color 0.25s ease;
        perspective: 1000px;
        cursor: pointer;
        box-sizing: border-box;
    }
    .prod-card:active {
        transform: scale(0.98);
    }
    .prod-card.active-card {
        border-color: #E07A3C;
        box-shadow: 0 0 24px rgba(224, 122, 60, 0.25);
    }
    .prod-card:hover {
        transform: translateY(-6px) scale(1.02);
        border-color: #E07A3C;
        box-shadow: 0 16px 32px rgba(0, 0, 0, 0.7), 0 0 15px rgba(224, 122, 60, 0.2);
    }
    .card-header-badges {
        position: absolute;
        top: 1rem;
        left: 1rem;
        right: 1rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        z-index: 10;
        pointer-events: none;
    }
    .wishlist-btn {
        background: rgba(20, 20, 23, 0.85);
        border: 1px solid #32323A;
        color: #8E8E93;
        width: 32px;
        height: 32px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        pointer-events: auto;
        font-size: 1rem;
        transition: all 0.2s ease;
    }
    .wishlist-btn:hover, .wishlist-btn.active {
        color: #E07A3C;
        border-color: #E07A3C;
        background: rgba(224, 122, 60, 0.15);
    }
    .score-badge {
        background: rgba(20, 20, 23, 0.85);
        border: 1px solid #32323A;
        color: #E07A3C;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 4px 8px;
        border-radius: 8px;
        backdrop-filter: blur(4px);
    }
    .card-img-wrap {
        width: 100%;
        max-height: 165px;
        height: auto;
        border-radius: 10px;
        overflow: hidden;
        background: #1A1A1F;
        margin-bottom: 0.85rem;
        display: flex;
        align-items: center;
        justify-content: center;
        box-sizing: border-box;
    }
    .card-img {
        max-width: 100%;
        max-height: 165px;
        width: auto;
        height: auto;
        object-fit: contain;
        image-rendering: -webkit-optimize-contrast;
        image-rendering: crisp-edges;
        transition: transform 0.5s ease;
        box-sizing: border-box;
    }
    .prod-card:hover .card-img {
        transform: scale(1.05);
    }
    .catalog-pill {
        position: absolute;
        bottom: 0.5rem;
        left: 1rem;
        background: rgba(0, 0, 0, 0.55);
        backdrop-filter: blur(4px);
        color: #8E8E93;
        font-size: 0.62rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 4px;
        border: 1px solid rgba(255,255,255,0.08);
        z-index: 12;
        pointer-events: none;
    }
    .card-info {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }
    .prod-title {
        font-size: 0.9rem;
        font-weight: 600;
        color: #F5F5F7;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .prod-meta {
        font-size: 0.75rem;
        color: #8E8E93;
        display: flex;
        align-items: center;
        gap: 0.35rem;
    }
    .color-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        display: inline-block;
        border: 1px solid rgba(255,255,255,0.2);
    }
    .card-footer-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: 0.5rem;
    }
    .prod-price {
        font-size: 0.95rem;
        font-weight: 700;
        color: #F5F5F7;
    }
    .price-note {
        font-size: 0.65rem;
        color: #8E8E93;
        font-weight: 500;
        margin-left: 4px;
    }
    .bag-btn {
        background: #E07A3C;
        color: #0B0B0D;
        border: none;
        width: 34px;
        height: 34px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        font-weight: 700;
        font-size: 0.8rem;
        transition: background 0.2s ease, transform 0.2s ease;
        pointer-events: auto;
    }
    .bag-btn:hover {
        background: #F08C4C;
        transform: scale(1.08);
    }
    @media(max-width: 900px) {
        .grid-container { grid-template-columns: repeat(2, 1fr); }
    }
    @media (max-width: 768px) {
        .grid-container {
            grid-template-columns: 1fr !important;
            gap: 0.85rem !important;
        }
        .grid-wrap {
            padding: 10px 6px 18px 6px !important;
        }
        .prod-card {
            padding: 0.85rem !important;
            border-radius: 12px !important;
        }
        .card-img-wrap {
            max-height: 140px !important;
        }
        .card-img {
            max-height: 140px !important;
        }
        /* Quick Shop drawer full width on mobile */
        #quick-shop-panel {
            max-width: 100% !important;
            width: 100% !important;
            right: 0 !important;
            border-left: none !important;
            border-right: 1px solid #26262C !important;
        }
        #quick-shop-drawer.open #quick-shop-panel {
            transform: translateX(0) !important;
        }
    }

    /* Quick Shop Drawer */
    #quick-shop-drawer {
        position: fixed;
        inset: 0;
        z-index: 1000;
        display: none;
        flex-direction: column;
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    #quick-shop-backdrop {
        position: absolute;
        inset: 0;
        background: rgba(0, 0, 0, 0.6);
        backdrop-filter: blur(8px);
    }
    #quick-shop-panel {
        position: absolute;
        right: 0;
        top: 0;
        bottom: 0;
        width: 100%;
        max-width: 420px;
        background: #141417;
        border-left: 1px solid #26262C;
        box-shadow: -12px 0 36px rgba(0, 0, 0, 0.7);
        display: flex;
        flex-direction: column;
        transform: translateX(100%);
        transition: transform 0.35s cubic-bezier(0.25, 1, 0.5, 1);
        box-sizing: border-box;
    }
    #quick-shop-drawer.open #quick-shop-panel {
        transform: translateX(0);
    }
    .qs-header {
        padding: 1.25rem;
        border-bottom: 1px solid #26262C;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .qs-title {
        font-weight: 700;
        color: #F5F5F7;
        font-size: 1rem;
    }
    .qs-close {
        background: transparent;
        border: none;
        color: #8E8E93;
        font-size: 1.2rem;
        cursor: pointer;
    }
    .qs-body {
        flex: 1;
        overflow-y: auto;
        padding: 1.25rem;
        box-sizing: border-box;
    }
    .qs-item-img {
        width: 100%;
        height: 220px;
        object-fit: contain;
        image-rendering: -webkit-optimize-contrast;
        background: #1A1A1F;
        border-radius: 10px;
        margin-bottom: 0.75rem;
        display: block;
    }
    .qs-item-title {
        font-weight: 700;
        color: #F5F5F7;
        font-size: 0.95rem;
        margin: 0 0 0.25rem 0;
    }
    .qs-item-meta {
        font-size: 0.78rem;
        color: #8E8E93;
        margin-bottom: 1rem;
    }
    .qs-item-price {
        font-size: 1rem;
        font-weight: 700;
        color: #E07A3C;
        margin-bottom: 1rem;
    }
    .qs-links {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }
    .qs-link {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.6rem 0.8rem;
        background: #18181C;
        border: 1px solid #26262C;
        border-radius: 10px;
        color: #E07A3C !important;
        text-decoration: none !important;
        font-size: 0.8rem;
        font-weight: 600;
        transition: background 0.15s ease;
    }
    .qs-link:hover {
        background: #1A1A1F;
    }
    .qs-copy {
        margin-top: 1rem;
        padding: 0.55rem 1rem;
        background: transparent;
        border: 1px solid #32323A;
        color: #8E8E93;
        border-radius: 10px;
        cursor: pointer;
        font-size: 0.8rem;
        transition: all 0.15s ease;
    }
    .qs-copy:hover {
        border-color: #E07A3C;
        color: #E07A3C;
    }
    </style>

    <div class="grid-wrap">
        <div class="grid-container">
            __CARDS__
        </div>
    </div>

    <div id="quick-shop-drawer">
        <div id="quick-shop-backdrop" onclick="closeQuickShop()"></div>
        <div id="quick-shop-panel">
            <div class="qs-header">
                <div class="qs-title">Quick Shop</div>
                <button class="qs-close" onclick="closeQuickShop()">&times;</button>
            </div>
            <div class="qs-body">
                <img id="qs-img" class="qs-item-img" alt="" />
                <div id="qs-title" class="qs-item-title"></div>
                <div id="qs-meta" class="qs-item-meta"></div>
                <div id="qs-price" class="qs-item-price"></div>
                <div id="qs-links" class="qs-links"></div>
                <button class="qs-copy" id="qs-copy-btn">Copy Search Query</button>
            </div>
        </div>
    </div>

    <!-- Item Detail Drawer (tap-to-open) -->
    <div id="detail-drawer">
        <div id="detail-backdrop" onclick="closeDetailView()"></div>
        <div id="detail-panel">
            <div class="qs-header">
                <button class="qs-close" onclick="closeDetailView()">← Back</button>
                <div class="qs-title">Item Detail</div>
                <button class="qs-close" onclick="closeDetailView()">&times;</button>
            </div>
            <div class="qs-body" id="detail-body">
                <!-- populated by JS -->
            </div>
        </div>
    </div>

    <script>
    let selectedCardIdx = null;
    let drawerOpen = false;

    function selectCard(title, imgUrl, price, category, color, sim) {
        // Visual feedback on card
        document.querySelectorAll('.prod-card').forEach(c => c.classList.remove('active-card'));
        const cards = document.querySelectorAll('.prod-card');
        cards.forEach((c, i) => {
            if (c.getAttribute('data-title') === title) {
                c.classList.add('active-card');
                selectedCardIdx = i;
            }
        });

        // Open the detail drawer reliably from inside the iframe
        openDetailView(title, imgUrl, price, category, color, sim);
    }

    function toggleWishlist(idx) {
        const btn = document.querySelectorAll('.wishlist-btn')[idx];
        btn.classList.toggle('active');
    }

    function openQuickShop(title, imgUrl, price, category, color, sim) {
        const drawer = document.getElementById('quick-shop-drawer');
        const panel = document.getElementById('quick-shop-panel');
        document.getElementById('qs-img').src = imgUrl;
        document.getElementById('qs-title').textContent = title;
        document.getElementById('qs-meta').textContent = category + ' · ' + color;
        document.getElementById('qs-price').textContent = price === 'catalog' ? 'Curated Pick' : '$' + price;

        const encoded = encodeURIComponent(title + ' ' + category + ' ' + color);
        const links = [
            { name: 'Amazon India', url: 'https://www.amazon.in/s?k=' + encoded },
            { name: 'Myntra', url: 'https://www.myntra.com/' + encoded.replace(/%20/g, '-').toLowerCase() },
            { name: 'Meesho', url: 'https://www.meesho.com/search?q=' + encoded }
        ];
        const linksContainer = document.getElementById('qs-links');
        linksContainer.innerHTML = '';
        links.forEach(l => {
            const a = document.createElement('a');
            a.className = 'qs-link';
            a.href = l.url;
            a.target = '_blank';
            a.textContent = '🔗 ' + l.name;
            linksContainer.appendChild(a);
        });

        const copyBtn = document.getElementById('qs-copy-btn');
        copyBtn.onclick = () => {
            navigator.clipboard.writeText(title + ' ' + category + ' ' + color);
            const old = copyBtn.textContent;
            copyBtn.textContent = 'Copied!';
            setTimeout(() => { copyBtn.textContent = old; }, 1500);
        };

        drawer.style.display = 'flex';
        setTimeout(() => { panel.classList.add('open'); }, 10);
    }

    function closeQuickShop() {
        const drawer = document.getElementById('quick-shop-drawer');
        const panel = document.getElementById('quick-shop-panel');
        panel.classList.remove('open');
        setTimeout(() => { drawer.style.display = 'none'; }, 350);
    }

    /* ---------- Item Detail Drawer (tap-to-open) ---------- */
    function openDetailView(title, imgUrl, price, category, color, sim) {
        const panel = document.getElementById('detail-panel');
        const body = document.getElementById('detail-body');
        const priceText = price === 'catalog' ? 'Curated Pick' : '$' + price;

        const encoded = encodeURIComponent(title + ' ' + category + ' ' + color);
        const colorHexMap = {
            red: '#DC3232', blue: '#3264DC', green: '#3CB45A',
            yellow: '#F0D23C', black: '#1E1E1E', white: '#F5F5F5',
            pink: '#E682BE', navy: '#14285A', grey: '#808080',
            gray: '#808080', brown: '#8B4513', orange: '#FF8C00',
            purple: '#800080', beige: '#F5F5DC', amber: '#E07A3C',
            emerald: '#2E8B57'
        };
        const ch = colorHexMap[color.toLowerCase()] || '#E07A3C';

        body.innerHTML = `
            <div style="display:flex; align-items:flex-start; gap:1rem; margin-bottom:1rem;">
                <div style="width:140px;max-width:140px;height:170px;max-height:170px;background:#1A1A1F;padding:8px;border-radius:12px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
                    <img src="${imgUrl}" alt="${title}" style="max-width:124px;max-height:154px;width:auto;height:auto;object-fit:contain;image-rendering:-webkit-optimize-contrast;display:block;" />
                </div>
                <div style="flex:1;">
                    <div style="font-size:1.15rem;font-weight:700;color:#F5F5F7;margin:0 0 0.25rem 0;">${title}</div>
                    <div style="font-size:0.8rem;color:#8E8E93;display:flex;align-items:center;gap:0.5rem;margin-bottom:0.75rem;">
                        <span class="color-dot" style="background:${ch};"></span>
                        ${category} · ${color}
                    </div>
                    <div style="font-size:0.85rem;font-weight:700;color:#E07A3C;">${priceText}</div>
                    <div style="font-size:0.78rem;color:#8E8E93;margin-top:0.25rem;">Match: ★ ${sim}</div>
                    <div style="font-size:0.7rem;color:#8E8E93;margin-top:0.5rem;">Source: 60×80 catalog</div>
                </div>
            </div>
            <hr style="border:none;border-top:1px solid #26262C;margin:1rem 0;" />
            <div style="font-weight:700;color:#F5F5F7;font-size:0.9rem;margin-bottom:0.5rem;">Style Note</div>
            <p style="color:#8E8E93;font-size:0.85rem;line-height:1.5;margin-bottom:1rem;">
                This <span style="color:#E07A3C;font-weight:600;">${color} ${category}</span> is a curated atelier pick — the tone pairs seamlessly with structured neutrals, vintage gold accents, and bespoke accessories.
            </p>
            <div style="font-weight:700;color:#F5F5F7;font-size:0.9rem;margin-bottom:0.5rem;">Essentials</div>
            <div style="display:flex;gap:0.75rem;flex-wrap:wrap;margin-bottom:1rem;">
                <span style="background:#18181C;border:1px solid #26262C;color:#F5F5F7;padding:0.4rem 0.8rem;border-radius:10px;font-size:0.78rem;">Leather tote</span>
                <span style="background:#18181C;border:1px solid #26262C;color:#F5F5F7;padding:0.4rem 0.8rem;border-radius:10px;font-size:0.78rem;">Gold heels</span>
                <span style="background:#18181C;border:1px solid #26262C;color:#F5F5F7;padding:0.4rem 0.8rem;border-radius:10px;font-size:0.78rem;">Sunglasses</span>
            </div>
            <div style="font-weight:700;color:#F5F5F7;font-size:0.9rem;margin-bottom:0.5rem;">Shop Similar</div>
            <div style="display:flex;flex-direction:column;gap:0.5rem;">
                <a href="https://www.amazon.in/s?k=${encoded}" target="_blank" class="qs-link">🔗 Amazon India</a>
                <a href="https://www.myntra.com/${encoded.replace(/%20/g,'-').toLowerCase()}" target="_blank" class="qs-link">🔗 Myntra</a>
                <a href="https://www.meesho.com/search?q=${encoded}" target="_blank" class="qs-link">🔗 Meesho</a>
            </div>
        `;

        // Push browser history state so Back closes the drawer
        history.pushState({ atelierItem: title }, '', '');
        drawerOpen = true;

        const drawer = document.getElementById('detail-drawer');
        drawer.style.display = 'flex';
        setTimeout(() => { panel.classList.add('open'); }, 10);
    }

    function closeDetailView() {
        const drawer = document.getElementById('detail-drawer');
        const panel = document.getElementById('detail-panel');
        panel.classList.remove('open');
        setTimeout(() => { drawer.style.display = 'none'; }, 350);
        drawerOpen = false;
        // Pop the state we pushed
        if (history.state && history.state.atelierItem) {
            history.back();
        }
    }

    // Browser Back / popstate closes the detail drawer
    window.addEventListener('popstate', (e) => {
        if (drawerOpen && (e.state === null || !e.state || !e.state.atelierItem)) {
            closeDetailView();
        }
    });

    // Escape key closes the detail drawer
    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && drawerOpen) {
            closeDetailView();
        }
    });

    function tryOnItem(title, imgUrl, price, category, color, sim) {
        const data = { title, image_url: imgUrl, price, category, color, similarity_pct: sim };
        window.parent.postMessage({type: 'streamlit:set_value', key: 'selected_item', value: data}, '*');
        console.log("Fitting Room updated with: " + title);
    }
    </script>
    """
    grid_container_html = grid_template.replace("__CARDS__", "".join(cards_html_parts))

    # Dynamic height: header + rows + padding
    grid_height = 220 + (len(recommendations[:5]) + 2) // 3 * 230
    components.html(grid_container_html, height=max(520, grid_height), scrolling=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ---------- Below-the-Fold Sections (Item Selectors, Style Note, Details, Essentials, Shop Links) ----------
if recommendations:
    # Sync active item: prefer session state, then first recommendation
    default_rec = recommendations[0]
    active_rec = st.session_state.selected_item if st.session_state.selected_item else default_rec

    # Item selector buttons above the style note (reliable sync without postMessage bridge)
    st.markdown("**Active Look:**")
    sel_cols = st.columns(len(recommendations[:5]), gap="small")
    for i, rec in enumerate(recommendations[:5]):
        raw_p = rec.get("price", None)
        try:
            pval = float(raw_p)
        except (TypeError, ValueError):
            pval = 0.0
        price_tag = f"${pval:.0f}" if pval and pval > 0 else "Curated Pick"
        with sel_cols[i]:
            if st.button(
                f"{rec.get('title', 'Item')[:18]}",
                key=f"select_item_{i}",
                use_container_width=True,
                type="primary" if (st.session_state.selected_item and st.session_state.selected_item.get("title") == rec.get("title")) or (not st.session_state.selected_item and i == 0) else "secondary",
            ):
                st.session_state.selected_item = rec
                st.rerun()

    title = active_rec.get("title", "Luxury Piece")
    category = active_rec.get("category", "garment")
    color = active_rec.get("color", "neutral")
    raw_price = active_rec.get("price", None)
    try:
        pval = float(raw_price)
    except (TypeError, ValueError):
        pval = 0.0
    price_display = f"${pval:.0f}" if pval and pval > 0 else "Curated Pick"
    sim_pct = active_rec.get("similarity_pct", "88%")

    st.markdown(
        f"""
        <div style="background: #141417; border: 1px solid #26262C; border-radius: 16px; padding: 2rem; margin-top: 2rem; box-shadow: 0 12px 36px rgba(0,0,0,0.6);">
            <h3 style="margin-top: 0; color: #F5F5F7; font-size: 1.25rem; font-weight: 700;">✨ Style Note & Atelier Insights</h3>
            <p style="color: #8E8E93; line-height: 1.6; font-size: 0.95rem; margin-top: 0.75rem;">
                This <span style="color: #E07A3C; font-weight: 650;">{color} {category}</span> ({title}) is meticulously tailored for the modern minimalist wardrobe. The rich tone pairs seamlessly with structured neutrals, vintage gold accents, and bespoke accessories.
            </p>
            <div style="display: flex; gap: 1rem; flex-wrap: wrap; margin-top: 1.25rem;">
                <div style="background: #18181C; border: 1px solid #26262C; padding: 0.5rem 1rem; border-radius: 10px; font-size: 0.82rem; color: #F5F5F7;">
                    <span style="color: #8E8E93;">Category:</span> {category.capitalize()}
                </div>
                <div style="background: #18181C; border: 1px solid #26262C; padding: 0.5rem 1rem; border-radius: 10px; font-size: 0.82rem; color: #F5F5F7;">
                    <span style="color: #8E8E93;">Tone:</span> {color.capitalize()}
                </div>
                <div style="background: #18181C; border: 1px solid #26262C; padding: 0.5rem 1rem; border-radius: 10px; font-size: 0.82rem; color: #F5F5F7;">
                    <span style="color: #8E8E93;">Price:</span> {price_display}
                </div>
                <div style="background: #18181C; border: 1px solid #26262C; padding: 0.5rem 1rem; border-radius: 10px; font-size: 0.82rem; color: #F5F5F7;">
                    <span style="color: #8E8E93;">Match Score:</span> {sim_pct}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Essentials & Marketplace Links
    st.markdown(
        """
        <div style="background: #141417; border: 1px solid #26262C; border-radius: 16px; padding: 2rem; margin-top: 1.5rem; box-shadow: 0 12px 36px rgba(0,0,0,0.6);">
            <h3 style="margin-top: 0; color: #F5F5F7; font-size: 1.25rem; font-weight: 700;">🧳 Essential Pairings & Quick Shop</h3>
            <p style="color: #8E8E93; font-size: 0.88rem; margin-bottom: 1.25rem;">Complete your ensemble with curated additions and direct marketplace search links.</p>
        """,
        unsafe_allow_html=True,
    )

    essentials = [
        ("Structured Leather Tote", "Timeless grain leather for everyday sophistication.", "leather tote bag"),
        ("Minimalist Gold Heeled Sandals", "Sleek ankle straps to elevate evening silhouettes.", "gold heels sandals"),
        ("Oversized Gradient Sunglasses", "Vintage frame geometry with UV protection.", "oversized sunglasses"),
    ]

    col_e1, col_e2, col_e3 = st.columns(3, gap="medium")
    for i, (est_name, est_desc, est_q) in enumerate(essentials):
        enc_q = urllib.parse.quote_plus(est_q)
        myntra_q = est_q.replace(" ", "-").lower()
        amazon_link = f"https://www.amazon.in/s?k={enc_q}"
        myntra_link = f"https://www.myntra.com/{myntra_q}"
        meesho_link = f"https://www.meesho.com/search?q={enc_q}"

        with [col_e1, col_e2, col_e3][i]:
            st.markdown(
                f"""
                <div style="background: #18181C; border: 1px solid #26262C; border-radius: 12px; padding: 1.25rem; height: 100%; display: flex; flex-direction: column; justify-content: space-between;">
                    <div>
                        <div style="font-weight: 650; font-size: 0.95rem; color: #F5F5F7; margin-bottom: 0.35rem;">{est_name}</div>
                        <div style="font-size: 0.78rem; color: #8E8E93; line-height: 1.4; margin-bottom: 1rem;">{est_desc}</div>
                    </div>
                    <div style="display: flex; gap: 0.4rem; flex-wrap: wrap;">
                        <a href="{amazon_link}" target="_blank" style="background: #222228; border: 1px solid #32323A; color: #E07A3C; padding: 4px 8px; border-radius: 6px; font-size: 0.7rem; font-weight: 600; text-decoration: none;">Amazon</a>
                        <a href="{myntra_link}" target="_blank" style="background: #222228; border: 1px solid #32323A; color: #E07A3C; padding: 4px 8px; border-radius: 6px; font-size: 0.7rem; font-weight: 600; text-decoration: none;">Myntra</a>
                        <a href="{meesho_link}" target="_blank" style="background: #222228; border: 1px solid #32323A; color: #E07A3C; padding: 4px 8px; border-radius: 6px; font-size: 0.7rem; font-weight: 600; text-decoration: none;">Meesho</a>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.markdown('</div>', unsafe_allow_html=True)

# ---------- Footer ----------
st.markdown('<div class="atelier-footer">Made by Sahil Sangwan</div>', unsafe_allow_html=True)
