// uw-options GCC: -Wno-format
// uw-xfail GNU: GCC reports these under -Wformat= and Clang under -Wformat, so -Werror=format-signedness leaves them warnings
#include <stdio.h>

void signedness(int i)
{
    printf("%u\n", i);      // uw-warn: %u given a signed int
}
