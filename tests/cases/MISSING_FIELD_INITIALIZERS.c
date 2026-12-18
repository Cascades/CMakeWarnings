struct P { int x, y; };

struct P p = { 1 }; // uw-warn: y has no initializer
