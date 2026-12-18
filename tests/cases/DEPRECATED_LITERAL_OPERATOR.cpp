// The deprecation is C++23's; MSVC only reports it for /std:c++latest.
// uw-options MSVC: /std:c++latest
int operator"" _x(unsigned long long v) { return (int)v; }  // uw-warn: space before the suffix
