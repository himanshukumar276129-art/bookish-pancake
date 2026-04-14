<?php
/**
 * Vision Sign – Helper Functions
 * Utility functions used throughout the application
 */

require_once __DIR__ . '/../config.php';

// ============================================================
// Response Helpers
// ============================================================

/**
 * Send JSON response
 */
function jsonResponse($data, $statusCode = 200) {
    http_response_code($statusCode);
    header('Content-Type: application/json; charset=utf-8');
    header('Access-Control-Allow-Origin: ' . CORS_ALLOWED_ORIGINS);
    header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS');
    header('Access-Control-Allow-Headers: Content-Type, Authorization');
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

/**
 * Send success response
 */
function successResponse($data = null, $message = 'Success', $statusCode = 200) {
    jsonResponse([
        'success' => true,
        'message' => $message,
        'data'    => $data
    ], $statusCode);
}

/**
 * Send error response
 */
function errorResponse($message = 'An error occurred', $statusCode = 400) {
    jsonResponse([
        'success' => false,
        'message' => $message,
        'data'    => null
    ], $statusCode);
}

// ============================================================
// JWT Helpers
// ============================================================

/**
 * Generate JWT token
 */
function generateJWT($payload) {
    $header = base64UrlEncode(json_encode(['typ' => 'JWT', 'alg' => JWT_ALGORITHM]));

    $payload['iat'] = time();
    $payload['exp'] = time() + JWT_EXPIRY;
    $payloadEncoded = base64UrlEncode(json_encode($payload));

    $signature = base64UrlEncode(
        hash_hmac('sha256', "$header.$payloadEncoded", JWT_SECRET, true)
    );

    return "$header.$payloadEncoded.$signature";
}

/**
 * Verify and decode JWT token
 */
function verifyJWT($token) {
    $parts = explode('.', $token);
    if (count($parts) !== 3) return false;

    [$header, $payload, $signature] = $parts;

    $expectedSig = base64UrlEncode(
        hash_hmac('sha256', "$header.$payload", JWT_SECRET, true)
    );

    if (!hash_equals($expectedSig, $signature)) return false;

    $data = json_decode(base64UrlDecode($payload), true);
    if (!$data) return false;

    // Check expiration
    if (isset($data['exp']) && $data['exp'] < time()) return false;

    return $data;
}

/**
 * Base64 URL-safe encode
 */
function base64UrlEncode($data) {
    return rtrim(strtr(base64_encode($data), '+/', '-_'), '=');
}

/**
 * Base64 URL-safe decode
 */
function base64UrlDecode($data) {
    return base64_decode(strtr($data, '-_', '+/'));
}

// ============================================================
// Authentication Helpers
// ============================================================

/**
 * Get authenticated user from request
 */
function getAuthUser() {
    $headers = getallheaders();
    $authHeader = $headers['Authorization'] ?? $headers['authorization'] ?? '';

    if (empty($authHeader) || !preg_match('/Bearer\s+(.+)/', $authHeader, $matches)) {
        return null;
    }

    $token = $matches[1];
    $payload = verifyJWT($token);

    if (!$payload || !isset($payload['user_id'])) return null;

    return $payload;
}

/**
 * Require authentication (middleware)
 */
function requireAuth() {
    $user = getAuthUser();
    if (!$user) {
        errorResponse('Unauthorized. Please log in.', 401);
    }
    return $user;
}

// ============================================================
// Input Helpers
// ============================================================

/**
 * Get JSON body from request
 */
function getJsonBody() {
    $body = file_get_contents('php://input');
    return json_decode($body, true) ?? [];
}

/**
 * Sanitize input string
 */
function sanitize($input) {
    return htmlspecialchars(strip_tags(trim($input)), ENT_QUOTES, 'UTF-8');
}

/**
 * Validate email address
 */
function isValidEmail($email) {
    return filter_var($email, FILTER_VALIDATE_EMAIL) !== false;
}

// ============================================================
// Security Helpers
// ============================================================

/**
 * Hash password
 */
function hashPassword($password) {
    return password_hash($password, PASSWORD_BCRYPT, ['cost' => 12]);
}

/**
 * Verify password
 */
function checkPassword($password, $hash) {
    return password_verify($password, $hash);
}

/**
 * Generate random token
 */
function generateToken($length = 64) {
    return bin2hex(random_bytes($length / 2));
}

// ============================================================
// CORS Handling
// ============================================================

/**
 * Handle CORS preflight
 */
function handleCors() {
    header('Access-Control-Allow-Origin: ' . CORS_ALLOWED_ORIGINS);
    header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS');
    header('Access-Control-Allow-Headers: Content-Type, Authorization');
    header('Access-Control-Max-Age: 86400');

    if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
        http_response_code(204);
        exit;
    }
}

// ============================================================
// Logging
// ============================================================

/**
 * Log message to file
 */
function logMessage($message, $level = 'INFO') {
    $logDir = LOG_PATH;
    if (!is_dir($logDir)) {
        mkdir($logDir, 0755, true);
    }
    $date = date('Y-m-d');
    $time = date('Y-m-d H:i:s');
    $logFile = "$logDir/$date.log";
    $entry = "[$time] [$level] $message" . PHP_EOL;
    file_put_contents($logFile, $entry, FILE_APPEND | LOCK_EX);
}

// Auto-handle CORS for all API requests
handleCors();
