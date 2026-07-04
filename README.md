# ShopEase - Full Stack E-Commerce Store

Modern Django e-commerce project built for the CodeAlpha internship task.

## 1. Project Setup Commands

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## 2. Folder Structure

```text
ecommerce_store/
├── manage.py
├── requirements.txt
├── README.md
├── ecommerce_store/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── store/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── context_processors.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── utils.py
│   └── views.py
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── products.html
│   ├── product_detail.html
│   ├── cart.html
│   ├── checkout.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── admin_dashboard.html
│   ├── about.html
│   ├── contact.html
│   └── order_confirmation.html
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
└── media/
```

## 3. Database Migration Commands

```bash
python manage.py makemigrations
python manage.py migrate
```

## 4. Run Server Commands

```bash
python manage.py runserver
```

## 5. Testing Instructions

1. Create a superuser and sign in at `/admin/`.
2. Add categories and products.
3. Open the home page, browse products, and add items to cart.
4. Register a new account, log in, and complete checkout.
5. Confirm the order appears in the dashboard and admin panel.

## 6. Deployment Guide

1. Set `DEBUG=False` and a strong `SECRET_KEY` in environment variables.
2. Configure `ALLOWED_HOSTS` for your domain.
3. Use PostgreSQL or MySQL in production by setting `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.
4. Run `python manage.py collectstatic`.
5. Serve static files with WhiteNoise or a CDN.
6. Put the app behind Gunicorn or another WSGI server and reverse proxy it with Nginx.
