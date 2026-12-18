enum E { A, B };

int unhandled(enum E e)
{
    switch (e) {    // uw-warn: B has no case and there is no default
    case A:
        return 1;
    }               // uw-warn
    return 0;
}
