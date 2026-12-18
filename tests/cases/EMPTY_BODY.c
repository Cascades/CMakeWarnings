// uw-xfail MSVC: MSVC's C compiler does not report C4390 (C++ does; see EMPTY_BODY.cpp)
int empty_body(int x)
{
    if (x);         // uw-warn: the if controls nothing
    return 1;
}
