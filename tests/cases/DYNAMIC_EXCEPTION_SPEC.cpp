// Dynamic exception specifications were removed in C++17, so GCC and Clang need C++14.
// uw-options GNU: -std=c++14
// uw-options MSVC: /std:c++17
void may_throw() throw(int);    // uw-warn
