// selftest-expect GCC: n/a flags only for CXX
// selftest-expect CLANG: skip
// selftest-expect MSVC: n/a
// GCC's -Wclass-memaccess is C++ only (Clang's flags are for both, and MSVC has none).
// uw-skip CLANG: not about this compiler
#include <string.h>

struct S { int i; };

void clear(struct S *s)
{
    memset(s, 0, sizeof *s);    // uw-warn
}
