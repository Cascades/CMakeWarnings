void use(char *p) __attribute__((nonnull));

void pass_null(void)
{
    use(0);             // uw-warn: null for a nonnull parameter
}
