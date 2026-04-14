<?php
/**
 * Vision Sign – GitHub OAuth Callback
 * Handles GitHub OAuth authentication
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if (isset($_GET['code'])) {
    $code = $_GET['code'];

    // Exchange code for access token
    $tokenResponse = file_get_contents('https://github.com/login/oauth/access_token', false, stream_context_create([
        'http' => [
            'method'  => 'POST',
            'header'  => "Content-Type: application/json\r\nAccept: application/json",
            'content' => json_encode([
                'client_id'     => GITHUB_CLIENT_ID,
                'client_secret' => GITHUB_CLIENT_SECRET,
                'code'          => $code,
                'redirect_uri'  => GITHUB_REDIRECT_URI
            ])
        ]
    ]));

    $tokens = json_decode($tokenResponse, true);
    $accessToken = $tokens['access_token'] ?? null;

    if (!$accessToken) {
        redirectWithError('Failed to authenticate with GitHub');
    }

    // Get user info
    $userInfo = file_get_contents('https://api.github.com/user', false, stream_context_create([
        'http' => [
            'header' => "Authorization: Bearer $accessToken\r\nUser-Agent: VisionSign\r\nAccept: application/json"
        ]
    ]));

    $githubUser = json_decode($userInfo, true);

    // Get email (may be private)
    $emailResponse = file_get_contents('https://api.github.com/user/emails', false, stream_context_create([
        'http' => [
            'header' => "Authorization: Bearer $accessToken\r\nUser-Agent: VisionSign\r\nAccept: application/json"
        ]
    ]));

    $emails = json_decode($emailResponse, true);
    $primaryEmail = null;
    if (is_array($emails)) {
        foreach ($emails as $em) {
            if ($em['primary'] ?? false) {
                $primaryEmail = $em['email'];
                break;
            }
        }
        if (!$primaryEmail && count($emails) > 0) {
            $primaryEmail = $emails[0]['email'];
        }
    }

    $email = $primaryEmail ?? ($githubUser['email'] ?? null);
    $name = $githubUser['name'] ?? $githubUser['login'] ?? 'GitHub User';
    $avatar = $githubUser['avatar_url'] ?? null;
    $githubId = (string)($githubUser['id'] ?? '');

    if (!$email) {
        redirectWithError('Unable to get email from GitHub. Please make your email public.');
    }

    // Check existing user
    $existingUser = db()->fetchOne(
        "SELECT * FROM users WHERE email = ? OR (provider = 'github' AND provider_id = ?)",
        [$email, $githubId]
    );

    if ($existingUser) {
        db()->execute(
            "UPDATE users SET name = ?, avatar_url = ?, provider = 'github', provider_id = ?, last_login = NOW() WHERE id = ?",
            [$name, $avatar, $githubId, $existingUser['id']]
        );
        $userId = $existingUser['id'];
        $userRole = $existingUser['role'];
    } else {
        $userId = db()->insert(
            "INSERT INTO users (name, email, avatar_url, provider, provider_id, is_verified, last_login) VALUES (?, ?, ?, 'github', ?, 1, NOW())",
            [$name, $email, $avatar, $githubId]
        );
        $userRole = 'user';

        db()->insert(
            "INSERT INTO subscriptions (user_id, plan, price) VALUES (?, 'free', 0.00)",
            [$userId]
        );
    }

    $token = generateJWT([
        'user_id' => $userId,
        'email'   => $email,
        'name'    => $name,
        'role'    => $userRole
    ]);

    db()->insert(
        "INSERT INTO sessions (user_id, token, ip_address, user_agent, expires_at) VALUES (?, ?, ?, ?, ?)",
        [$userId, $token, $_SERVER['REMOTE_ADDR'] ?? '127.0.0.1', $_SERVER['HTTP_USER_AGENT'] ?? '', date('Y-m-d H:i:s', time() + JWT_EXPIRY)]
    );

    logMessage("GitHub OAuth login: $email (ID: $userId)");

    $frontendUrl = APP_URL . "/vision-sign/#/auth-callback?token=" . urlencode($token) . "&name=" . urlencode($name);
    header("Location: $frontendUrl");
    exit;
}

if (isset($_GET['error'])) {
    redirectWithError('GitHub authentication was cancelled');
}

// Initiate GitHub OAuth
$githubAuthUrl = 'https://github.com/login/oauth/authorize?' . http_build_query([
    'client_id'    => GITHUB_CLIENT_ID,
    'redirect_uri' => GITHUB_REDIRECT_URI,
    'scope'        => 'user:email',
    'state'        => generateToken(32)
]);

header("Location: $githubAuthUrl");
exit;

function redirectWithError($message) {
    $url = APP_URL . "/vision-sign/#/login?error=" . urlencode($message);
    header("Location: $url");
    exit;
}
