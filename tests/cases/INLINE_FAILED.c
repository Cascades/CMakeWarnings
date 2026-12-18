// Inlining only happens with optimization.
// uw-options GCC: -O2
// uw-options MSVC: /O2
#include <stdarg.h>
#ifdef _MSC_VER
#define UW_INLINE __forceinline
#else
#define UW_INLINE static inline
#endif

UW_INLINE int sum(int n, ...)   /* uw-warn: a variadic function cannot be inlined */
{
    va_list ap;
    int s = 0;
    va_start(ap, n);
    while (n--)
        s += va_arg(ap, int);
    va_end(ap);
    return s;
}

int call(void)
{
    return sum(2, 1, 2);        /* uw-warn: GCC reports the call */
}
