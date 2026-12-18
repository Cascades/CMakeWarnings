// GCC only finds this with optimization.
// uw-options GCC: -O2
void use(int);

void maybe(int c, int v)
{
    int x;
    if (c)          // uw-warn: Clang reports the branch that skips the write
        x = v;
    use(x);         // uw-warn: GCC and MSVC report the read
}
