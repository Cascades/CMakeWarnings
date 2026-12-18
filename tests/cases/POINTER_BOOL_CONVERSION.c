// uw-xfail MSVC: MSVC's C compiler does not report this (C++ reports C4551; see POINTER_BOOL_CONVERSION.cpp)
void callback(void);

int always(void)
{
    if (callback)       // uw-warn: a function's address is never null
        return 1;
    return 0;
}
