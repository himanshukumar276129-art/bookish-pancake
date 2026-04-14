<?php
/**
 * Vision Sign – Sign Detection API Proxy
 * POST /php/routes/detect_sign.php
 * Forwards landmark data to Python AI server for prediction
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$authUser = getAuthUser(); // Optional auth
$data = getJsonBody();

$landmarks = $data['landmarks'] ?? null;

if (!$landmarks || !is_array($landmarks)) {
    errorResponse('Hand landmark data is required');
}

// Forward to Python AI server
$startTime = microtime(true);

$ch = curl_init(AI_SERVER_URL . '/api/detect-sign');
curl_setopt_array($ch, [
    CURLOPT_POST           => true,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT        => AI_TIMEOUT,
    CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
    CURLOPT_POSTFIELDS     => json_encode(['landmarks' => $landmarks])
]);

$response = curl_exec($ch);
$httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
$error = curl_error($ch);
curl_close($ch);

$processingMs = (int)((microtime(true) - $startTime) * 1000);

if ($error || $httpCode !== 200) {
    // Fallback: Use PHP-based simple predictor if AI server is down
    $result = fallbackPredict($landmarks);
    $result['fallback'] = true;
} else {
    $result = json_decode($response, true);
    $result['fallback'] = false;
}

$result['processing_ms'] = $processingMs;

// Log to database
if ($authUser) {
    db()->insert(
        "INSERT INTO ai_logs (user_id, prediction, confidence, landmarks_data, processing_ms) VALUES (?, ?, ?, ?, ?)",
        [
            $authUser['user_id'],
            $result['prediction'] ?? 'unknown',
            $result['confidence'] ?? 0,
            json_encode($landmarks),
            $processingMs
        ]
    );
}

successResponse($result);

/**
 * Simple fallback predictor when Python AI server is unavailable
 * Uses basic landmark geometry for common ISL signs
 */
function fallbackPredict($landmarks) {
    // Basic gesture recognition using finger positions
    if (count($landmarks) < 21) {
        return ['prediction' => 'unknown', 'confidence' => 0];
    }

    // Calculate basic hand features
    $wrist = $landmarks[0];
    $thumbTip = $landmarks[4];
    $indexTip = $landmarks[8];
    $middleTip = $landmarks[12];
    $ringTip = $landmarks[16];
    $pinkyTip = $landmarks[20];

    $indexMcp = $landmarks[5];
    $middleMcp = $landmarks[9];

    // Check which fingers are extended
    $fingersUp = 0;
    
    // Thumb
    if (isset($thumbTip['x']) && isset($wrist['x'])) {
        if (abs($thumbTip['x'] - $wrist['x']) > 0.1) $fingersUp++;
    }

    // Index
    if (isset($indexTip['y']) && isset($indexMcp['y'])) {
        if ($indexTip['y'] < $indexMcp['y']) $fingersUp++;
    }

    // Middle
    if (isset($middleTip['y']) && isset($middleMcp['y'])) {
        if ($middleTip['y'] < $middleMcp['y']) $fingersUp++;
    }

    // Ring
    if (isset($ringTip['y']) && isset($landmarks[13]['y'])) {
        if ($ringTip['y'] < $landmarks[13]['y']) $fingersUp++;
    }

    // Pinky
    if (isset($pinkyTip['y']) && isset($landmarks[17]['y'])) {
        if ($pinkyTip['y'] < $landmarks[17]['y']) $fingersUp++;
    }

    // Simple gesture mapping
    $gestures = [
        0 => ['prediction' => 'S', 'confidence' => 0.6],   // Fist = S
        1 => ['prediction' => 'D', 'confidence' => 0.55],  // Index only
        2 => ['prediction' => 'V', 'confidence' => 0.65],  // Peace sign = V
        3 => ['prediction' => 'W', 'confidence' => 0.6],   // Three fingers = W
        4 => ['prediction' => 'B', 'confidence' => 0.55],  // Four fingers = B
        5 => ['prediction' => 'Hello', 'confidence' => 0.7] // Open hand = Hello
    ];

    return $gestures[$fingersUp] ?? ['prediction' => 'unknown', 'confidence' => 0.3];
}
