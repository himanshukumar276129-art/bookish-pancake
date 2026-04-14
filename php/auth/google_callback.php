<?php
/**
 * Vision Sign – Google OAuth Callback
 * Handles Google OAuth 2.0 authentication
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

// Step 1: If we get an authorization code, exchange it for tokens
if (isset($_GET['code'])) {
    $code = $_GET['code'];

    // Exchange code for access token
    $tokenResponse = file_get_contents('https://oauth2.googleapis.com/token', false, stream_context_create([
        'http' => [
            'method'  => 'POST',
            'header'  => 'Content-Type: application/x-www-form-urlencoded',
            'content' => http_build_query([
                'code'          => $code,
                'client_id'     => GOOGLE_CLIENT_ID,
                'client_secret' => GOOGLE_CLIENT_SECRET,
                'redirect_uri'  => GOOGLE_REDIRECT_URI,
                'grant_type'    => 'authorization_code'
            ])
        ]
    ]));

    if (!$tokenResponse) {
        redirectWithError('Failed to authenticate with Google');
    }

    $tokens = json_decode($tokenResponse, true);
    $accessToken = $tokens['access_token'] ?? null;

    if (!$accessToken) {
        redirectWithError('Invalid Google response');
    }

    // Get user info from Google
    $userInfo = file_get_contents('https://www.googleapis.com/oauth2/v2/userinfo', false, stream_context_create([
        'http' => [
            'header' => "Authorization: Bearer $accessToken"
        ]
    ]));

    $googleUser = json_decode($userInfo, true);

    if (!$googleUser || !isset($googleUser['email'])) {
        redirectWithError('Failed to get user info from Google');
    }

    // Check if user exists
    $existingUser = db()->fetchOne(
        "SELECT * FROM users WHERE email = ? OR (provider = 'google' AND provider_id = ?)",
        [$googleUser['email'], $googleUser['id']]
    );

    if ($existingUser) {
        // Update existing user
        db()->execute(
            "UPDATE users SET name = ?, avatar_url = ?, provider = 'google', provider_id = ?, last_login = NOW() WHERE id = ?",
            [$googleUser['name'], $googleUser['picture'] ?? null, $googleUser['id'], $existingUser['id']]
        );
        $userId = $existingUser['id'];
        $userName = $googleUser['name'];
        $userEmail = $existingUser['email'];
        $userRole = $existingUser['role'];
    } else {
        // Create new user
        $userId = db()->insert(
            "INSERT INTO users (name, email, avatar_url, provider, provider_id, is_verified, last_login) VALUES (?, ?, ?, 'google', ?, 1, NOW())",
            [$googleUser['name'], $googleUser['email'], $googleUser['picture'] ?? null, $googleUser['id']]
        );
        $userName = $googleUser['name'];
        $userEmail = $googleUser['email'];
        $userRole = 'user';

        // Create free subscription
        db()->insert(
            "INSERT INTO subscriptions (user_id, plan, price) VALUES (?, 'free', 0.00)",
            [$userId]
        );
    }

    // Generate JWT
    $token = generateJWT([
        'user_id' => $userId,
        'email'   => $userEmail,
        'name'    => $userName,
        'role'    => $userRole
    ]);

    // Store session
    db()->insert(
        "INSERT INTO sessions (user_id, token, ip_address, user_agent, expires_at) VALUES (?, ?, ?, ?, ?)",
        [$userId, $token, $_SERVER['REMOTE_ADDR'] ?? '127.0.0.1', $_SERVER['HTTP_USER_AGENT'] ?? '', date('Y-m-d H:i:s', time() + JWT_EXPIRY)]
    );

    logMessage("Google OAuth login: $userEmail (ID: $userId)");

    // Redirect to frontend with token
    $frontendUrl = APP_URL . "/vision-sign/#/auth-callback?token=" . urlencode($token) . "&name=" . urlencode($userName);
    header("Location: $frontendUrl");
    exit;
}

// Step 2: If error or no code, redirect to login with error
if (isset($_GET['error'])) {
    redirectWithError('Google authentication was cancelled');
}

// Step 3: Initiate Google OAuth flow
$googleAuthUrl = 'https://accounts.google.com/o/oauth2/v2/auth?' . http_build_query([
    'client_id'     => GOOGLE_CLIENT_ID,
    'redirect_uri'  => GOOGLE_REDIRECT_URI,
    'response_type' => 'code',
    'scope'         => 'email profile',
    'access_type'   => 'offline',
    'prompt'        => 'consent'
]);

header("Location: $googleAuthUrl");
exit;

function redirectWithError($message) {
    $url = APP_URL . "/vision-sign/#/login?error=" . urlencode($message);
    header("Location: $url");
    exit;
}
