<?php
/**
 * Vision Sign – Contact API
 * POST /php/routes/contact.php
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    errorResponse('Method not allowed', 405);
}

$data = getJsonBody();

$name    = sanitize($data['name'] ?? '');
$email   = sanitize($data['email'] ?? '');
$subject = sanitize($data['subject'] ?? '');
$message = sanitize($data['message'] ?? '');

if (empty($name) || strlen($name) < 2) {
    errorResponse('Name must be at least 2 characters');
}

if (!isValidEmail($email)) {
    errorResponse('Please enter a valid email address');
}

if (empty($message) || strlen($message) < 10) {
    errorResponse('Message must be at least 10 characters');
}

$id = db()->insert(
    "INSERT INTO contact_messages (name, email, subject, message) VALUES (?, ?, ?, ?)",
    [$name, $email, $subject, $message]
);

logMessage("Contact form submission from $email: $subject");

successResponse(['id' => $id], 'Thank you for your message! We\'ll get back to you soon.', 201);
