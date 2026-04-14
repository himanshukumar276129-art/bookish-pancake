<?php
/**
 * Vision Sign – Speech API
 * POST /php/routes/speech.php
 * Handles text-to-speech conversion
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$data = getJsonBody();
$text = sanitize($data['text'] ?? '');
$lang = sanitize($data['lang'] ?? 'en');

if (empty($text)) {
    errorResponse('Text is required for speech conversion');
}

// Use Web Speech API on frontend (more reliable)
// This endpoint serves as a backup and logging mechanism
$authUser = getAuthUser();

if ($authUser) {
    db()->insert(
        "INSERT INTO history (user_id, input_type, input_data, output_type, output_data) VALUES (?, 'text', ?, 'speech', ?)",
        [$authUser['user_id'], $text, 'Generated speech for: ' . substr($text, 0, 100)]
    );
}

// For server-side TTS, proxy to Python server
$ch = curl_init(AI_SERVER_URL . '/api/speech');
curl_setopt_array($ch, [
    CURLOPT_POST           => true,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT        => 15,
    CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
    CURLOPT_POSTFIELDS     => json_encode(['text' => $text, 'lang' => $lang])
]);

$response = curl_exec($ch);
$httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);

if ($httpCode === 200) {
    $result = json_decode($response, true);
    successResponse($result);
} else {
    // Return instruction to use browser TTS
    successResponse([
        'use_browser_tts' => true,
        'text'            => $text,
        'lang'            => $lang,
        'message'         => 'Using browser Text-to-Speech'
    ]);
}
