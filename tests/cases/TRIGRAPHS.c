// MSVC only looks at trigraphs with /Zc:trigraphs.
// uw-options MSVC: /Zc:trigraphs
const char *s = "what??!";  // uw-warn: ??! is a trigraph
