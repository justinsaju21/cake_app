import streamlit as st
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import zipfile
import io
import os
import pandas as pd
import urllib.parse
import datetime
import extra_streamlit_components as stx
from streamlit_gsheets import GSheetsConnection
import re

# --- GOOGLE SHEETS DB SETUP ---

# Constants - TODO: REPLACE WITH A NEW SHEET URL TO AVOID DATA COLLISION WITH PRINT SERVICE
SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1GA6TMom4CouSNFEesCEANqe3ZtP2MKk4d9PfsTXmPRQ/edit?gid=0#gid=0"

def check_secrets():
    if "gsheets" not in st.secrets.get("connections", {}):
        st.error("🚨 Google Sheets Secrets Missing!")
        st.markdown("""
        ### How to Connect Your Database (Google Sheets)
        To save orders, you need to connect this app to your Google Sheet securely.
        
        **Step 1: Get Credentials**
        1. Go to [Google Cloud Console](https://console.cloud.google.com/).
        2. Create a Project > Enable "Google Sheets API".
        3. Create a Service Account > Create Key (JSON).
        4. Download the JSON file.
        
        **Step 2: Share your Sheet**
        1. Open your Google Sheet.
        2. Click **Share**.
        3. Copy the `client_email` from your JSON file.
        4. Paste it into Share dialog and give **Editor** access.
        
        **Step 3: Add to Streamlit Secrets**
        Go to your App Dashboard > Settings > Secrets and paste the content of the JSON file under `[connections.gsheets]`.
        """)
        st.stop()
        
def get_db_connection():
    check_secrets()
    return st.connection("gsheets", type=GSheetsConnection)

def get_all_orders():
    conn = get_db_connection()
    try:
        df = conn.read(spreadsheet=SPREADSHEET_URL, ttl=0)
        expected_cols = ['id', 'date', 'name', 'phone', 'email', 'status', 'payment_status', 'amount', 'details']
        if df.empty or not set(expected_cols).issubset(df.columns):
            return pd.DataFrame(columns=expected_cols)
        df = df.fillna("")
        df['id'] = pd.to_numeric(df['id'], errors='coerce').fillna(0).astype(int)
        return df
    except Exception as e:
        return pd.DataFrame(columns=['id', 'date', 'name', 'phone', 'email', 'status', 'payment_status', 'amount', 'details'])

def save_order(name, phone, email, amount, details):
    conn = get_db_connection()
    df = get_all_orders()
    
    if not df.empty:
        try:
            current_max = df['id'].max()
            new_id = int(current_max) + 1
        except:
            new_id = 1
    else:
        new_id = 1
        df = pd.DataFrame(columns=['id', 'date', 'name', 'phone', 'email', 'status', 'payment_status', 'amount', 'details'])

    date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if phone:
        phone = re.sub(r'\D', '', str(phone))
    
    new_order = pd.DataFrame([{
        "id": new_id,
        "date": date_str,
        "name": name, 
        "phone": phone,
        "email": email,
        "status": "Order Received",
        "payment_status": "Unpaid",
        "amount": amount,
        "details": str(details)
    }])
    
    updated_df = pd.concat([df, new_order], ignore_index=True)
    conn.update(spreadsheet=SPREADSHEET_URL, data=updated_df)
    return new_id

def update_status(order_id, new_status, payment_status='Unpaid', new_amount=None):
    conn = get_db_connection()
    df = get_all_orders()
    if not df.empty:
        mask = df['id'] == int(order_id)
        if mask.any():
            df.loc[mask, 'status'] = new_status
            df.loc[mask, 'payment_status'] = payment_status
            if new_amount is not None:
                df.loc[mask, 'amount'] = float(new_amount)
            conn.update(spreadsheet=SPREADSHEET_URL, data=df)

def get_orders_by_phone(phone):
    df = get_all_orders()
    if df.empty: return df
    
    def normalize_phone(p):
        s = str(p).strip()
        if s.endswith('.0'): s = s[:-2]
        return s

    df['phone_clean'] = df['phone'].apply(normalize_phone)
    target_phone = normalize_phone(phone)
    return df[df['phone_clean'] == target_phone].sort_values(by='id', ascending=False)

def init_db():
    pass

# --- CONFIGURATION & CONSTANTS ---
ADMIN_PHONE = "918606884320"
st.set_page_config(
    page_title="Glaze & Grace Cake Studio",
    page_icon="🎂",
    layout="wide"
)

if 'page' not in st.session_state:
    st.session_state['page'] = 'home'

cookie_manager = stx.CookieManager(key="cookie_manager_cake")

# Pricing Constants
PRICES = {
    "Vanilla Dream": 400,
    "Rich Chocolate": 500,
    "Red Velvet": 600,
    "Butterscotch": 450,
    "Fresh Fruit": 550,
    "Black Forest": 480,
    "Pineapple": 420
}
SHAPE_PREMIUM = {"Round": 0, "Square": 50, "Heart": 100, "Custom": 200}
TOPPING_PRICE = 50
PHOTO_CAKE_ADDON = 200

# --- CSS STYLING (Bakery Theme) ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&family=Pacifico&display=swap');
    
    :root {
        --color-primary: #db2777;
        --color-primary-dark: #be185d;
        --color-primary-light: #f472b6;
        --color-secondary: #f59e0b;
        --color-success: #10b981;
        --color-warning: #f59e0b;
        --color-error: #ef4444;
        --color-bg-main: #1e1b4b;
        --color-bg-card: #312e81;
        --color-text-primary: #fce7f3;
        --color-text-secondary: #c4b5fd;
        --color-border: #4c1d95;
    }
    
    .main {
        background: linear-gradient(135deg, #1e1b4b 0%, #312e81 100%);
        font-family: 'Poppins', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6, label, p, span, div {
        font-family: 'Poppins', sans-serif;
    }

    .main h1, .main h2:not(.light-box h2), .main h3:not(.light-box h3), .main h4:not(.light-box h4), 
    .main label p, .main .stMarkdown:not(.light-box) p {
        color: #fce7f3 !important;
    }
    
    .light-box, .light-box p, .light-box h1, .light-box h2, .light-box h3, .light-box h4, .light-box span {
        color: #1e1b4b !important;
    }
    
    h1 {
        font-family: 'Pacifico', cursive;
        font-size: 3rem;
        background: linear-gradient(135deg, #f472b6 0%, #fb923c 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 1rem;
    }
    
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > select,
    .stTextArea > div > div > textarea {
        border: 2px solid var(--color-border);
        border-radius: 0.5rem;
        padding: 0.75rem 1rem;
        background: #fdf2f8 !important;
        color: #831843 !important;
        font-weight: 500;
    }

    ::placeholder {
        color: #9d174d !important;
        opacity: 0.7 !important;
    }
    
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus {
        border-color: var(--color-primary);
        box-shadow: 0 0 0 3px rgba(219, 39, 119, 0.2);
    }

    div[data-baseweb="select"] > div {
        background-color: #fdf2f8 !important;
        color: #831843 !important;
    }
    
    [data-testid="stContainer"] {
        background: rgba(49, 46, 129, 0.8);
        border-radius: 1rem;
        padding: 1.5rem;
        border: 1px solid #4c1d95;
    }
    
    [data-testid="stContainer"]:hover {
        border-color: var(--color-primary);
    }
    
    [data-testid="stFileUploader"] {
        background: linear-gradient(135deg, #fdf2f8 0%, #ffffff 100%);
        border: 2px dashed #db2777;
        border-radius: 0.75rem;
        padding: 2rem;
    }
    
    .stSuccess, .stInfo, .stWarning, .stError {
        border-radius: 0.5rem;
        padding: 1rem 1.5rem;
        border-left-width: 4px;
    }
    
    .stSuccess { background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%); border-left-color: #10b981; }
    .stInfo { background: linear-gradient(135deg, #fdf2f8 0%, #fce7f3 100%); border-left-color: #db2777; }
    .stWarning { background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%); border-left-color: #f59e0b; }
    .stError { background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%); border-left-color: #ef4444; }
    
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #312e81 0%, #1e1b4b 100%);
        padding-top: 2rem;
    }
    
    [data-testid="stSidebar"] .stRadio > label {
        color: #fce7f3;
        font-weight: 500;
        padding: 0.75rem 1rem;
        border-radius: 0.5rem;
    }
    
    [data-testid="stSidebar"] .stRadio > label:hover {
        background: rgba(255, 255, 255, 0.1);
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #db2777 0%, #be185d 100%) !important;
        color: white !important;
        border: none !important;
        font-weight: 600 !important;
        border-radius: 0.5rem !important;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #be185d 0%, #9d174d 100%) !important;
    }
    
    hr {
        margin: 2rem 0;
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent 0%, #db2777 50%, transparent 100%);
    }
    </style>
""", unsafe_allow_html=True)

# --- HELPER FUNCTIONS ---

def navigate_to(page):
    st.session_state['page'] = page
    st.rerun()

def calculate_price(flavor, weight, shape, toppings, is_photo_cake=False):
    base = PRICES.get(flavor, 400) * weight
    shape_cost = SHAPE_PREMIUM.get(shape, 0)
    toppings_cost = len(toppings) * TOPPING_PRICE
    photo_cost = PHOTO_CAKE_ADDON if is_photo_cake else 0
    return base + shape_cost + toppings_cost + photo_cost

def auto_rename_file(uploaded_file, order_id, customer_name):
    safe_name = "".join(x for x in customer_name if x.isalnum())
    date_str = datetime.datetime.now().strftime("%d%b")
    ext = os.path.splitext(uploaded_file.name)[1]
    new_name = f"CAKE_{safe_name}_{date_str}_Order{order_id}{ext}"
    uploaded_file.name = new_name
    return uploaded_file

def send_email(customer_name, customer_email, customer_phone, order_details, uploaded_files, comments, total_cost):
    try:
        email_secrets = st.secrets.get("email", st.secrets)
        smtp_server = email_secrets["smtp_server"]
        smtp_port = email_secrets["smtp_port"]
        sender_email = email_secrets["sender_email"]
        sender_password = email_secrets["sender_password"]
        receiver_email = "justinsaju100@gmail.com"
    except Exception:
        return False, "SMTP Configuration missing or misconfigured in secrets."

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Cc'] = customer_email
    msg['Subject'] = f"🎂 Cake Order: {customer_name}"

    body = f"""
    New Cake Order 🎂
    =================
    
    Customer Details:
    -----------------
    Name: {customer_name}
    Phone: {customer_phone}
    Email: {customer_email}
    
    Cake Specifications:
    --------------------
    Flavor: {order_details['flavor']}
    Weight: {order_details['weight']} kg
    Shape: {order_details['shape']}
    Toppings: {', '.join(order_details['toppings']) if order_details['toppings'] else 'None'}
    Message on Cake: {order_details.get('message', 'None')}
    Photo Cake: {'Yes' if order_details.get('is_photo_cake') else 'No'}
    
    -----------------------------------
    Total Estimated Cost: ₹{total_cost}
    -----------------------------------
    
    Additional Comments:
    {comments}
    """
    msg.attach(MIMEText(body, 'plain'))

    for uploaded_file in uploaded_files:
        try:
            uploaded_file.seek(0)
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(uploaded_file.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename= {uploaded_file.name}')
            msg.attach(part)
        except Exception as e:
            return False, f"Error attaching {uploaded_file.name}: {e}"

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        recipients = [receiver_email, customer_email]
        server.sendmail(sender_email, recipients, msg.as_string())
        server.quit()
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)


# --- VIEWS ---

def home_view():
    st.markdown("""
    <div style='text-align: center; padding: 3rem 1rem; background: linear-gradient(135deg, rgba(219, 39, 119, 0.1) 0%, rgba(245, 158, 11, 0.1) 100%); border-radius: 1rem; margin-bottom: 2rem;'>
        <h1 style='font-size: 3.5rem; margin-bottom: 0.5rem;'>Glaze & Grace 🎂</h1>
        <p style='font-size: 1.25rem; color: #c4b5fd; max-width: 600px; margin: 0 auto;'>
            Baking happiness, one layer at a time. Custom cakes for every celebration!
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### 🚀 How It Works")
    
    cols = st.columns(4)
    steps = [
        {"icon": "🎨", "title": "Design", "desc": "Choose flavor, shape & toppings"},
        {"icon": "💰", "title": "Quote", "desc": "Get instant price estimate"},
        {"icon": "✅", "title": "Order", "desc": "Submit & Track online"},
        {"icon": "🎉", "title": "Celebrate", "desc": "Pick up your dream cake"}
    ]
    
    for col, step in zip(cols, steps):
        with col:
            st.markdown(f"""
            <div class='light-box' style='text-align: center; padding: 1.5rem; background: linear-gradient(135deg, #fdf2f8 0%, #ffffff 100%); border-radius: 0.75rem; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border: 1px solid #f9a8d4;'>
                <div style='font-size: 3rem; margin-bottom: 0.5rem;'>{step['icon']}</div>
                <h4 style='color: #db2777 !important; margin-bottom: 0.5rem;'>{step['title']}</h4>
                <p style='font-size: 0.875rem; color: #9d174d !important; margin: 0;'>{step['desc']}</p>
            </div>
            """, unsafe_allow_html=True)
    
    st.divider()
    
    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        st.markdown("### 🏷️ Our Menu")
        with st.container(border=True):
            st.markdown("""
            <div style='background: linear-gradient(135deg, #fdf2f8 0%, #ffffff 100%); padding: 1rem; border-radius: 0.5rem;'>
                <h4 style='color: #db2777; margin-bottom: 1rem;'>Cake Flavors (per kg)</h4>
            </div>
            """, unsafe_allow_html=True)
            for flavor, price in PRICES.items():
                st.markdown(f"- **{flavor}**: ₹{price}/kg")
            st.markdown("""
            <div style='background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%); padding: 0.75rem; border-radius: 0.5rem; border-left: 4px solid #f59e0b; margin-top: 1rem;'>
                <div style='font-weight: 600; color: #92400e;'>✨ Add-ons</div>
                <div style='color: #92400e; font-size: 0.875rem;'>Toppings: ₹50 each | Photo Cake: +₹200</div>
            </div>
            """, unsafe_allow_html=True)
        
    with col2:
        st.markdown("### 🧮 Quick Cost Calculator")
        with st.container(border=True):
            calc_flavor = st.selectbox("Flavor", list(PRICES.keys()), key="calc_flavor")
            calc_weight = st.slider("Weight (kg)", 0.5, 5.0, 1.0, 0.5, key="calc_weight")
            calc_shape = st.selectbox("Shape", list(SHAPE_PREMIUM.keys()), key="calc_shape")
            calc_toppings = st.multiselect("Toppings", ["Choco Chips", "Fresh Fruits", "Sprinkles", "Macarons"], key="calc_toppings")
            
            est = calculate_price(calc_flavor, calc_weight, calc_shape, calc_toppings)
            
            st.markdown(f"""
            <div style='background: linear-gradient(135deg, #db2777 0%, #f59e0b 100%); color: white; padding: 1.5rem; border-radius: 0.75rem; text-align: center; margin-top: 1rem;'>
                <div style='font-size: 0.875rem; opacity: 0.9; margin-bottom: 0.25rem;'>Estimated Total</div>
                <div style='font-size: 2.5rem; font-weight: 700;'>₹{est:.2f}</div>
            </div>
            """, unsafe_allow_html=True)
            
    st.write("")
    
    col_spacer1, col_cta, col_spacer2 = st.columns([1, 2, 1])
    with col_cta:
        if st.button("🎂 Design Your Cake", type="primary", use_container_width=True):
            navigate_to('order')


def order_view():
    if st.button("← Back to Home"):
        navigate_to('home')
        
    st.title("Design Your Cake 🎨")
    
    st.subheader("1. Contact Details")
    with st.container(border=True):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name")
            phone_raw = st.text_input("Mobile Number (10 digits)", placeholder="9876543210")
            phone = re.sub(r'\D', '', phone_raw) if phone_raw else ""
            if phone and len(phone) != 10:
                st.error("Please enter a valid 10-digit mobile number.")
        with col2:
            email = st.text_input("Email Address", placeholder="name@example.com")
            delivery_date = st.date_input("Preferred Pickup Date", min_value=datetime.date.today())

    st.subheader("2. Cake Details")
    with st.container(border=True):
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            flavor = st.selectbox("Flavor", list(PRICES.keys()))
        with col_b:
            weight = st.slider("Weight (kg)", 0.5, 5.0, 1.0, 0.5)
        with col_c:
            shape = st.selectbox("Shape", list(SHAPE_PREMIUM.keys()))
            
        toppings = st.multiselect("Toppings (₹50 each)", ["Choco Chips", "Fresh Fruits", "Sprinkles", "Macarons", "Gold Leaf", "Oreo", "KitKat"])
        cake_message = st.text_input("Message on Cake", placeholder="Happy Birthday!")
        
    st.subheader("3. Design Reference (Optional)")
    with st.container(border=True):
        is_photo_cake = st.checkbox("This is a Photo Cake (+₹200)")
        uploaded_files = st.file_uploader(
            "Upload reference images or photo for cake", 
            type=['jpg', 'png', 'jpeg'], 
            accept_multiple_files=True
        )
        if uploaded_files:
            st.info(f"Uploaded {len(uploaded_files)} reference image(s)")
            
        comments = st.text_area("Additional Instructions", placeholder="Eggless, specific decorations, etc.")

    st.divider()
    estimated_total = calculate_price(flavor, weight, shape, toppings, is_photo_cake)
    
    st.markdown(f"""
    <div class='light-box' style="text-align: center; padding: 20px; background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%); border-radius: 10px; border: 2px solid #10b981;">
        <h2 style="color: #065f46 !important; margin:0;">Total Estimated Cost: ₹{estimated_total:.2f}</h2>
        <p style="margin:0; color: #047857 !important;">({weight}kg {flavor} | {shape} | {len(toppings)} toppings)</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.write("")
    agree_terms = st.checkbox("I agree to the Terms of Service")
    
    submit_order = st.button("🚀 Place Order", type="primary", use_container_width=True)
    
    if submit_order:
        missing = []
        if not name: missing.append("Name")
        if not phone: missing.append("Phone")
        if not agree_terms: missing.append("Terms Agreement")
        
        if missing:
            st.error(f"Please provide: {', '.join(missing)}")
        else:
            with st.spinner("Processing Order..."):
                init_db()
                
                order_data = {
                    "flavor": flavor,
                    "weight": weight,
                    "shape": shape,
                    "toppings": toppings,
                    "message": cake_message,
                    "is_photo_cake": is_photo_cake,
                    "delivery_date": str(delivery_date)
                }
                order_id = save_order(name, phone, email, estimated_total, order_data)
                
                renamed_files = []
                if not os.path.exists("orders"):
                    os.makedirs("orders")
                    
                for f in uploaded_files:
                    renamed_f = auto_rename_file(f, order_id, name)
                    renamed_files.append(renamed_f)
                    with open(os.path.join("orders", renamed_f.name), "wb") as buffer:
                        renamed_f.seek(0)
                        buffer.write(renamed_f.read())
                
                success, msg = send_email(name, email, phone, order_data, renamed_files, comments, estimated_total)
                
                if success:
                    st.success(f"Order #{order_id} Placed Successfully! 🎉")
                    st.balloons()
                    
                    wa_message = urllib.parse.quote(f"Hi, I just placed Cake Order #{order_id}. Name: {name}. Please confirm.")
                    wa_link = f"https://wa.me/{ADMIN_PHONE}?text={wa_message}"
                    
                    st.markdown(f"""
                    <div class='light-box' style="background: linear-gradient(135deg, #fdf2f8 0%, #fce7f3 100%); padding: 20px; border-radius: 10px; text-align: center; border-left: 5px solid #db2777;">
                        <h3 style="color: #9d174d !important; margin-top: 0;">Order #{order_id} Received! 🎂</h3>
                        <p style="font-size: 1.1em; color: #831843 !important;">We will confirm your order soon.</p>
                        <p style="font-size: 1.1em; font-weight: bold; color: #be185d !important;">
                            ⚠️ PLEASE WAIT for confirmation before making payment.
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.write("")
                    st.link_button("💬 Track on WhatsApp", wa_link, type="primary", use_container_width=True)
                else:
                    if "SMTP" in msg or "missing" in msg:
                        st.warning("Order Saved (Demo Mode - Email not configured)")
                    else:
                        st.error(f"Failed to send: {msg}")


def admin_view():
    st.title("Kitchen Dashboard 🔒")
    
    with st.sidebar:
        st.header("Login")
        pwd = st.text_input("Password", type="password", key="admin_pwd")
        correct_password = st.secrets.get("admin_password")
        
        if correct_password and pwd == correct_password:
            st.session_state['admin_logged_in'] = True
        elif pwd:
            st.error("Invalid Password")
            
    if not st.session_state.get('admin_logged_in'):
        st.warning("Please log in from the sidebar to access the kitchen dashboard.")
        return

    st.success("Logged in as Admin")
    
    st.subheader("Order Management")
    
    df = get_all_orders()
    
    if 'payment_status' not in df.columns:
        df['payment_status'] = 'Unpaid'

    def make_wa_link(row):
        if row['status'] == 'Waiting for Payment' and row['payment_status'] == 'Unpaid':
            payment_msg = f"Please proceed to pay ₹{row['amount']:.2f}."
        elif row['payment_status'] == 'Unpaid':
            payment_msg = f"Amt: ₹{row['amount']:.2f}. Payment Pending."
        else:
            payment_msg = "Payment Received. Thank you!"
        
        msg = urllib.parse.quote(f"Hi {row['name']}, your Cake Order #{row['id']} is {row['status']}! {payment_msg}")
        
        p_str = str(row['phone']).strip()
        if p_str.endswith(".0"): p_str = p_str[:-2]
        p_digits = re.sub(r'\D', '', p_str)
        
        if len(p_digits) == 10:
            final_phone = "91" + p_digits
        elif len(p_digits) == 12 and p_digits.startswith("91"):
            final_phone = p_digits
        else:
            final_phone = "91" + p_digits

        return f"https://wa.me/{final_phone}?text={msg}"

    if not df.empty:
        df['notify_link'] = df.apply(make_wa_link, axis=1)

        edited_df = st.data_editor(
            df,
            column_config={
                "notify_link": st.column_config.LinkColumn("Notify", display_text="WhatsApp 💬"),
                "status": st.column_config.SelectboxColumn(
                    "Status",
                    options=["Order Received", "Confirmed", "Baking", "Decorating", "Ready for Pickup", "Completed"],
                    required=True
                ),
                "payment_status": st.column_config.SelectboxColumn(
                    "Payment",
                    options=["Unpaid", "Paid", "Refunded"],
                    required=True
                ),
                "amount": st.column_config.NumberColumn("Price (₹)", min_value=0, step=1, format="₹%.2f")
            },
            disabled=["id", "date", "name", "phone", "email", "notify_link", "details"],
            hide_index=True,
            key="cake_order_editor"
        )
        
        if st.button("Save Changes", type="primary"):
            for index, row in edited_df.iterrows():
                update_status(row['id'], row['status'], row['payment_status'], row['amount'])
            st.success("Database Updated!")
            st.rerun()

    st.divider()
    st.subheader("⚡ Action Center")
    
    col_act1, col_act2 = st.columns(2)
    
    with col_act1:
        st.markdown("#### 📧 Status Notifications")
        if not df.empty:
            selected_order_idx = st.selectbox("Select Order", df.index, format_func=lambda x: f"Order #{df.iloc[x]['id']} - {df.iloc[x]['name']}", key="email_sel")
            sel_order = df.iloc[selected_order_idx]
            if st.button(f"Send 'Ready' Email to {sel_order['name']}"):
                try:
                    email_secrets = st.secrets.get("email", st.secrets)
                    s_email = email_secrets["sender_email"]
                    s_pass = email_secrets["sender_password"]
                    s_server = email_secrets["smtp_server"]
                    s_port = email_secrets["smtp_port"]

                    msg = MIMEMultipart()
                    msg['From'] = s_email
                    msg['To'] = sel_order['email']
                    msg['Subject'] = f"Your Cake Order #{sel_order['id']} is {sel_order['status']}! 🎂"
                    
                    body = f"Hi {sel_order['name']},\n\nYour cake order is now: {sel_order['status']}.\n\nPlease arrange for pickup.\n\nThank you!\nGlaze & Grace"
                    msg.attach(MIMEText(body, 'plain'))
                    
                    server = smtplib.SMTP(s_server, s_port)
                    server.starttls()
                    server.login(s_email, s_pass)
                    server.sendmail(s_email, sel_order['email'], msg.as_string())
                    server.quit()
                    st.success(f"Email sent to {sel_order['email']}!")
                except Exception as e:
                    st.error(f"Failed to send email: {e}")

    with col_act2:
        st.markdown("#### 📂 Bulk Download")
        if not df.empty:
            zip_order_idx = st.selectbox("Select Order", df.index, format_func=lambda x: f"Order #{df.iloc[x]['id']} - {df.iloc[x]['name']}", key="zip_sel")
            tgt_order = df.iloc[zip_order_idx]
            tgt_id = tgt_order['id']
            
            if st.button("Generate Zip"):
                if os.path.exists("orders"):
                    files = [f for f in os.listdir("orders") if f"Order{tgt_id}" in f]
                    
                    if files:
                        zip_buffer = io.BytesIO()
                        with zipfile.ZipFile(zip_buffer, "w") as zf:
                            for f in files:
                                zf.write(os.path.join("orders", f), f)
                        
                        st.download_button(
                            label="⬇️ Download Zip",
                            data=zip_buffer.getvalue(),
                            file_name=f"CakeOrder_{tgt_id}_{tgt_order['name'].replace(' ', '_')}.zip",
                            mime="application/zip"
                        )
                    else:
                        st.warning("No files found for this order.")
                else:
                    st.warning("No 'orders' directory found.")


def track_orders_view():
    st.markdown("""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <h1>Track My Cake 🎂</h1>
        <p style='color: #c4b5fd; font-size: 1.1rem;'>Enter your phone number to view your orders</p>
    </div>
    """, unsafe_allow_html=True)
    
    cookie_phone = cookie_manager.get(cookie="user_phone_cake")
    
    col_spacer1, col_search, col_spacer2 = st.columns([1, 2, 1])
    with col_search:
        phone_input = st.text_input(
            "📱 Phone Number", 
            value=cookie_phone if cookie_phone else "", 
            placeholder="Enter 10-digit phone number",
            label_visibility="collapsed"
        )
    
    if st.button("🔍 Track Orders", type="primary", use_container_width=False) or phone_input:
        if phone_input:
            cookie_manager.set("user_phone_cake", phone_input, expires_at=datetime.datetime.now() + datetime.timedelta(days=30))
            
            orders = get_orders_by_phone(phone_input)
            
            if not orders.empty:
                st.markdown(f"""
                <div style='background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%); padding: 1rem; border-radius: 0.75rem; border-left: 4px solid #10b981; margin-bottom: 1.5rem;'>
                    <strong style='color: #065f46;'>✅ Found {len(orders)} order(s)</strong>
                </div>
                """, unsafe_allow_html=True)
                
                for index, row in orders.iterrows():
                    status = row['status']
                    status_colors = {
                        'Order Received': ('#ffffff', '#db2777', 'Received'),
                        'Confirmed': ('#ffffff', '#7c3aed', 'Confirmed'),
                        'Baking': ('#ffffff', '#f59e0b', 'Baking'),
                        'Decorating': ('#ffffff', '#06b6d4', 'Decorating'),
                        'Ready for Pickup': ('#ffffff', '#10b981', 'Ready'),
                        'Completed': ('#ffffff', '#374151', 'Completed')
                    }
                    color, bg, label = status_colors.get(status, ('#ffffff', '#374151', status))
                    
                    pay_status = row.get('payment_status', 'Unpaid')
                    pay_color = '#ffffff'
                    pay_bg = '#10b981' if pay_status == 'Paid' else '#ef4444'
                    
                    with st.container(border=True):
                        st.markdown(f"""
                        <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; padding-bottom: 0.75rem; border-bottom: 1px solid #4c1d95;'>
                            <div>
                                <h3 style='margin: 0; color: #fce7f3;'>Order #{row['id']}</h3>
                                <p style='margin: 0.25rem 0 0 0; color: #c4b5fd; font-size: 0.875rem;'>{row['date']}</p>
                            </div>
                            <div style='text-align: right;'>
                                <div style='background: {bg}; color: {color} !important; padding: 0.35rem 0.75rem; border-radius: 9999px; font-weight: 600; font-size: 0.75rem; display: inline-block; margin-bottom: 0.5rem;'>
                                    {label}
                                </div>
                                <div style='background: {pay_bg}; color: {pay_color} !important; padding: 0.35rem 0.75rem; border-radius: 9999px; font-weight: 600; font-size: 0.75rem; display: inline-block;'>
                                    {pay_status}
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        col_details, col_amount = st.columns([3, 1])
                        with col_details:
                            st.markdown(f"**Details:** {row['details']}")
                        with col_amount:
                            st.markdown(f"""
                            <div style='text-align: right;'>
                                <div style='font-size: 0.875rem; color: #c4b5fd;'>Amount</div>
                                <div style='font-size: 1.5rem; font-weight: 700; color: #fce7f3;'>₹{row['amount']:.2f}</div>
                            </div>
                            """, unsafe_allow_html=True)
                        
                        if row['status'] == "Ready for Pickup" and row.get('payment_status', 'Unpaid') == 'Unpaid':
                            with st.expander("💸 Pay Now", expanded=False):
                                col_qr, col_inst = st.columns([1, 1])
                                with col_qr:
                                    st.image("assets/qr_code.png", width=200)
                                with col_inst:
                                    st.markdown(f"""
<div style='background: linear-gradient(135deg, #fdf2f8 0%, #fce7f3 100%); padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #db2777;'>
    <h4 style='margin-top: 0; color: #9d174d;'>Payment Instructions</h4>
    <p style='color: #9d174d; margin-bottom: 0.5rem;'><strong>Amount: ₹{row['amount']:.2f}</strong></p>
    <ol style='color: #9d174d; margin: 0; padding-left: 1.25rem; font-size: 0.875rem;'>
        <li>Scan the QR code OR Click below</li>
        <li>Complete payment</li>
        <li>Show confirmation at pickup</li>
    </ol>
    <div style="margin-top: 1rem;">
        <a href="upi://pay?pa=justinsaju21@oksbi&pn=CakeStudio&am={row['amount']:.2f}&cu=INR" target="_blank" style="text-decoration: none;">
            <button style="background: #db2777; color: white; border: none; padding: 0.5rem 1rem; border-radius: 0.5rem; font-weight: 600; width: 100%; cursor: pointer;">
                🚀 Pay via UPI App
            </button>
        </a>
    </div>
</div>
""", unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style='background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%); padding: 1.5rem; border-radius: 0.75rem; border-left: 4px solid #f59e0b; text-align: center;'>
                    <strong style='color: #92400e;'>⚠️ No orders found for this number</strong>
                    <p style='color: #92400e; margin-top: 0.5rem; margin-bottom: 0;'>Please check the phone number or place a new order.</p>
                </div>
                """, unsafe_allow_html=True)
                
            st.divider()
            st.markdown("### Need Help?")
            help_msg = urllib.parse.quote(f"Hi, I need help with my cake orders for phone {phone_input}.")
            st.link_button("💬 Contact on WhatsApp", f"https://wa.me/{ADMIN_PHONE}?text={help_msg}", use_container_width=True)
            
        else:
            st.error("Please enter a phone number.")


def terms_view():
    st.markdown("""<div class='light-box' style='padding:2rem; background: linear-gradient(135deg, #fdf2f8 0%, #ffffff 100%); border-radius:0.75rem;'>
    <h2 style='color:#db2777; margin-bottom:1rem;'>Terms & Conditions</h2>
    <p style='color:#1e1b4b; line-height:1.6;'>
    <strong>1. Orders</strong> – All cake orders require a minimum 24-hour advance notice. Custom designs may require 48+ hours.<br><br>
    <strong>2. Payment</strong> – A 50% advance is required to confirm orders above ₹1000. Full payment must be made before pickup.<br><br>
    <strong>3. Cancellations</strong> – Orders cancelled within 12 hours of pickup time are non-refundable. Earlier cancellations receive 50% refund.<br><br>
    <strong>4. Allergies</strong> – Please inform us of any allergies. While we take precautions, our kitchen handles nuts, dairy, and gluten.<br><br>
    <strong>5. Storage</strong> – Fresh cream cakes must be refrigerated and consumed within 24-48 hours.<br><br>
    <strong>6. Photo Accuracy</strong> – Reference photos are for inspiration. Actual cakes may vary slightly based on availability and craftmanship.<br><br>
    <strong>7. Liability</strong> – We are not liable for allergic reactions if allergens were not disclosed at order time.<br><br>
    By placing an order you agree to these terms.
    </p>
    </div>""", unsafe_allow_html=True)


# --- MAIN CONTROLLER ---

def main():
    with st.sidebar:
        st.markdown("<h2 style='font-family: Pacifico; color: #f472b6;'>Glaze & Grace</h2>", unsafe_allow_html=True)
        st.image("https://cdn-icons-png.flaticon.com/512/3081/3081967.png", width=80)
        
        NAV_MAP = {
            "🏠 Home": "home",
            "🎂 Order Cake": "order",
            "📦 Track Orders": "track",
            "📜 Terms & Conditions": "terms"
        }
        
        if st.session_state.get('page') == 'admin':
            NAV_MAP["🔒 Kitchen"] = "admin"
        
        REV_NAV_MAP = {v: k for k, v in NAV_MAP.items()}
        
        current_page = st.session_state.get('page', 'home')
        current_nav = REV_NAV_MAP.get(current_page, "🏠 Home")
        
        selected_page = st.radio(
            "Navigation", 
            list(NAV_MAP.keys()), 
            index=list(NAV_MAP.keys()).index(current_nav) if current_nav in NAV_MAP else 0,
            label_visibility="collapsed"
        )
        
        if selected_page in NAV_MAP and NAV_MAP[selected_page] != st.session_state['page']:
            st.session_state['page'] = NAV_MAP[selected_page]
            st.rerun()

        # Large spacer to hide admin portal
        for _ in range(100):
            st.sidebar.write("")
            
        st.sidebar.divider()
        if st.sidebar.button("🔒 Kitchen Portal", use_container_width=True):
            st.session_state['page'] = 'admin'
            st.rerun()

    if st.session_state['page'] == 'home':
        home_view()
    elif st.session_state['page'] == 'order':
        order_view()
    elif st.session_state['page'] == 'admin':
        admin_view()
    elif st.session_state['page'] == 'track':
        track_orders_view()
    elif st.session_state['page'] == 'terms':
        terms_view()

if __name__ == "__main__":
    init_db()
    main()
