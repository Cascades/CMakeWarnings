#include <stdio.h>

void use(char *);

void overflow(int i)
{
    char buf[4];
    sprintf(buf, "too long %d", i);     // uw-warn: at least 10 bytes into 4
    use(buf);
}
