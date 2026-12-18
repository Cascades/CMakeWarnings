int is_abc(const char *s)
{
    return s == "abc";  // uw-warn: compares addresses, not text
}
