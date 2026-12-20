<?php
declare(strict_types=1);

// Read-only preflight; stdout never contains CSV field values.
function inspectCsv(string $path, string $key): array
{
    if ($key === '' || !is_file($path) || ($f = @fopen($path, 'rb')) === false) {
        return ['code' => 'invalid_input'];
    }
    $record = 1;
    try {
        if (fread($f, 3) !== "\xEF\xBB\xBF" && !rewind($f)) {
            return ['code' => 'read_failed'];
        }
        $header = fgetcsv($f, null, ',', '"', '');
        if ($header === false || in_array(null, $header, true)) {
            return ['code' => 'header_missing', 'record' => 1];
        }
        foreach ($header as $column) {
            if (trim($column) === '' || preg_match('//u', $column) !== 1) {
                return ['code' => 'invalid_header', 'record' => 1];
            }
        }
        if (count(array_unique($header, SORT_STRING)) !== count($header)) {
            return ['code' => 'duplicate_header', 'record' => 1];
        }
        $index = array_search($key, $header, true);
        if ($index === false) {
            return ['code' => 'missing_key_column', 'record' => 1];
        }
        $seen = [];
        $accepted = 0;
        while (($row = fgetcsv($f, null, ',', '"', '')) !== false) {
            ++$record;
            if ($row === [null]) {
                continue;
            }
            if (count($row) !== count($header)) {
                return ['code' => 'wrong_field_count', 'record' => $record];
            }
            foreach ($row as $value) {
                if (preg_match('//u', $value) !== 1) {
                    return ['code' => 'invalid_utf8', 'record' => $record];
                }
            }
            $value = $row[$index];
            if (trim($value) === '') {
                return ['code' => 'blank_key', 'record' => $record];
            }
            // Prefixed keys keep exact string identity, including leading zeroes.
            $token = 'key:' . $value;
            if (isset($seen[$token])) {
                return ['code' => 'duplicate_key', 'record' => $record, 'first_record' => $seen[$token]];
            }
            $seen[$token] = $record;
            ++$accepted;
        }
        if (!feof($f)) {
            return ['code' => 'read_failed', 'record' => $record];
        }
        return ['code' => 'ok', 'records' => $accepted];
    } finally {
        fclose($f);
    }
}

$result = $argc === 3 ? inspectCsv($argv[1], $argv[2]) : ['code' => 'usage'];
echo json_encode($result, JSON_THROW_ON_ERROR), PHP_EOL;
exit($result['code'] === 'ok' ? 0 : 2);
