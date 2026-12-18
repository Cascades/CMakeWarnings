// GCC 14 and Clang make this an error by default; -Wno-error= keeps it a warning to test.
// uw-options GNU: -Wno-error=implicit-function-declaration
int call(void)
{
    return undeclared_function(1);  // uw-warn: no declaration in scope
}
