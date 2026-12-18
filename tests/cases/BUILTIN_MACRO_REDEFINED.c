// __FILE__, not __LINE__: GCC always warns about __LINE__, whatever the options.
#define __FILE__ "x"    /* uw-warn: redefines a builtin macro */
int x;
