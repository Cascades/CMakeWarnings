// uw-skip GNU: libstdc++ does not mark its traits [[clang::no_specializations]] (libc++ does); see INVALID_SPECIALIZATION.attribute.cpp
#include <type_traits>

struct Mine {};

namespace std {
template <> struct is_integral<Mine> : true_type {};   // uw-warn: specialising a standard type trait
}
