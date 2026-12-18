// uw-xfail MSVC: in C, MSVC only reports this (C4305) when /W2 or higher is set; /w14305 alone does not raise it (C++ is fine; see CONSTANT_CONVERSION.cpp)
char truncate_constant(void)
{
    char c = 300;   // uw-warn: 300 does not fit in char
    return c;
}
