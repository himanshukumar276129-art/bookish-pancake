# 🤟 Vision Sign – Real-Time AI Sign Language Translator

> Breaking communication barriers between deaf/mute and hearing people using AI-powered Indian Sign Language (ISL) detection and translation.

---

## 🎯 Features

- **🔴 Real-Time Sign Detection** – Uses MediaPipe's 21 hand landmarks for instant ISL gesture recognition
- **🔁 Two-Way Communication** – Sign → Text/Speech AND Text/Speech → Sign
- **🧠 AI Accuracy Scoring** – Confidence percentage for every prediction
- **🤖 3D Sign Avatar** – Interactive Three.js hand model for text-to-sign
- **🔊 Speech Synthesis** – Web Speech API for voice output
- **🎤 Voice Input** – Speech-to-text for spoken input
- **📊 Smart Dashboard** – Track translations, accuracy, and usage
- **🔐 Secure Auth** – JWT + Google OAuth + GitHub OAuth
- **🌙 Dark/Light Mode** – Accessibility-first theme toggle
- **💰 Pricing Plans** – Free, Premium (₹99/month), NGO Special

---

## 📁 Project Structure

```
vision-sign/
├── index.html                  # Main SPA entry point (all 10 pages)
├── css/
│   └── style.css               # Complete design system (1200+ lines)
├── js/
│   └── app.js                  # Full application logic (SPA router, AI, 3D)
├── php/
│   ├── config.php              # Central configuration
│   ├── db/
│   │   └── connection.php      # PDO database connection (singleton)
│   ├── utils/
│   │   └── helpers.php         # JWT, CORS, auth, response helpers
│   ├── auth/
│   │   ├── register.php        # User registration API
│   │   ├── login.php           # User login API
│   │   ├── google_callback.php # Google OAuth 2.0
│   │   └── github_callback.php # GitHub OAuth
│   └── routes/
│       ├── user.php            # User profile & stats API
│       ├── history.php         # Conversation history API
│       ├── subscribe.php       # Subscription management
│       ├── contact.php         # Contact form API
│       ├── detect_sign.php     # Sign detection proxy
│       ├── text_to_sign.php    # Text → sign conversion
│       └── speech.php          # Speech API proxy
├── python/
│   ├── app.py                  # Flask AI server (ISL classifier)
│   └── requirements.txt        # Python dependencies
├── sql/
│   └── schema.sql              # Database schema + seed data
└── README.md
```

---

## ⚙️ Tech Stack

| Layer      | Technology                                      |
|------------|------------------------------------------------|
| Frontend   | HTML5, CSS3 (Custom Design System), JavaScript |
| Backend    | PHP 8+ (APIs), Python Flask (AI Server)        |
| Database   | MySQL / MariaDB                                |
| AI/ML      | MediaPipe Hands, Custom ISL Classifier         |
| 3D         | Three.js (Hand Avatar)                         |
| Auth       | JWT, Google OAuth 2.0, GitHub OAuth            |
| Speech     | Web Speech API (TTS + STT)                     |

---

## 🚀 Setup Instructions

### Prerequisites

- **XAMPP/WAMP** (Apache + PHP 8+ + MySQL)
- **Python 3.9+** (for AI server)
- Modern browser (Chrome/Edge recommended)

### Step 1: Database Setup

```sql
-- Open phpMyAdmin or MySQL CLI
SOURCE /path/to/vision-sign/sql/schema.sql;
```

Or import `sql/schema.sql` through phpMyAdmin.

### Step 2: PHP Configuration

Edit `php/config.php`:

```php
// Database
define('DB_HOST', 'localhost');
define('DB_NAME', 'vision_sign');
define('DB_USER', 'root');
define('DB_PASS', '');

// OAuth (get from Google/GitHub developer console)
define('GOOGLE_CLIENT_ID', 'your_google_client_id');
define('GOOGLE_CLIENT_SECRET', 'your_google_secret');
define('GITHUB_CLIENT_ID', 'your_github_client_id');  
define('GITHUB_CLIENT_SECRET', 'your_github_secret');

// JWT Secret (change in production!)
define('JWT_SECRET', 'your_secure_random_string');
```

### Step 3: Start PHP Server (via XAMPP)

Place the `vision-sign` folder in your XAMPP `htdocs` directory and start Apache + MySQL.

Access: `http://localhost/vision-sign/`

### Step 4: Python AI Server (Optional)

```bash
cd vision-sign/python
pip install -r requirements.txt
python app.py
```

The AI server runs on `http://localhost:5000`. If it's not running, the app uses client-side JavaScript prediction as fallback.

---

## 📱 Website Pages

| #  | Page           | Description                         |
|----|----------------|-------------------------------------|
| 1  | Home           | Hero, features, how it works, CTA   |
| 2  | About          | Mission, technology timeline        |
| 3  | Live Translator| Real-time camera + AI detection     |
| 4  | Sign → Text    | Dedicated sign-to-text mode         |
| 5  | Text → Sign    | Text input + 3D avatar animation    |
| 6  | Dashboard      | Stats, history, user profile        |
| 7  | Login          | Email + Google + GitHub login       |
| 8  | Register       | Account creation                    |
| 9  | Pricing        | Free / Premium / NGO plans          |
| 10 | Contact        | Contact form + info                 |
| 11 | Settings       | Appearance, account, AI, privacy    |

---

## 🔌 API Endpoints

| Method | Endpoint                      | Description              |
|--------|-------------------------------|--------------------------|
| POST   | `/php/auth/register.php`      | Register new user        |
| POST   | `/php/auth/login.php`         | Login with email         |
| GET    | `/php/auth/google_callback.php`| Google OAuth flow       |
| GET    | `/php/auth/github_callback.php`| GitHub OAuth flow       |
| GET    | `/php/routes/user.php`        | Get user profile         |
| GET    | `/php/routes/user.php?action=stats`| Get user stats      |
| GET    | `/php/routes/history.php`     | Get conversation history |
| POST   | `/php/routes/history.php?action=add`| Add history entry   |
| POST   | `/php/routes/subscribe.php`   | Update subscription      |
| POST   | `/php/routes/detect_sign.php` | Detect sign (proxy to AI)|
| POST   | `/php/routes/text_to_sign.php`| Convert text → sign data |
| POST   | `/php/routes/speech.php`      | TTS proxy                |
| POST   | `/php/routes/contact.php`     | Submit contact form      |

---

## 🧠 AI Model Details

### ISL Sign Detection

- **21 hand landmarks** via MediaPipe Hands
- **Feature extraction**: finger states, angles, distances, hand openness
- **Classification**: Rule-based geometric classifier (v1.0)
- **Supported signs**: 26 alphabets (A-Z) + 20+ common words
- **Sentence builder**: Accumulates stable signs into sentences with basic NLP

### Confidence Scoring

- Each prediction includes a confidence score (0-100%)
- Signs require sustained gesture (3+ frames) for sentence formation
- Color-coded: 🟢 >80% | 🟡 60-80% | 🔴 <60%

---

## 💰 Pricing Plans

| Plan        | Price           | Features                            |
|-------------|-----------------|-------------------------------------|
| Free        | ₹0/forever      | 50 daily translations, basic AI     |
| Premium     | ₹99/month       | Unlimited, advanced AI, speech, 3D  |
| NGO Special | <₹500/year      | All Premium, bulk accounts, support |

---

## 🔐 Security

- **JWT Authentication** with secure token management
- **OAuth 2.0** for Google and GitHub
- **bcrypt** password hashing (cost 12)
- **CORS** headers for API security
- **Prepared statements** for SQL injection prevention
- **Input sanitization** on all endpoints

---

## 📄 License

MIT License – Built for social impact & accessibility.

---

<p align="center">
  Built with ❤️ for the deaf and hearing-impaired community<br>
  <strong>Vision Sign</strong> – Every gesture matters.
</p>
