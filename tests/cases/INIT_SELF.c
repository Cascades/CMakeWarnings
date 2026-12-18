// uw-xfail GCC: GCC reports int i = i; under -Wuninitialized, so -Werror=init-self leaves it a warning
int init_self(void)
{
    int i = i;      // uw-warn: initialised with itself
    return i;
}
