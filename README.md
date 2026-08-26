# CodeAlpha E-commerce Store

> **Developed for the CodeAlpha Full Stack Development Internship — Task 1**

A complete, fully functional e-commerce web application built with Python, Django, HTML, CSS, and Vanilla JavaScript. No frontend frameworks, no Bootstrap — every line of CSS and JavaScript is hand-written.

---

## Project Description

This project is a full-stack e-commerce store that allows users to browse products, manage a shopping cart, register/login, and place orders. It demonstrates a complete Django web application including authentication, database-driven content, session management, form validation, AJAX interactions, and a responsive UI.

---

## CodeAlpha Task 1 — Requirements Satisfied

| Requirement | Implementation |
|---|---|
| Product listings | Dynamic product grid with search, category filter, price filter |
| Shopping cart | Session-based cart with add/remove/update/clear; AJAX updates |
| Product details page | Full product info with quantity selector and stock validation |
| Order processing | Atomic transaction: stock check → order creation → stock reduction → cart clear |
| User registration & login | Django's built-in auth + custom registration/profile forms |
| Database storage | SQLite with Django ORM — Products, Users, Orders all persisted |

---

## Features

- **Product Listings** — Browse all products with category filters, text search, and price range filter
- **Product Detail** — Full product page with quantity selector, stock availability, and related products
- **Shopping Cart** — Session-based cart, AJAX add/remove/update, real-time badge count
- **Checkout** — Secure shipping form, server-side price/total calculation, stock verification
- **Order Processing** — Atomic DB transaction, stock reduction, order confirmation page
- **Order History** — Per-user order list and detailed order view (user-isolated)
- **User Authentication** — Register, login, logout using Django's built-in auth system
- **User Profile** — View and update personal information and shipping defaults
- **Django Admin** — Full CRUD for products, categories, orders, and users
- **Sample Data** — Management command seeds 6 categories and 15 realistic products
- **Responsive Design** — Mobile-first CSS with breakpoints at 900 px and 600 px
- **Security** — CSRF protection, password hashing, server-side validation, user isolation

---

## Technologies Used

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Django 5.0 |
| Frontend | HTML5, CSS3, Vanilla JavaScript (ES6) |
| Database | SQLite (via Django ORM) |
| Image handling | Pillow |
| Authentication | Django's built-in auth framework |

---

## Project Structure

```
CodeAlpha_EcommerceStore/
├── manage.py
├── requirements.txt
├── .gitignore
├── README.md
│
├── ecommerce/               # Django project configuration
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── store/                   # Main application
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   ├── management/
│   │   └── commands/
│   │       └── seed_products.py
│   ├── templates/
│   │   └── store/
│   │       ├── base.html
│   │       ├── home.html
│   │       ├── products.html
│   │       ├── product_detail.html
│   │       ├── cart.html
│   │       ├── checkout.html
│   │       ├── order_success.html
│   │       ├── orders.html
│   │       ├── order_detail.html
│   │       ├── login.html
│   │       ├── register.html
│   │       ├── logout_confirm.html
│   │       ├── profile.html
│   │       ├── 404.html
│   │       └── 500.html
│   ├── static/
│   │   └── store/
│   │       ├── css/style.css
│   │       └── js/main.js
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── context_processors.py
│   ├── forms.py
│   ├── models.py
│   ├── signals.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
│
├── media/                   # User-uploaded product images
└── static/                  # Project-level static files
```

---

## Database Models

| Model | Key Fields |
|---|---|
| `Category` | name, slug, description |
| `Product` | name, slug, description, price (Decimal), image, category (FK), stock, available, timestamps |
| `Order` | user (FK), status, total_amount, shipping fields (6), timestamps |
| `OrderItem` | order (FK), product (FK), product_name (snapshot), quantity, price (snapshot) |
| `UserProfile` | user (OneToOne), phone, address, city, state, postal_code, country |

---

## Prerequisites

- Python 3.10 or higher
- pip

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd CodeAlpha_EcommerceStore
```

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run database migrations

```bash
python manage.py migrate
```

### 5. Seed sample data (15 products across 6 categories)

```bash
python manage.py seed_products
```

To wipe existing data and re-seed:

```bash
python manage.py seed_products --clear
```

### 6. Create a superuser (for Django admin)

```bash
python manage.py createsuperuser
```

Follow the prompts to set a username, email, and password.

### 7. Start the development server

```bash
python manage.py runserver
```

The application will be available at **http://127.0.0.1:8000/**

---

## Important URLs

| URL | Description |
|---|---|
| `http://127.0.0.1:8000/` | Homepage |
| `http://127.0.0.1:8000/products/` | Product listing |
| `http://127.0.0.1:8000/products/<slug>/` | Product detail |
| `http://127.0.0.1:8000/cart/` | Shopping cart |
| `http://127.0.0.1:8000/checkout/` | Checkout (login required) |
| `http://127.0.0.1:8000/orders/` | Order history (login required) |
| `http://127.0.0.1:8000/register/` | User registration |
| `http://127.0.0.1:8000/login/` | User login |
| `http://127.0.0.1:8000/profile/` | User profile (login required) |
| `http://127.0.0.1:8000/admin/` | Django admin panel |

---

## How to Use the Application

1. **Browse products** — Visit `/products/` to see all available products. Use the sidebar to filter by category or price.
2. **View a product** — Click "View Details" on any product card to open the full product page.
3. **Add to cart** — Select a quantity and click "Add to Cart". The cart badge in the navbar updates instantly.
4. **Register / Login** — Create an account at `/register/` or sign in at `/login/`.
5. **Checkout** — Navigate to `/cart/` then click "Proceed to Checkout". Fill in your shipping details and click "Place Order".
6. **Order history** — View all your past orders at `/orders/`. Click any order to see its full details.
7. **Admin panel** — Log in at `/admin/` with your superuser credentials to manage products, orders, categories, and users.

---

## Running Tests

```bash
python manage.py test store
```

To see verbose output:

```bash
python manage.py test store --verbosity=2
```

The test suite covers:
- Model behaviour (Product, Order, OrderItem, UserProfile)
- Product listing, search, and category filtering
- Product detail page and 404 handling
- User registration, login, and logout
- Cart add, remove, update, clear, and stock validation
- Checkout authentication guard and empty cart guard
- Order creation, server-side total calculation, and stock reduction
- Order history and strict user isolation
- User profile view and update

---

## Django Admin

1. Start the server: `python manage.py runserver`
2. Navigate to `http://127.0.0.1:8000/admin/`
3. Log in with your superuser credentials
4. From the admin panel you can:
   - Add, edit, or delete **Products** and **Categories**
   - View and update **Order** statuses
   - Inspect **Order Items**
   - Manage **User Profiles**

---

## Security Notes

- CSRF protection is enabled on all POST forms
- Passwords are hashed using Django's PBKDF2 algorithm — never stored in plain text
- Order totals are always calculated server-side — no client-submitted prices are trusted
- Stock is verified server-side before every order
- Users can only access their own orders (404 returned for other users' orders)
- `DEBUG = True` is set for development only — change to `False` and set `ALLOWED_HOSTS` for production
- The `SECRET_KEY` in `settings.py` is for development only — replace with a secret environment variable in production

---

## Future Improvements

- Product image upload in admin with thumbnail previews
- Pagination for product listing and order history
- Product reviews and ratings
- Coupon/discount code system
- Email order confirmation (Django email backend)
- Payment gateway integration (Stripe or PayPal sandbox)
- Wishlist / saved items
- Advanced search with Elasticsearch
- Production deployment configuration (Gunicorn + Nginx + PostgreSQL)
- REST API with Django REST Framework

---

## License

This project was developed for educational purposes as part of the **CodeAlpha Full Stack Development Internship — Task 1**.
