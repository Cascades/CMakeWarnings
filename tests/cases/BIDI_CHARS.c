// The comment below opens a right-to-left override and never closes it.
// uw-options MSVC: /utf-8
int x; // ‮ uw-warn: unterminated bidirectional override in a comment
const char *s = "‮ abc";   // uw-warn: and in a string (MSVC only checks strings)
