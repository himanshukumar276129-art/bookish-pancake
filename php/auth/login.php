<?php
/**
 * Vision Sign – User Login
 * POST /php/auth/login.php
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$data = getJsonBody();

$email    = sanitize($data['email'] ?? '');
$password = $data['password'] ?? '';

if (!isValidEmail($email)) {
    errorResponse('Please enter a valid email address');
}

if (empty($password)) {
    errorResponse('Password is required');
}

// Find user
$user = db()->fetchOne(
    "SELECT u.*, s.plan as subscription_plan FROM users u 
     LEFT JOIN subscriptions s ON u.id = s.user_id 
     WHERE u.email = ? AND u.provider = 'local'",
    [$email]
);

if (!$user) {
    errorResponse('Invalid email or password', 401);
}

if (!checkPassword($password, $user['password_hash'])) {
    errorResponse('Invalid email or password', 401);
}

// Generate JWT
$token = generateJWT([
    'user_id' => $user['id'],
    'email'   => $user['email'],
    'name'    => $user['name'],
    'role'    => $user['role']
]);

// Store session
db()->insert(
    "INSERT INTO sessions (user_id, token, ip_address, user_agent, expires_at) VALUES (?, ?, ?, ?, ?)",
    [
        $user['id'],
        $token,
        $_SERVER['REMOTE_ADDR'] ?? '127.0.0.1',
        $_SERVER['HTTP_USER_AGENT'] ?? 'Unknown',
        date('Y-m-d H:i:s', time() + JWT_EXPIRY)
    ]
);

// Update last login
db()->execute("UPDATE users SET last_login = NOW() WHERE id = ?", [$user['id']]);

logMessage("User logged in: $email");

successResponse([
    'token' => $token,
    'user'  => [
        'id'        => $user['id'],
        'name'      => $user['name'],
        'email'     => $user['email'],
        'avatar'    => $user['avatar_url'],
        'role'      => $user['role'],
        'plan'      => $user['subscription_plan'] ?? 'free',
        'dark_mode' => (bool)$user['dark_mode']
    ]
], 'Login successful!');
