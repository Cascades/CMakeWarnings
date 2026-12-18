struct S {
    int m;
    int get() { int m = 2; return m; }  // uw-warn: hides the member
};

int use(S &s) { return s.get(); }
