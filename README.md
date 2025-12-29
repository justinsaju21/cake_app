# Glaze & Grace - Cake Ordering Service 🎂

A beautiful, full-featured cake ordering web application built with Streamlit.

## Features

- **🎨 Custom Cake Designer** - Choose flavors, shapes, toppings, and upload reference photos
- **💰 Real-time Pricing** - Instant cost calculations as you customize
- **📧 Email Notifications** - Automatic order confirmations to customers and shop owner
- **📱 Order Tracking** - Customers can track their cake status using phone number
- **💸 UPI Payment Integration** - Direct payment via UPI apps
- **🔒 Admin Dashboard** - Hidden kitchen portal for managing orders
- **📦 Bulk Downloads** - Download all order files as ZIP

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure secrets:
   - Copy `secrets.toml.example` to `.streamlit/secrets.toml`
   - Add your Google Sheets API credentials
   - Add your email SMTP settings
   - Set your admin password

3. Run the app:
   ```bash
   streamlit run app.py
   ```

## Configuration

### Google Sheets Database
Create a Google Sheet with these columns:
- id, date, name, phone, email, status, payment_status, amount, details

### Email Settings
Add to `.streamlit/secrets.toml`:
```toml
[email]
smtp_server = "smtp.gmail.com"
smtp_port = 587
sender_email = "your-email@gmail.com"
sender_password = "your-app-password"
```

## License
MIT
