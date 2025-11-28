<?php
header('Content-Type: application/json');

$db_path = '/var/lib/weewx/weewx.sdb';
$start = $_GET['start'] ?? null;
$end = $_GET['end'] ?? null;

if (!$start || !$end) {
    echo json_encode(['error' => 'Missing start or end']);
    exit;
}

try {
    $db = new PDO('sqlite:' . $db_path);
    $stmt = $db->prepare('SELECT dateTime, outTemp, outHumidity, windSpeed, windDir FROM archive WHERE dateTime BETWEEN :start AND :end AND outTemp IS NOT NULL');
    $stmt->bindValue(':start', $start, PDO::PARAM_INT);
    $stmt->bindValue(':end', $end, PDO::PARAM_INT);
    $stmt->execute();
    $rows = $stmt->fetchAll(PDO::FETCH_ASSOC);
    echo json_encode($rows);
} catch (Exception $e) {
    echo json_encode(['error' => $e->getMessage()]);
}
?>