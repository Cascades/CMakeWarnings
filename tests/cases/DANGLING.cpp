#include <algorithm>
#include <string>
#include <string_view>

int dangling()
{
    const int &r = std::max(1, 2);              // uw-warn: GCC: reference to a temporary
    std::string_view v = std::string("abc");    // uw-warn: Clang: view of a temporary
    return r + static_cast<int>(v.size());
}
