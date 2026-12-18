struct S {
    struct { int a; };  // uw-warn: anonymous struct
};

int get(S &s) { return s.a; }
