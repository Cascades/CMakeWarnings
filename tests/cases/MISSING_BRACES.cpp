struct P { int x, y; };
struct Q { P p; int z; };

Q q = { 1, 2, 3 };  // uw-warn: braces around the P subobject are missing
