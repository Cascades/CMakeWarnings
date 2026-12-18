// MSVC's C4789 comes from the optimizer (/O2; not /O1).
// uw-options MSVC: /O2
#include <string.h>

void use(char *);

void overflow(void)
{
    char buf[4];
    memcpy(buf, "too long", 9);     // uw-warn: 9 bytes into 4
    use(buf);
}
