# CSV import preflight (plain PHP)

Check an incoming CSV **before** making it the new reconciliation baseline. A sheet export can look fine while two rows share one business ID, a header repeats, or an extra field would be dropped. This intentionally rejects those cases instead of interpreting them.

Requires PHP 8.0+; no Composer dependencies. From the repository root:

```sh
php php-preflight/preflight.php php-preflight/sample.csv sku
# {"code":"ok","records":3}
sh php-preflight/test.sh
```

Arguments: a local UTF-8 comma-delimited file and the exact name of its single business-key column. Exit 0 means the preflight passed; exit 2 means check the JSON code before importing. Record numbers are 1-based logical CSV records, including the header and blank lines. Quoted multiline fields do not increase the number. No incoming values appear in the JSON. The sample above is synthetic.

The check uses PHP's native CSV quoting and explicitly disables its proprietary backslash escape. It skips a UTF-8 BOM before parsing and rejects wrong-width rows instead of truncating or padding them as a reader can. It is a preflight, not a strict CSV grammar validator, type checker, or substitute for reconciliation. It holds one exact key per nonblank row in memory.

References: [PHP CSV function](https://www.php.net/manual/en/function.fgetcsv.php), [League CSV Reader normalization](https://csv.thephpleague.com/9.0/reader/#records-normalization).
