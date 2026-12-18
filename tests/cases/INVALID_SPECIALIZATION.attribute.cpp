// What GCC and Clang check: a template marked as not to be specialized.
// Clang reports this as an error by default; -Wno-error= makes it a warning to test.
// uw-options CLANG: -Wno-error=invalid-specialization
// uw-skip MSVC: MSVC has no such attribute; see INVALID_SPECIALIZATION.cpp
template <class T> struct [[clang::no_specializations]] Trait {};

template <> struct Trait<int> {};   // uw-warn: Trait must not be specialized
