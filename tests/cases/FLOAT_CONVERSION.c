// uw-xfail MSVC: in C, MSVC only reports this when /W4 or higher is set; /w14244 alone does not raise it (C++ is fine; see FLOAT_CONVERSION.cpp)
int to_int(double d)
{
    int i = d;      // uw-warn: double to int drops the fraction
    return i;
}
