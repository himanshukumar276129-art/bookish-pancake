<?php
/**
 * Vision Sign – History API
 * GET  /php/routes/history.php           → Get conversation history
 * POST /php/routes/history.php?action=add → Add history entry
 */

require_once __DIR__ . '/../utils/helpers.php';
require_once __DIR__ . '/../db/connection.php';

$authUser = requireAuth();
$action = $_GET['action'] ?? 'list';

switch ($action) {
    case 'list':
        getHistory($authUser);
        break;
    case 'add':
        addHistory($authUser);
        break;
    case 'clear':
        clearHistory($authUser);
        break;
    default:
        errorResponse('Invalid action', 400);
}

function getHistory($authUser) {
    $page = max(1, (int)($_GET['page'] ?? 1));
    $limit = min(50, max(10, (int)($_GET['limit'] ?? 20)));
    $offset = ($page - 1) * $limit;

    $total = db()->fetchOne(
        "SELECT COUNT(*) as count FROM history WHERE user_id = ?",
        [$authUser['user_id']]
    )['count'];

    $entries = db()->fetchAll(
        "SELECT id, input_type, input_data, output_type, output_data, duration_ms, created_at 
         FROM history 
         WHERE user_id = ? 
         ORDER BY created_at DESC 
         LIMIT ? OFFSET ?",
        [$authUser['user_id'], $limit, $offset]
    );

    successResponse([
        'entries'    => $entries,
        'pagination' => [
            'page'       => $page,
            'limit'      => $limit,
            'total'      => (int)$total,
            'totalPages' => ceil($total / $limit)
        ]
    ]);
}

function addHistory($authUser) {
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
        errorResponse('Method not allowed', 405);
    }

    $data = getJsonBody();
    $inputType  = sanitize($data['input_type'] ?? '');
    $inputData  = sanitize($data['input_data'] ?? '');
    $outputType = sanitize($data['output_type'] ?? '');
    $outputData = sanitize($data['output_data'] ?? '');
    $durationMs = (int)($data['duration_ms'] ?? 0);

    if (!in_array($inputType, ['sign', 'text', 'speech']) || !in_array($outputType, ['sign', 'text', 'speech'])) {
        errorResponse('Invalid input/output type');
    }

    $id = db()->insert(
        "INSERT INTO history (user_id, input_type, input_data, output_type, output_data, duration_ms) VALUES (?, ?, ?, ?, ?, ?)",
        [$authUser['user_id'], $inputType, $inputData, $outputType, $outputData, $durationMs]
    );

    successResponse(['id' => $id], 'History entry added', 201);
}

function clearHistory($authUser) {
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
        errorResponse('Method not allowed', 405);
    }

    $deleted = db()->execute(
        "DELETE FROM history WHERE user_id = ?",
        [$authUser['user_id']]
    );

    successResponse(['deleted' => $deleted], 'History cleared');
}
