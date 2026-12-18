struct S {
    S() {}
    S &operator=(const S &) { return *this; }   // uw-warn: Clang reports the user-provided operator
};

S copy(const S &s)
{
    S t(s);             // uw-warn: uses the implicit copy constructor
    return t;
}
