#!/bin/bash
cd "$(dirname "$0")/.."
OUT=research/.sourceindex.txt
: > "$OUT"
for f in research/sources/*.pdf; do [ -f "$f" ] && pdftotext -q "$f" - 2>/dev/null >> "$OUT"; done
for f in research/sources/*.txt research/booktext/*.txt; do [ -f "$f" ] && cat "$f" >> "$OUT"; done
for f in research/sources/*.html; do
  [ -f "$f" ] && python3 -c "
import sys,re,html
raw=open(sys.argv[1],encoding='utf-8',errors='replace').read()
raw=re.sub(r'<script.*?</script>|<style.*?</style>','',raw,flags=re.S)
print(html.unescape(re.sub(r'<[^>]+>',' ',raw)))" "$f" >> "$OUT" 2>/dev/null
done
# the 115-volume reference library
for f in research/sources/books/*.pdf; do [ -f "$f" ] && pdftotext -q "$f" - 2>/dev/null >> "$OUT"; done
# saved vendor pages
for f in research/sources/amazon-gabil/*.html; do
  [ -f "$f" ] && python3 -c "
import sys,re,html
raw=open(sys.argv[1],encoding='utf-8',errors='replace').read()
raw=re.sub(r'<script.*?</script>|<style.*?</style>','',raw,flags=re.S)
print(html.unescape(re.sub(r'<[^>]+>',' ',raw)))" "$f" >> "$OUT" 2>/dev/null
done
echo "index: $(du -h $OUT | cut -f1)"
