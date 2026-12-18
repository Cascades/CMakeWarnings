// selftest-expect: FAIL DISABLE did not remove it
// The marked line only has a warning that UNUSED_VARIABLE does not control.
// uw-options MSVC: /std:clatest
#warning always on      /* uw-warn */
void unused_variable(void)
{
    int unused;
}
