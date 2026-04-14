<?php
/**
 * Vision Sign – Subscription API
 * POST /php/routes/subscribe.php
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

$authUser = requireAuth();

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$data = getJsonBody();
$plan = sanitize($data['plan'] ?? '');

$validPlans = ['free', 'premium', 'ngo_special'];
if (!in_array($plan, $validPlans)) {
    errorResponse('Invalid subscription plan');
}

$plans = PLANS;
$planData = $plans[$plan] ?? null;

if (!$planData) {
    errorResponse('Plan not found');
}

$price = $planData['price'];
$billingCycle = ($plan === 'ngo_special') ? 'yearly' : 'monthly';
$expiresAt = ($plan === 'free') ? null : date('Y-m-d H:i:s', strtotime($billingCycle === 'yearly' ? '+1 year' : '+1 month'));

// Check existing subscription
$existing = db()->fetchOne(
    "SELECT id FROM subscriptions WHERE user_id = ?",
    [$authUser['user_id']]
);

if ($existing) {
    db()->execute(
        "UPDATE subscriptions SET plan = ?, price = ?, billing_cycle = ?, expires_at = ?, is_active = 1, updated_at = NOW() WHERE user_id = ?",
        [$plan, $price, $billingCycle, $expiresAt, $authUser['user_id']]
    );
} else {
    db()->insert(
        "INSERT INTO subscriptions (user_id, plan, price, billing_cycle, expires_at) VALUES (?, ?, ?, ?, ?)",
        [$authUser['user_id'], $plan, $price, $billingCycle, $expiresAt]
    );
}

logMessage("Subscription updated: User {$authUser['user_id']} → $plan");

successResponse([
    'plan'       => $plan,
    'price'      => $price,
    'cycle'      => $billingCycle,
    'expires_at' => $expiresAt,
    'features'   => $planData['features']
], 'Subscription updated successfully!');
