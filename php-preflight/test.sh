#!/bin/sh
# Pass PHP_BIN to select a particular PHP binary.
set -eu
cd "$(dirname "$0")"
d="$(mktemp -d)"
trap 'rm -rf "$d"' EXIT
run() {
  expected_status="$1"
  expected_output="$2"
  shift 2
  actual_status=0
  actual_output="$("${PHP_BIN:-php}" preflight.php "$@")" || actual_status=$?
  [ "$actual_status" = "$expected_status" ] && [ "$actual_output" = "$expected_output" ] || {
    printf 'Expected %s %s, got %s %s\n' "$expected_status" "$expected_output" "$actual_status" "$actual_output" >&2
    exit 1
  }
}
printf '\357\273\277"id,ext",note\r\n001,"line one\r\nline two"\r\n\r\n1,"has ""quotes"""\r\n' > "$d/bom"
run 0 '{"code":"ok","records":2}' "$d/bom" 'id,ext'
printf 'id,note\na,v\na,other\n' > "$d/dup"
run 2 '{"code":"duplicate_key","record":3,"first_record":2}' "$d/dup" id
printf 'id,id\n8,9\n' > "$d/header"
run 2 '{"code":"duplicate_header","record":1}' "$d/header" id
printf 'id,note\na,v,surplus\n' > "$d/width"
run 2 '{"code":"wrong_field_count","record":2}' "$d/width" id
printf 'id,note\n ,private\n' > "$d/blank"
run 2 '{"code":"blank_key","record":2}' "$d/blank" id
printf 'id,note\n1,\377\n' > "$d/utf8"
run 2 '{"code":"invalid_utf8","record":2}' "$d/utf8" id
run 2 '{"code":"missing_key_column","record":1}' "$d/dup" sku
run 2 '{"code":"invalid_input"}' "$d/absent" id
run 2 '{"code":"usage"}'
printf '9 PHP preflight checks passed\n'
