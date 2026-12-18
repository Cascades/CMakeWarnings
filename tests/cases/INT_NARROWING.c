// uw-xfail MSVC: in C, MSVC only reports this when /W4 or higher is set; /w14242 alone does not raise it (C++ is fine; see INT_NARROWING.cpp)
short narrow(int i)
{
    short s = i;    // uw-warn: int to short loses precision
    return s;
}
