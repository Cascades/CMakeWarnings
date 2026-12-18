// uw-xfail MSVC: MSVC 19.52 does not report C4506, not even for Microsoft's own example
inline int never_defined();     // uw-warn: Clang reports the declaration

int call()
{
    return never_defined();     // uw-warn: MSVC reports the use
}
