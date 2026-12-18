// uw-options MSVC: /std:c++17
int fallthrough(int x)
{
    int r = 0;
    switch (x) {
    case 1:
        r = 1;      // uw-warn: GCC reports the statement that falls through
    case 2:         // uw-warn: Clang and MSVC report the next label
        r += 2;
        break;
    }
    return r;
}
