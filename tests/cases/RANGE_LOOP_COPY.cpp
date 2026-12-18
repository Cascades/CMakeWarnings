#include <string>
#include <vector>

std::size_t total(const std::vector<std::string> &v)
{
    std::size_t n = 0;
    for (const std::string s : v)   // uw-warn: copies every element
        n += s.size();
    return n;
}
