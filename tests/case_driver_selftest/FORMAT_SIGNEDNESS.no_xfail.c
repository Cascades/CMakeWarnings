// selftest-expect GCC: FAIL AS_ERROR did not fail the build
// selftest-expect CLANG: FAIL AS_ERROR did not fail the build | n/a
// selftest-expect MSVC: n/a
// Without its uw-xfail: GCC and Clang 19+ cannot make this an error; elsewhere it is n/a.
// uw-options GCC: -Wno-format
#include <stdio.h>

void signedness(int i)
{
    printf("%u\n", i);      // uw-warn
}
