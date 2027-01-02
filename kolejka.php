<?php
// Kolejka tekstow. ?id=ID rozpakowuje paczke, ktora GitHub wgral do _kolejka/ID.zip (.github/kolejka-na-serwer.py), i usuwa nieuzywane.
// Bez id podaje, ktora kolejka teraz obowiazuje. Niczego nie przyjmuje z zewnatrz, wiec cudze wywolanie nic nie zmieni.
header('Content-Type: text/plain; charset=utf-8');
header('Cache-Control: no-store');
preg_match('/^# kolejka (\w+)/m', file_get_contents(__DIR__ . '/.htaccess'), $m);
$zywa = $m[1] ?? 'brak';
$id = $_GET['id'] ?? '';
if ($id === '') exit($zywa);
if (!is_string($id) || !preg_match('/^[0-9a-f]{20}$/D', $id)) { http_response_code(404); exit('zly id'); }

function usun($d) {
    foreach (array_diff(scandir($d), ['.', '..']) as $x) is_dir("$d/$x") && !is_link("$d/$x") ? usun("$d/$x") : unlink("$d/$x");
    rmdir($d);
}

$k = __DIR__ . '/_kolejka';
if (!is_dir($k)) { http_response_code(404); exit('brak kolejki'); }
set_time_limit(300);
$blokada = fopen("$k/blokada", 'c');
flock($blokada, LOCK_EX);
if (!is_dir("$k/$id")) {
    $z = new ZipArchive;
    if (!is_file("$k/$id.zip") || $z->open("$k/$id.zip", ZipArchive::CHECKCONS) !== true) { http_response_code(500); exit('paczka niepelna'); }
    if (is_dir("$k/$id.tmp")) usun("$k/$id.tmp");
    if (!$z->extractTo("$k/$id.tmp") || !$z->close()) { http_response_code(500); exit('blad rozpakowania'); }
    // data pliku = godzina publikacji (pierwszy folder), zeby Last-Modified mowil prawde i nigdy sie nie cofal
    foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator("$k/$id.tmp", FilesystemIterator::SKIP_DOTS)) as $p => $_)
        touch($p, (int) explode('/', substr($p, strlen("$k/$id.tmp/")))[0]);
    if (!rename("$k/$id.tmp", "$k/$id")) { http_response_code(500); exit('blad rozpakowania'); }
}
// zostaja tylko ta paczka i ta, ktora teraz obowiazuje
foreach (array_diff(scandir($k), ['.', '..', 'blokada', $id, $zywa]) as $x) is_dir("$k/$x") ? usun("$k/$x") : unlink("$k/$x");
exit("OK $id");
