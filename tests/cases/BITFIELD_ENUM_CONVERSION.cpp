enum E { E0, E1, E2, E3, E4 };  // needs 3 bits

struct S {
    E f : 2;                    // uw-warn: MSVC reports the too-narrow bit-field
};

void set(S &s, E e)
{
    s.f = e;                    // uw-warn: Clang reports the assignment
}
