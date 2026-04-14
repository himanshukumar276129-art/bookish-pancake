<?php
/**
 * Vision Sign – Text to Sign API
 * POST /php/routes/text_to_sign.php
 * Converts text input to sign language animation data
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$authUser = getAuthUser();
$data = getJsonBody();

$text = sanitize($data['text'] ?? '');

if (empty($text)) {
    errorResponse('Text input is required');
}

// Split text into individual words for sign lookup
$words = preg_split('/\s+/', strtolower(trim($text)));
$signSequence = [];

foreach ($words as $word) {
    // Try to find word in sign dictionary
    $sign = db()->fetchOne(
        "SELECT sign_label, category, animation_data, image_url FROM sign_dictionary WHERE LOWER(sign_label) = ?",
        [$word]
    );

    if ($sign) {
        $signSequence[] = [
            'type'      => 'word',
            'label'     => $sign['sign_label'],
            'category'  => $sign['category'],
            'animation' => $sign['animation_data'] ? json_decode($sign['animation_data'], true) : null,
            'image'     => $sign['image_url']
        ];
    } else {
        // Fall back to fingerspelling (letter by letter)
        $letters = str_split(strtoupper($word));
        foreach ($letters as $letter) {
            if (ctype_alpha($letter)) {
                $letterSign = db()->fetchOne(
                    "SELECT sign_label, animation_data, image_url FROM sign_dictionary WHERE sign_label = ? AND category = 'alphabet'",
                    [$letter]
                );

                $signSequence[] = [
                    'type'      => 'letter',
                    'label'     => $letter,
                    'category'  => 'alphabet',
                    'animation' => $letterSign && $letterSign['animation_data'] ? json_decode($letterSign['animation_data'], true) : null,
                    'image'     => $letterSign['image_url'] ?? null
                ];
            }
        }

        // Add space between fingerspelled words
        $signSequence[] = ['type' => 'pause', 'label' => ' ', 'duration' => 500];
    }
}

// Log to history if authenticated
if ($authUser) {
    db()->insert(
        "INSERT INTO history (user_id, input_type, input_data, output_type, output_data) VALUES (?, 'text', ?, 'sign', ?)",
        [$authUser['user_id'], $text, json_encode(array_column($signSequence, 'label'))]
    );
}

successResponse([
    'input_text'    => $text,
    'sign_sequence' => $signSequence,
    'total_signs'   => count($signSequence),
    'playback_time' => count($signSequence) * 800 // estimated ms per sign
]);
