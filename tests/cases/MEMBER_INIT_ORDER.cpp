struct S {
    int a;          // uw-warn: GCC also points at the members
    int b;          // uw-warn
    S() : b(1), a(2) {}     // uw-warn: listed out of declaration order
};

S make() { return S(); }
