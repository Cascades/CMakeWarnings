// uw-options MSVC: /std:c++17
struct S { static constexpr int k = 1; };

constexpr int S::k;     // uw-warn: redundant since C++17
