// uw-warn: MSVC reports C4828 against line 1, with the byte offset. The file is read as UTF-8; the next two lines hold a byte that is never valid UTF-8.
// uw-options MSVC: /utf-8
// comment with a bad byte: ÿ  uw-warn
const char *s = "ÿ";     // uw-warn
