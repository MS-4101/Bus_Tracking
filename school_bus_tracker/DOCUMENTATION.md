# 🚌 BusTrack Pro — Complete Setup & Documentation

## Project Overview

**BusTrack Pro** is a Django-based school bus tracking platform with:
- Real-time WhatsApp notifications to parents via Twilio
- Three separate dashboards: School Admin, Bus Staff, Parent
- Per-trip pickup/drop marking by bus staff
- Automatic WhatsApp alerts at every stage

---

## Project Structure

```
school_bus_tracker/
├── manage.py
├── requirements.txt
├── .env.example
├── logs/
├── media/
├── static/
│   ├── css/main.css
│   ├── js/main.js
│   └── images/          ← Add your background images here
├── staticfiles/         ← Auto-generated on collectstatic
├── templates/
│   ├── base.html
│   ├── landing/index.html
│   ├── accounts/login.html
│   ├── dashboard/
│   │   ├── school_dashboard.html
│   │   └── parent_dashboard.html
│   ├── buses/
│   │   ├── staff_dashboard.html
│   │   ├── trip_detail.html
│   │   ├── manage_buses.html
│   │   ├── add_bus.html
│   │   ├── manage_students.html
│   │   ├── add_student.html
│   │   └── trip_history.html
│   └── notifications/
│       └── logs.html
├── school_bus_tracker/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── apps/
    ├── accounts/         ← User, School, ParentProfile
    ├── buses/            ← Bus, Student, BusTrip, StudentPickup
    ├── notifications/    ← NotificationLog + WhatsApp service
    └── dashboard/        ← Landing page + role dashboards
```

---

## Step 1 — Prerequisites

Install on your server:
- Python 3.10+
- MySQL 8.0+
- pip

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-pip python3-venv mysql-server libmysqlclient-dev
```

---

## Step 2 — Project Setup

```bash
# 1. Clone / copy project to server
cd /var/www/
# Copy school_bus_tracker folder here

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Step 3 — MySQL Database Setup

```sql
-- Log into MySQL
mysql -u root -p

-- Create database
CREATE DATABASE school_bus_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Create user (replace 'yourpassword')
CREATE USER 'bustrack_user'@'localhost' IDENTIFIED BY 'yourpassword';
GRANT ALL PRIVILEGES ON school_bus_db.* TO 'bustrack_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

---

## Step 4 — Environment Variables

```bash
# Copy example file
cp .env.example .env

# Edit .env
nano .env
```

Fill in your `.env`:
```env
SECRET_KEY=generate-a-random-50-char-string
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,localhost

DB_NAME=school_bus_db
DB_USER=bustrack_user
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=3306

TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

---

## Step 5 — Load .env in settings

Add this at the top of `school_bus_tracker/settings.py`:

```python
from dotenv import load_dotenv
load_dotenv()
```

---

## Step 6 — Django Setup

```bash
# Run migrations (creates all tables)
python manage.py makemigrations accounts buses notifications dashboard
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser (school admin)
python manage.py createsuperuser
```

---

## Step 7 — First Time Setup via Admin Panel

```
http://yourdomain.com/admin/
```

### 7a — Create School

1. Go to **Admin > Accounts > Schools > Add School**
2. Fill: Name, Address, City, Phone, Email
3. Set `admin_user` to your superuser

### 7b — Create School Admin User

Already done via `createsuperuser`. Make sure:
- `role = school` is set in Users admin

### 7c — Add Buses

Via the web interface: Login as School Admin → Dashboard → **Add Bus**

Or via Django Admin: **Buses > Bus > Add**

### 7d — Add Students

School Admin → **Students → Add Student**

Fill in:
- Student details (name, class, ID)
- Pickup/Drop location
- Parent WhatsApp number (format: +91XXXXXXXXXX)
- Assign to bus

---

## Step 8 — Twilio WhatsApp Setup

### Testing (Free Sandbox):

1. Go to https://console.twilio.com
2. Sign up free
3. Go to **Messaging > Try it out > Send a WhatsApp message**
4. Note your Sandbox number: `whatsapp:+14155238886`
5. Each parent must send `join <sandbox-keyword>` to the sandbox number once to opt-in
6. Add your TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN to `.env`

### Production WhatsApp:

1. Apply for WhatsApp Business API approval in Twilio console
2. Get approved phone number
3. Update `TWILIO_WHATSAPP_FROM=whatsapp:+91XXXXXXXXXX` in `.env`
4. No opt-in required from parents

---

## Step 9 — Production Deployment (Nginx + Gunicorn)

### Gunicorn service file:

```bash
sudo nano /etc/systemd/system/bustrack.service
```

```ini
[Unit]
Description=BusTrack Pro Gunicorn
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/school_bus_tracker
ExecStart=/var/www/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/run/bustrack.sock \
    school_bus_tracker.wsgi:application
EnvironmentFile=/var/www/school_bus_tracker/.env
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl start bustrack
sudo systemctl enable bustrack
```

### Nginx config:

```bash
sudo nano /etc/nginx/sites-available/bustrack
```

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    location /static/ {
        alias /var/www/school_bus_tracker/staticfiles/;
    }

    location /media/ {
        alias /var/www/school_bus_tracker/media/;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:/run/bustrack.sock;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/bustrack /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### HTTPS (Let's Encrypt):

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

---

## Workflow — How It Works

### Daily Flow (Morning Trip)

```
School Admin/Bus Staff logs in
         ↓
Bus Staff → Login with Bus ID + Password
         ↓
Staff Dashboard → Click "Start Morning Trip"
         ↓
System creates BusTrip + StudentPickup records
         ↓
WhatsApp sent to ALL parents:
"Bus [name] has departed from [school] at [time]"
         ↓
Bus travels to pickup stops
         ↓
Staff clicks student → Mark as Picked / Absent
         ↓
Instant WhatsApp to parent:
"[Child name] picked up at [location] at [time]"
         ↓
All students done → Staff clicks "Complete Trip"
         ↓
WhatsApp to all parents:
"Bus has arrived at school safely"
```

### Afternoon Trip (School Dismissal)

```
Bus Staff → Start Afternoon Trip
         ↓
WhatsApp to all parents: Bus departed school
         ↓
Staff marks each student as "Dropped"
         ↓
WhatsApp: "[Child] dropped at [location] at [time]"
         ↓
Complete Trip → Final notification
```

---

## User Roles & Access

| Role | Login Type | Dashboard | Actions |
|------|-----------|-----------|---------|
| School Admin | Username + Password | Full school dashboard | Add buses, students, view all trips |
| Bus Staff | Bus Login ID + Password | Bus staff dashboard | Start trips, mark pickup/drop |
| Parent | Username + Password | My Children view | View child status, notification history |

---

## Adding Background Images

The landing page has 4 sections that expect background images.
Place them in `/static/images/` and they will auto-load:

| Section | File | Current |
|---------|------|---------|
| Hero (section 1) | `hero-bg.jpg` | Placeholder |
| Worried parent (section 2) | `worried-parent.jpg` | Placeholder |
| WhatsApp (section 5) | `whatsapp-demo.jpg` | Placeholder |
| CTA (section 9) | `cta-bg.jpg` | Gradient |

To activate, uncomment the `background-image` CSS in `landing/index.html`.

---

## Database Models Reference

### Key Tables

| Model | Table | Purpose |
|-------|-------|---------|
| User | accounts_user | All users (admin/staff/parent) |
| School | accounts_school | School details |
| Bus | buses_bus | Each school bus |
| BusStaff | buses_busstaff | Driver/attendant per bus |
| Student | buses_student | Student + parent contact |
| BusTrip | buses_bustrip | Each daily trip |
| StudentPickup | buses_studentpickup | Per-student pickup/drop record |
| NotificationLog | notifications_notificationlog | All WhatsApp messages sent |

---

## API Endpoints (AJAX)

| Method | URL | Action |
|--------|-----|--------|
| POST | `/buses/staff/pickup/<id>/mark/` | Mark student picked/dropped/absent |
| POST | `/buses/staff/start-trip/` | Start a new trip |
| POST | `/buses/staff/trip/<id>/complete/` | Complete trip |

---

## Troubleshooting

### WhatsApp not sending?
- Check Twilio credentials in `.env`
- Sandbox: Parents must opt-in first (`join <keyword>`)
- Check notification logs: `/notifications/logs/`

### MySQL connection error?
- Verify DB credentials in `.env`
- Check MySQL is running: `sudo systemctl status mysql`
- Verify database exists: `mysql -u root -p -e "show databases;"`

### Static files not loading?
- Run `python manage.py collectstatic`
- Check Nginx `location /static/` path is correct

### Bus staff can't login?
- Check Bus Login ID in School Admin → Buses
- Reset password via Django admin if needed

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10 + Django 4.2 |
| Database | MySQL 8.0 |
| Frontend | HTML5, CSS3, Vanilla JS |
| Fonts | Sora + Inter (Google Fonts) |
| Icons | Font Awesome 6 |
| WhatsApp | Twilio WhatsApp API |
| Web Server | Nginx + Gunicorn |
| SSL | Let's Encrypt (Certbot) |

---

*BusTrack Pro — Built for student safety.*
