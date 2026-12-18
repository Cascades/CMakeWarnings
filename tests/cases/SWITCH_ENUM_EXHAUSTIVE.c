enum E { A, B };

int not_explicit(enum E e)
{
    switch (e) {    // uw-warn: B is only covered by default
    case A:
        return 1;
    default:
        return 0;
    }               // uw-warn
}
