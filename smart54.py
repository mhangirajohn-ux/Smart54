import os
import smtplib
import uuid
from datetime import datetime
from email.message import EmailMessage
from flask import Flask, request, render_template_string, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename

# ================= CONFIGURATION =================
app = Flask(__name__)
app.secret_key = "SMART54_SECRET_KEY_SECURE"

# File Upload Configuration
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Security & Email
ADMIN_PIN = "2017"
ADMIN_EMAIL = "mhangirajohn@gmail.com"
# ⚠️ Use Environment Variables for these in production!
SMTP_EMAIL = "mhangirajohn@gmail.com"
SMTP_PASSWORD = "YOUR_GMAIL_APP_PASSWORD"

# ================= DATA STORE (In-Memory) =================
ZIM_CITIES = [
    "Harare", "Bulawayo", "Chitungwiza", "Gweru", "Mutare", "Masvingo",
    "Kwekwe", "Kadoma", "Chegutu", "Marondera", "Bindura", "Rusape",
    "Victoria Falls", "Hwange", "Kariba", "Beitbridge", "Chipinge",
    "Plumtree", "Gwanda", "Lupane"
]

CATEGORIES = [
    "Maids", "Garden Boys", "Teachers", "Office Managers",
    "Drivers", "Security Guards", "Builders", "IT & Tech",
    "General Workers", "Real Estate", "Cars", "Other"
]

# Initial Demo Data
jobs_list = [
    {
        "id": "demo-1",
        "title": "Senior Office Manager",
        "category": "Office Managers",
        "city": "Harare",
        "salary": "800",
        "desc": "Looking for an experienced office manager for a CBD firm. Must have 5 years experience handling accounts and staff.",
        "image": None,
        "date": "07 Feb 2026",
        "verified": True
    },
    {
        "id": "demo-2",
        "title": "House for Rent - Burnside",
        "category": "Real Estate",
        "city": "Bulawayo",
        "salary": "450",
        "desc": "3 Bedroom house in Burnside, borehole water available, solar backup. Secure wall and gate.",
        "image": None,
        "date": "06 Feb 2026",
        "verified": True
    }
]


# ================= HELPER FUNCTIONS =================
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ================= HTML TEMPLATE =================
HTML_TEMPLATE = """
<!doctype html>
<html lang="en" data-bs-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Smart54 — Zimbabwe Marketplace</title>

  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
  <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">

  <style>
    :root {
        --brand: #0d6efd;
        --accent: #7cff00; 
        --card-bg: #ffffff;
        --body-bg: #f8f9fa;
    }

    /* Dark Mode Variables */
    [data-bs-theme="dark"] {
        --card-bg: #2b3035;
        --body-bg: #212529;
    }

    body { 
        font-family:'Segoe UI', system-ui, sans-serif; 
        background-color: var(--body-bg);
        transition: background-color 0.3s; 
    }

    /* Hero Section */
    .hero {
        background: linear-gradient(135deg, #004e92 0%, #000428 100%);
        color: white;
        border-radius: 1rem;
        padding: 3rem 2rem;
        position: relative;
        overflow: hidden;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }

    /* Cards */
    .card-post {
        background-color: var(--card-bg);
        transition: transform .2s, box-shadow .2s;
        border: none;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        height: 100%;
        overflow: hidden;
        border-radius: 0.75rem;
    }
    .card-post:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 20px rgba(0,0,0,0.1);
    }
    .img-thumb {
        height: 200px;
        width: 100%;
        object-fit: cover;
    }

    /* Buttons */
    .btn-brand { background-color: var(--accent); color: #000; font-weight: bold; border: none; }
    .btn-brand:hover { background-color: #6ce000; }
    .whatsapp-btn { background-color: #25D366; color: white; border: none; }
    .whatsapp-btn:hover { background-color: #1da851; color: white; }

    /* VIEW MODES CSS logic */
    
    /* 1. PC MODE (Default or toggled) */
    body.view-pc .sidebar-container { display: block; }
    body.view-pc .mobile-filter-trigger { display: none; }
    body.view-pc .listings-grid { 
        display: grid; 
        grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); 
        gap: 1.5rem; 
    }

    /* 2. PHONE MODE (Toggled) */
    body.view-phone .sidebar-container { display: none; } /* Hide sidebar */
    body.view-phone .mobile-filter-trigger { display: block; } /* Show filter button */
    body.view-phone .listings-grid { 
        display: flex; 
        flex-direction: column; 
        gap: 1rem; 
    }
    body.view-phone .card-post {
        flex-direction: row; /* Horizontal cards for phone mode option */
        height: auto;
    }
    body.view-phone .img-thumb {
        height: 100%;
        width: 120px; /* Fixed width for image on left */
        min-height: 140px;
    }
    body.view-phone .card-body {
        padding: 1rem;
    }

    /* Floating Alerts */
    .alert-floating { position: fixed; top: 80px; right: 20px; z-index: 9999; min-width: 300px; }
  </style>
</head>
<body class="view-pc"> <nav class="navbar navbar-expand-lg sticky-top shadow-sm bg-body-tertiary">
    <div class="container-fluid px-4">
      <a class="navbar-brand fw-bold" href="/">
        <i class="fas fa-handshake text-primary me-1"></i>Smart<span class="text-primary">54</span>🇿🇼
      </a>

      <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navMain">
        <span class="navbar-toggler-icon"></span>
      </button>

      <div class="collapse navbar-collapse" id="navMain">
        <ul class="navbar-nav me-auto mb-2 mb-lg-0">
          <li class="nav-item"><a class="nav-link active" href="/">Browse</a></li>
        </ul>

        <div class="d-flex align-items-center gap-2 flex-wrap">
           
           <div class="btn-group btn-group-sm" role="group">
             <button type="button" class="btn btn-outline-secondary active" id="btn-pc" onclick="setView('pc')" title="PC Mode">
                <i class="fas fa-desktop"></i> PC
             </button>
             <button type="button" class="btn btn-outline-secondary" id="btn-phone" onclick="setView('phone')" title="Phone Mode">
                <i class="fas fa-mobile-alt"></i> Phone
             </button>
           </div>

           <div class="vr mx-2"></div>

           <button class="btn btn-outline-secondary btn-sm" onclick="playWelcome()">
             <i class="fas fa-volume-up"></i>
           </button>

           <button class="btn btn-outline-dark btn-sm" id="themeToggle" onclick="toggleTheme()">
             <i class="fas fa-moon"></i>
           </button>

           <button class="btn btn-brand btn-sm rounded-pill px-3 ms-2" data-bs-toggle="offcanvas" data-bs-target="#offcanvasPost">
            <i class="fa fa-plus me-1"></i> Post Ad
           </button>
        </div>
      </div>
    </div>
  </nav>

  <div class="container mt-3">
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        <div class="alert-floating">
        {% for category, message in messages %}
          <div class="alert alert-{{ category }} alert-dismissible fade show shadow" role="alert">
            {{ message }}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
          </div>
        {% endfor %}
        </div>
      {% endif %}
    {% endwith %}
  </div>

  <main class="container-fluid px-4 my-4">

    <div class="hero mb-4">
      <div class="row align-items-center">
        <div class="col-md-7">
          <h1 class="fw-bold display-5">Find Jobs & Homes in <span style="color:var(--accent)">Zimbabwe</span></h1>
          <p class="lead opacity-75">Secure, verified, and simple. No clutter, just results.</p>

          <form action="/" method="GET" class="d-flex gap-2 mt-4 bg-white p-2 rounded-pill shadow-sm" style="max-width: 500px;">
             <input name="q" class="form-control border-0 rounded-pill ps-3" type="search" placeholder="Search (e.g. Driver, Avondale)" value="{{ request.args.get('q', '') }}">
             <button class="btn btn-primary rounded-pill px-4" type="submit">Search</button>
          </form>
        </div>
        <div class="col-md-5 text-center d-none d-md-block">
            <i class="fas fa-city fa-6x text-white opacity-25"></i>
        </div>
      </div>
    </div>

    <div class="mobile-filter-trigger mb-3">
        <button class="btn btn-secondary w-100" type="button" data-bs-toggle="offcanvas" data-bs-target="#offcanvasFilter">
            <i class="fas fa-filter me-2"></i> Show Filters
        </button>
    </div>

    <div class="row">
      <aside class="col-lg-3 mb-4 sidebar-container">
        <div class="card shadow-sm border-0 sticky-top" style="top: 90px;">
          <div class="card-body">
            <h5 class="fw-bold mb-3"><i class="fas fa-filter me-2 text-primary"></i>Filters</h5>
            <form action="/" method="GET">
              <div class="mb-3">
                <label class="small fw-bold text-muted">City</label>
                <select name="city" class="form-select">
                  <option value="">All Cities</option>
                  {% for city in cities %}
                    <option value="{{ city }}" {% if request.args.get('city') == city %}selected{% endif %}>{{ city }}</option>
                  {% endfor %}
                </select>
              </div>

              <div class="mb-3">
                <label class="small fw-bold text-muted">Category</label>
                <select name="category" class="form-select">
                  <option value="">All Categories</option>
                  {% for cat in categories %}
                    <option value="{{ cat }}" {% if request.args.get('category') == cat %}selected{% endif %}>{{ cat }}</option>
                  {% endfor %}
                </select>
              </div>
              <button type="submit" class="btn btn-primary w-100">Apply Filters</button>
              <a href="/" class="btn btn-link w-100 text-decoration-none text-muted small mt-2">Clear Filters</a>
            </form>
          </div>
        </div>
      </aside>

      <section class="col-lg-9 col-12 mx-auto">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <h5 class="fw-bold text-body-secondary">{{ jobs|length }} Results Found</h5>
        </div>

        <div class="listings-grid">
          {% if jobs|length == 0 %}
            <div class="col-12 text-center py-5 bg-body-tertiary rounded w-100">
                <i class="fas fa-search fa-3x text-muted mb-3"></i>
                <p class="text-muted">No results found.</p>
            </div>
          {% endif %}

          {% for job in jobs %}
            <div class="card card-post">
              <div class="position-relative">
                {% if job.image %}
                    <img src="{{ url_for('uploaded_file', filename=job.image) }}" class="img-thumb" alt="Listing">
                {% else %}
                    <div class="img-thumb d-flex align-items-center justify-content-center bg-secondary-subtle text-secondary">
                        <i class="fas fa-camera fa-2x opacity-25"></i>
                    </div>
                {% endif %}
                {% if job.verified %}
                    <span class="position-absolute top-0 start-0 bg-success text-white px-2 py-1 small rounded-bottom-end shadow-sm" style="z-index:2;">
                        <i class="fas fa-check-circle me-1"></i>Verified
                    </span>
                {% endif %}
              </div>

              <div class="card-body d-flex flex-column">
                <div class="d-flex justify-content-between">
                    <small class="text-muted mb-1">{{ job.city }}</small>
                    <small class="text-muted">{{ job.date }}</small>
                </div>
                
                <h5 class="card-title fw-bold text-truncate">{{ job.title }}</h5>
                <span class="badge bg-primary-subtle text-primary border border-primary-subtle mb-2 w-auto align-self-start">{{ job.category }}</span>

                <p class="small text-body-secondary flex-grow-1" style="display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">
                    {{ job.desc }}
                </p>

                <div class="mt-auto pt-3 border-top d-flex justify-content-between align-items-center">
                    <span class="fs-5 fw-bold text-success">${{ job.salary }}</span>
                    <a href="https://wa.me/?text=Hi, interested in {{ job.title }} (${{ job.salary }})." target="_blank" class="btn btn-sm whatsapp-btn rounded-pill px-3">
                        <i class="fab fa-whatsapp"></i> Chat
                    </a>
                </div>
              </div>
            </div>
          {% endfor %}
        </div>
      </section>
    </div>
  </main>

  <div class="offcanvas offcanvas-start" tabindex="-1" id="offcanvasFilter">
    <div class="offcanvas-header">
      <h5 class="offcanvas-title fw-bold">Filters</h5>
      <button type="button" class="btn-close" data-bs-dismiss="offcanvas"></button>
    </div>
    <div class="offcanvas-body">
        <form action="/" method="GET">
            <div class="mb-3">
            <label class="form-label fw-bold">City</label>
            <select name="city" class="form-select">
                <option value="">All Cities</option>
                {% for city in cities %}
                <option value="{{ city }}" {% if request.args.get('city') == city %}selected{% endif %}>{{ city }}</option>
                {% endfor %}
            </select>
            </div>
            <div class="mb-3">
            <label class="form-label fw-bold">Category</label>
            <select name="category" class="form-select">
                <option value="">All Categories</option>
                {% for cat in categories %}
                <option value="{{ cat }}" {% if request.args.get('category') == cat %}selected{% endif %}>{{ cat }}</option>
                {% endfor %}
            </select>
            </div>
            <button class="btn btn-primary w-100">Apply</button>
        </form>
    </div>
  </div>

  <div class="offcanvas offcanvas-end" tabindex="-1" id="offcanvasPost">
    <div class="offcanvas-header bg-light border-bottom">
      <h5 class="offcanvas-title fw-bold">Create New Listing</h5>
      <button type="button" class="btn-close" data-bs-dismiss="offcanvas"></button>
    </div>
    <div class="offcanvas-body p-4">
      <form action="/add_job" method="POST" enctype="multipart/form-data">
        <div class="mb-3">
          <label class="form-label fw-bold">Title</label>
          <input name="title" class="form-control" placeholder="e.g. 3 Bedroom House / Driver" required>
        </div>

        <div class="row">
            <div class="col-6 mb-3">
                <label class="form-label fw-bold">Category</label>
                <select name="category" class="form-select" required>
                    {% for c in categories %}
                    <option value="{{ c }}">{{ c }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="col-6 mb-3">
                <label class="form-label fw-bold">City</label>
                <select name="city" class="form-select" required>
                    {% for c in cities %}
                    <option value="{{ c }}">{{ c }}</option>
                    {% endfor %}
                </select>
            </div>
        </div>

        <div class="mb-3">
          <label class="form-label fw-bold">Price / Salary ($)</label>
          <input name="salary" type="number" class="form-control" placeholder="0.00" required>
        </div>

        <div class="mb-3">
          <label class="form-label fw-bold">Description</label>
          <textarea name="desc" class="form-control" rows="4" placeholder="Full details..." required></textarea>
        </div>

        <div class="mb-3">
          <label class="form-label fw-bold">Photo</label>
          <input type="file" name="image" class="form-control" accept="image/*">
        </div>

        <div class="mb-3 bg-light p-3 rounded border">
            <label class="form-label fw-bold text-danger">Admin PIN</label>
            <input type="password" name="admin_pin" class="form-control" placeholder="Required to post" required>
        </div>

        <button type="submit" class="btn btn-primary w-100 py-2 fw-bold">Publish Now</button>
      </form>
    </div>
  </div>

  <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
  <script>
    // 1. VOICE WELCOME
    function playWelcome() {
        if ('speechSynthesis' in window) {
            const text = "Welcome to Smart 54. Select PC mode for large screens, or Phone mode for mobile.";
            const msg = new SpeechSynthesisUtterance(text);
            window.speechSynthesis.speak(msg);
        } else {
            alert("Voice not supported.");
        }
    }

    // 2. DARK MODE
    function toggleTheme() {
        const html = document.documentElement;
        const icon = document.querySelector("#themeToggle i");
        const newTheme = html.getAttribute("data-bs-theme") === "light" ? "dark" : "light";
        html.setAttribute("data-bs-theme", newTheme);
        icon.className = newTheme === "light" ? "fas fa-moon" : "fas fa-sun";
        localStorage.setItem('theme', newTheme);
    }

    // 3. VIEW MODE (PC vs PHONE)
    function setView(mode) {
        document.body.classList.remove('view-pc', 'view-phone');
        document.body.classList.add('view-' + mode);
        
        // Update Buttons
        document.getElementById('btn-pc').classList.toggle('active', mode === 'pc');
        document.getElementById('btn-phone').classList.toggle('active', mode === 'phone');
        
        // Save preference
        localStorage.setItem('viewMode', mode);
        
        // Adjust grid for col-lg logic in bootstrap if needed, but CSS class handles it
        const sidebar = document.querySelector('.sidebar-container');
        if(mode === 'phone') {
            sidebar.parentElement.classList.remove('row'); // simple hack to reset grid context if needed
        } 
    }

    // LOAD PREFERENCES ON START
    window.addEventListener('DOMContentLoaded', () => {
        // Load Theme
        const savedTheme = localStorage.getItem('theme') || 'light';
        document.documentElement.setAttribute('data-bs-theme', savedTheme);
        document.querySelector("#themeToggle i").className = savedTheme === "light" ? "fas fa-moon" : "fas fa-sun";

        // Load View Mode
        const savedMode = localStorage.getItem('viewMode') || 'pc';
        setView(savedMode);
    });
  </script>
</body>
</html>
"""


# ================= ROUTES =================

@app.route("/")
def home():
    # 1. SEARCH & FILTER LOGIC
    query = request.args.get('q', '').lower()
    city_filter = request.args.get('city')
    cat_filter = request.args.get('category')

    # Start with all jobs
    filtered_jobs = jobs_list

    # Apply Search Text
    if query:
        filtered_jobs = [
            j for j in filtered_jobs
            if query in j['title'].lower() or query in j['desc'].lower()
        ]

    # Apply Dropdown Filters
    if city_filter and city_filter != "":
        filtered_jobs = [j for j in filtered_jobs if j['city'] == city_filter]

    if cat_filter and cat_filter != "":
        filtered_jobs = [j for j in filtered_jobs if j['category'] == cat_filter]

    return render_template_string(
        HTML_TEMPLATE,
        jobs=filtered_jobs,
        cities=ZIM_CITIES,
        categories=CATEGORIES
    )


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route("/add_job", methods=["POST"])
def add_job():
    if request.form.get("admin_pin") != ADMIN_PIN:
        flash("Incorrect PIN! You are not authorized.", "danger")
        return redirect("/")

    image_filename = None
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename != '' and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
            image_filename = unique_name

    new_job = {
        "id": uuid.uuid4().hex,
        "title": request.form["title"],
        "desc": request.form["desc"],
        "city": request.form["city"],
        "category": request.form["category"],
        "salary": request.form["salary"],
        "image": image_filename,
        "date": datetime.now().strftime("%d %b %Y"),
        "verified": True  # Auto-verify admin posts
    }

    jobs_list.insert(0, new_job)
    flash("Listing published successfully!", "success")
    return redirect("/")


@app.route("/report", methods=["POST"])
def report():
    # Email logic remains similar but wrapped in try/except for safety
    try:
        msg = EmailMessage()
        msg["Subject"] = "Smart54 Contact"
        msg["From"] = SMTP_EMAIL
        msg["To"] = ADMIN_EMAIL
        msg.set_content(f"User: {request.form['email']}\n\n{request.form['message']}")

        if "YOUR_GMAIL" in SMTP_PASSWORD:
            print("LOG: Simulation - Email would be sent here.")
            flash("Message simulated (Configure SMTP settings to send real emails).", "info")
        else:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                smtp.login(SMTP_EMAIL, SMTP_PASSWORD)
                smtp.send_message(msg)
            flash("Message sent successfully!", "success")
    except Exception as e:
        flash(f"Error: {str(e)}", "danger")

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
