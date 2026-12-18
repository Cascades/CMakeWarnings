struct S {
    int f() { return 0; };  // uw-warn: stray semicolon
};
