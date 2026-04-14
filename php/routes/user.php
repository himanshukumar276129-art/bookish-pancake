<?php
/**
 * Vision Sign – User API
 * GET  /php/routes/user.php         → Get user profile
 * POST /php/routes/user.php?action=update → Update profile
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

$authUser = requireAuth();
$action = $_GET['action'] ?? 'profile';

switch ($action) {
    case 'profile':
        getProfile($authUser);
        break;
    case 'update':
        updateProfile($authUser);
        break;
    case 'stats':
        getUserStats($authUser);
        break;
    default:
        errorResponse('Invalid action', 400);
}

function getProfile($authUser) {
    $user = db()->fetchOne(
        "SELECT u.id, u.name, u.email, u.avatar_url, u.provider, u.role, u.dark_mode, u.language_pref, u.created_at, u.last_login,
                s.plan, s.price, s.billing_cycle, s.expires_at, s.is_active
         FROM users u
         LEFT JOIN subscriptions s ON u.id = s.user_id
         WHERE u.id = ?",
        [$authUser['user_id']]
    );

    if (!$user) {
        errorResponse('User not found', 404);
    }

    successResponse([
        'id'         => $user['id'],
        'name'       => $user['name'],
        'email'      => $user['email'],
        'avatar'     => $user['avatar_url'],
        'provider'   => $user['provider'],
        'role'       => $user['role'],
        'dark_mode'  => (bool)$user['dark_mode'],
        'language'   => $user['language_pref'],
        'created_at' => $user['created_at'],
        'last_login' => $user['last_login'],
        'subscription' => [
            'plan'      => $user['plan'] ?? 'free',
            'price'     => $user['price'] ?? 0,
            'cycle'     => $user['billing_cycle'] ?? 'monthly',
            'expires'   => $user['expires_at'],
            'is_active' => (bool)($user['is_active'] ?? true)
        ]
    ]);
}

function updateProfile($authUser) {
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
        errorResponse('Method not allowed', 405);
    }

    $data = getJsonBody();
    $updates = [];
    $params = [];

    if (isset($data['name']) && strlen($data['name']) >= 2) {
        $updates[] = "name = ?";
        $params[] = sanitize($data['name']);
    }

    if (isset($data['dark_mode'])) {
        $updates[] = "dark_mode = ?";
        $params[] = $data['dark_mode'] ? 1 : 0;
    }

    if (isset($data['language_pref'])) {
        $updates[] = "language_pref = ?";
        $params[] = sanitize($data['language_pref']);
    }

    if (empty($updates)) {
        errorResponse('No valid fields to update');
    }

    $params[] = $authUser['user_id'];
    $sql = "UPDATE users SET " . implode(', ', $updates) . " WHERE id = ?";
    db()->execute($sql, $params);

    successResponse(null, 'Profile updated successfully');
}

function getUserStats($authUser) {
    $totalTranslations = db()->fetchOne(
        "SELECT COUNT(*) as count FROM history WHERE user_id = ?",
        [$authUser['user_id']]
    )['count'];

    $todayTranslations = db()->fetchOne(
        "SELECT COUNT(*) as count FROM history WHERE user_id = ? AND DATE(created_at) = CURDATE()",
        [$authUser['user_id']]
    )['count'];

    $avgConfidence = db()->fetchOne(
        "SELECT COALESCE(AVG(confidence), 0) as avg_conf FROM ai_logs WHERE user_id = ?",
        [$authUser['user_id']]
    )['avg_conf'];

    $recentSigns = db()->fetchAll(
        "SELECT prediction, confidence, created_at FROM ai_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT 10",
        [$authUser['user_id']]
    );

    successResponse([
        'total_translations' => (int)$totalTranslations,
        'today_translations' => (int)$todayTranslations,
        'avg_confidence'     => round((float)$avgConfidence * 100, 1),
        'recent_signs'       => $recentSigns
    ]);
}
