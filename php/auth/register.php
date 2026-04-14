<?php
/**
 * Vision Sign – User Registration
 * POST /php/auth/register.php
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$data = getJsonBody();

// Validate
$name     = sanitize($data['name'] ?? '');
$email    = sanitize($data['email'] ?? '');
$password = $data['password'] ?? '';

if (empty($name) || strlen($name) < 2) {
    errorResponse('Name must be at least 2 characters');
}

if (!isValidEmail($email)) {
    errorResponse('Please enter a valid email address');
}

if (strlen($password) < 6) {
    errorResponse('Password must be at least 6 characters');
}

// Check if email exists
$existing = db()->fetchOne("SELECT id FROM users WHERE email = ?", [$email]);
if ($existing) {
    errorResponse('An account with this email already exists');
}

// Create user
$hashedPassword = hashPassword($password);
$userId = db()->insert(
    "INSERT INTO users (name, email, password_hash, provider, is_verified) VALUES (?, ?, ?, 'local', 1)",
    [$name, $email, $hashedPassword]
);

// Create free subscription
db()->insert(
    "INSERT INTO subscriptions (user_id, plan, price) VALUES (?, 'free', 0.00)",
    [$userId]
);

// Generate JWT
$token = generateJWT([
    'user_id' => $userId,
    'email'   => $email,
    'name'    => $name,
    'role'    => 'user'
]);

// Store session
db()->insert(
    "INSERT INTO sessions (user_id, token, ip_address, user_agent, expires_at) VALUES (?, ?, ?, ?, ?)",
    [
        $userId,
        $token,
        $_SERVER['REMOTE_ADDR'] ?? '127.0.0.1',
        $_SERVER['HTTP_USER_AGENT'] ?? 'Unknown',
        date('Y-m-d H:i:s', time() + JWT_EXPIRY)
    ]
);

// Update last login
db()->execute("UPDATE users SET last_login = NOW() WHERE id = ?", [$userId]);

logMessage("New user registered: $email (ID: $userId)");

successResponse([
    'token' => $token,
    'user'  => [
        'id'    => $userId,
        'name'  => $name,
        'email' => $email,
        'role'  => 'user',
        'plan'  => 'free'
    ]
], 'Registration successful!', 201);
