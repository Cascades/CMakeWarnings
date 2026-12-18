float to_float(int i)
{
    float f = i;    // uw-warn: int to float may lose precision
    return f * i;   // uw-warn: MSVC's C5219 is for arithmetic conversions
}
