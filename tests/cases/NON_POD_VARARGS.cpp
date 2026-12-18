// Clang reports this as an error by default; -Wno-error= makes it a warning to test.
// uw-options CLANG: -Wno-error=non-pod-varargs
#include <string>

void log_values(int count, ...);

void log_string(const std::string &s)
{
    log_values(1, s);   // uw-warn: a std::string through '...'
}
