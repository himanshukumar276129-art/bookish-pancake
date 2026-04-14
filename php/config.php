<?php
/**
 * Vision Sign – Configuration
 * Central configuration for the entire application
 */

// Prevent direct access
if (!defined('VISION_SIGN')) {
    define('VISION_SIGN', true);
}

// ============================================================
// Environment
// ============================================================
define('APP_NAME', 'Vision Sign');
define('APP_VERSION', '1.0.0');
define('APP_ENV', 'development'); // 'development' | 'production'
define('APP_URL', 'http://localhost');
define('APP_DEBUG', APP_ENV === 'development');

// ============================================================
// Database Configuration
// ============================================================
define('DB_HOST', 'localhost');
define('DB_PORT', 3306);
define('DB_NAME', 'vision_sign');
define('DB_USER', 'root');
define('DB_PASS', '');
define('DB_CHARSET', 'utf8mb4');

// ============================================================
// JWT Configuration
// ============================================================
define('JWT_SECRET', 'vs_secret_key_change_in_production_2026');
define('JWT_ALGORITHM', 'HS256');
define('JWT_EXPIRY', 86400 * 7); // 7 days in seconds

// ============================================================
// OAuth Configuration
// ============================================================
// Google OAuth 2.0
define('GOOGLE_CLIENT_ID', 'YOUR_GOOGLE_CLIENT_ID');
define('GOOGLE_CLIENT_SECRET', 'YOUR_GOOGLE_CLIENT_SECRET');
define('GOOGLE_REDIRECT_URI', APP_URL . '/vision-sign/php/auth/google_callback.php');

// GitHub OAuth
define('GITHUB_CLIENT_ID', 'YOUR_GITHUB_CLIENT_ID');
define('GITHUB_CLIENT_SECRET', 'YOUR_GITHUB_CLIENT_SECRET');
define('GITHUB_REDIRECT_URI', APP_URL . '/vision-sign/php/auth/github_callback.php');

// ============================================================
// Python AI Server
// ============================================================
define('AI_SERVER_URL', 'http://localhost:5000');
define('AI_TIMEOUT', 30); // seconds

// ============================================================
// File Paths
// ============================================================
define('ROOT_PATH', dirname(__DIR__));
define('PHP_PATH', __DIR__);
define('UPLOAD_PATH', ROOT_PATH . '/uploads');
define('LOG_PATH', ROOT_PATH . '/logs');

// ============================================================
// Security
// ============================================================
define('CORS_ALLOWED_ORIGINS', '*');
define('RATE_LIMIT_PER_MINUTE', 60);
define('MAX_UPLOAD_SIZE', 10 * 1024 * 1024); // 10MB

// ============================================================
// Subscription Plans
// ============================================================
define('PLANS', [
    'free' => [
        'name' => 'Free Plan',
        'price' => 0,
        'daily_limit' => 50,
        'features' => ['Basic AI model', 'Limited daily usage', 'Text output only']
    ],
    'premium' => [
        'name' => 'Premium Plan',
        'price' => 99,
        'daily_limit' => -1, // unlimited
        'features' => ['Advanced AI model', 'Unlimited usage', 'Speech output', 'Priority support', 'Conversation history']
    ],
    'ngo_special' => [
        'name' => 'NGO / Govt Special',
        'price' => 500,
        'billing' => 'yearly',
        'daily_limit' => -1,
        'features' => ['All Premium features', 'Yearly billing', 'Subsidized rate', 'Bulk accounts']
    ]
]);

// ============================================================
// Session Configuration
// ============================================================
ini_set('session.cookie_httponly', 1);
ini_set('session.cookie_secure', APP_ENV === 'production' ? 1 : 0);
ini_set('session.use_strict_mode', 1);

// Error reporting
if (APP_DEBUG) {
    error_reporting(E_ALL);
    ini_set('display_errors', 1);
} else {
    error_reporting(0);
    ini_set('display_errors', 0);
}

// Timezone
date_default_timezone_set('Asia/Kolkata');
