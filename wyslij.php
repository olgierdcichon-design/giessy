<?php
// Odbiera zgłoszenie z okna "Zgłoś swój projekt" i wysyła je na e-mail. Kopia każdego zgłoszenia ląduje
// w pliku ../zgloszenia.log (poza publicznym folderem), żeby żadne nie zginęło, gdyby poczta zawiodła.
header('Content-Type: application/json; charset=utf-8');

$ODBIORCY = array('hello@giessy.com', 'olgierd.cichon@gmail.com');

function koniec($ok, $kod = 200) {
    http_response_code($kod);
    echo json_encode(array('ok' => $ok));
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') koniec(false, 405);
if (!empty($_POST['www'])) koniec(true); // pułapka na boty: udajemy, że poszło

function pole($k, $n) {
    return trim(mb_substr(isset($_POST[$k]) ? (string)$_POST[$k] : '', 0, $n, 'UTF-8'));
}
$imie = pole('imie', 120);
$email = pole('email', 160);
$link = pole('link', 400);
$opis = pole('opis', 1000);
$pytania = array('historia' => 'Historia przestrzeni i pomysł', 'wyzwanie' => 'Największe wyzwanie', 'radosc' => 'Najwięcej radości');
$odp = array();
foreach ($pytania as $k => $n) $odp[$k] = pole($k, 2000);
$jezyk = pole('jezyk', 2) === 'en' ? 'en' : 'pl';

$linkOk = filter_var($link, FILTER_VALIDATE_URL) && preg_match('~^https?://~i', $link);
if ($imie === '' || $opis === '' || $odp['historia'] === '' ||!filter_var($email, FILTER_VALIDATE_EMAIL) || !$linkOk
    || empty($_POST['prawa']) || empty($_POST['zgoda'])) koniec(false, 422);

// limit: 5 zgłoszeń na godzinę z jednego adresu IP
$ip = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
$plik = sys_get_temp_dir() . '/giessy-limit-' . md5($ip);
$teraz = time();
$czasy = array();
if (is_file($plik)) {
    foreach (explode(',', (string)@file_get_contents($plik)) as $t) {
        if ($t !== '' && $teraz - (int)$t < 3600) $czasy[] = (int)$t;
    }
}
if (count($czasy) >= 5) koniec(false, 429);
$czasy[] = $teraz;
@file_put_contents($plik, implode(',', $czasy));

$tresc = "Nowe zgłoszenie projektu (strona " . strtoupper($jezyk) . ")\n\n"
    . "Imię i nazwisko lub pracownia: $imie\n"
    . "E-mail: $email\n"
    . "Link do zdjęć: $link\n\n"
    . "Metryczka:\n$opis\n\n";
foreach ($pytania as $k => $n) if ($odp[$k] !== '') $tresc .= "$n:\n{$odp[$k]}\n\n";
$tresc .= "Potwierdzono: prawa do zdjęć i zgoda na publikację oraz zgoda na kontakt.\n";

$zapisano = @file_put_contents(__DIR__ . '/../zgloszenia.log',
    json_encode(array('czas' => date('c'), 'imie' => $imie, 'email' => $email, 'link' => $link, 'opis' => $opis, 'jezyk' => $jezyk) + $odp,
        JSON_UNESCAPED_UNICODE) . "\n", FILE_APPEND | LOCK_EX) !== false;

$naglowki = "From: Giessy <formularz@giessy.com>\r\n"
    . "Reply-To: $email\r\n"
    . "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\n";
$temat = '=?UTF-8?B?' . base64_encode('Giessy: nowe zgłoszenie projektu') . '?=';
$wyslano = false;
foreach ($ODBIORCY as $do) {
    if (mail($do, $temat, $tresc, $naglowki)) $wyslano = true;
}
koniec($wyslano || $zapisano);
