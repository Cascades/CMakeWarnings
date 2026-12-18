// uw-skip GNU: GCC and Clang only warn for members declared = default; see DEFAULTED_FUNCTION_DELETED.cpp
struct NoCopy {
    NoCopy();
    NoCopy(const NoCopy &) = delete;
};

struct Holder {         // uw-warn: MSVC reports the class
    NoCopy n;
    Holder();
};                      // uw-warn: the implicit copy constructor is deleted
