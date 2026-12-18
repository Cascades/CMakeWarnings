#include <cstdarg>

int varargs(int a, int b, ...)
{
    va_list ap;
    va_start(ap, a);    // uw-warn: a is not the last named parameter
    int r = va_arg(ap, int);
    va_end(ap);
    return r + b;
}
