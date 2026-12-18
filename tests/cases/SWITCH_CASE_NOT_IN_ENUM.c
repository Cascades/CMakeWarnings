enum E { A, B };

int outside(enum E e)
{
    switch (e) {    // uw-warn
    case A:
        return 1;
    case B:
        return 2;
    case 5:         // uw-warn: 5 is not a value of enum E
        return 3;
    }
    return 0;
}
